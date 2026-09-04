import { useCallback, useEffect, useState, type FormEvent } from 'react';
import ReactMarkdown from 'react-markdown';
import {
  callBridge,
  type Category,
  type Note,
  type NoteBridge,
  type TrashBridge,
  type TrashItem,
} from './bridge';

type TaskOption = {
  id: number;
  title: string;
};

type NoteDraft = {
  title: string;
  contentMarkdown: string;
  categoryId: number | null;
  taskId: number | null;
};

const emptyDraft: NoteDraft = {
  title: '',
  contentMarkdown: '',
  categoryId: null,
  taskId: null,
};

function draftFromNote(note: Note): NoteDraft {
  return {
    title: note.title,
    contentMarkdown: note.contentMarkdown,
    categoryId: note.categoryId,
    taskId: note.taskId,
  };
}

export function NotesPage({
  bridge,
  trashBridge,
  categories,
  tasks,
  onNotice,
  onError,
}: {
  bridge: NoteBridge | null;
  trashBridge: TrashBridge | null;
  categories: Category[];
  tasks: TaskOption[];
  onNotice: (message: string) => void;
  onError: (message: string) => void;
}) {
  const [notes, setNotes] = useState<Note[]>([]);
  const [selectedNoteId, setSelectedNoteId] = useState<number | null>(null);
  const [draft, setDraft] = useState<NoteDraft>(emptyDraft);
  const [loading, setLoading] = useState(false);
  const [transferring, setTransferring] = useState(false);
  const [showArchived, setShowArchived] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');

  const loadNotes = useCallback(async () => {
    if (!bridge) return;

    setLoading(true);
    try {
      const response = searchQuery.trim()
        ? await callBridge<{ notes: Note[] }>(
            bridge.search_notes,
            searchQuery,
            showArchived ? 'true' : '',
          )
        : await callBridge<{ notes: Note[] }>(
            showArchived ? bridge.list_archived_notes : bridge.list_notes,
          );
      if (!response.ok) {
        onError(response.error.message);
        return;
      }
      setNotes(response.notes);
      onError('');
    } catch (error) {
      onError(
        error instanceof Error
          ? error.message
          : 'Não foi possível carregar as notas.',
      );
    } finally {
      setLoading(false);
    }
  }, [bridge, onError, searchQuery, showArchived]);

  useEffect(() => {
    void loadNotes();
  }, [loadNotes]);

  function selectNote(note: Note) {
    setSelectedNoteId(note.id);
    setDraft(draftFromNote(note));
  }

  function startNewNote() {
    setShowArchived(false);
    setSearchQuery('');
    setSelectedNoteId(null);
    setDraft(emptyDraft);
  }

  function storeNote(note: Note) {
    setNotes((current) =>
      [note, ...current.filter((item) => item.id !== note.id)].sort(
        (first, second) =>
          Number(second.pinned) - Number(first.pinned) ||
          second.updatedAt.localeCompare(first.updatedAt),
      ),
    );
    setSelectedNoteId(note.id);
    setDraft(draftFromNote(note));
  }

  function showNoteList(archived: boolean) {
    setShowArchived(archived);
    setSelectedNoteId(null);
    setDraft(emptyDraft);
  }

  function changeSearchQuery(value: string) {
    setSearchQuery(value);
    setSelectedNoteId(null);
    setDraft(emptyDraft);
  }

  async function importMarkdownNote() {
    if (!bridge) return;

    setTransferring(true);
    try {
      const response = await callBridge<{
        cancelled: boolean;
        note?: Note;
      }>(bridge.import_markdown_note);
      if (!response.ok) {
        onNotice(response.error.message);
        return;
      }
      if (response.cancelled || !response.note) return;

      setShowArchived(false);
      setSearchQuery('');
      storeNote(response.note);
      onNotice('Nota Markdown importada.');
    } catch (error) {
      onNotice(
        error instanceof Error
          ? error.message
          : 'Não foi possível importar a nota Markdown.',
      );
    } finally {
      setTransferring(false);
    }
  }

  async function exportMarkdownNote() {
    if (!bridge || selectedNoteId === null) return;

    setTransferring(true);
    try {
      const response = await callBridge<{ cancelled: boolean; path?: string }>(
        bridge.export_markdown_note,
        selectedNoteId,
      );
      if (!response.ok) {
        onNotice(response.error.message);
        return;
      }
      if (!response.cancelled) {
        onNotice('Nota Markdown exportada.');
      }
    } catch (error) {
      onNotice(
        error instanceof Error
          ? error.message
          : 'Não foi possível exportar a nota Markdown.',
      );
    } finally {
      setTransferring(false);
    }
  }

  async function togglePinned() {
    if (!bridge || selectedNoteId === null) return;

    try {
      const response = await callBridge<{ note: Note }>(
        bridge.toggle_note_pinned,
        selectedNoteId,
      );
      if (!response.ok) {
        onNotice(response.error.message);
        return;
      }
      storeNote(response.note);
      onNotice(response.note.pinned ? 'Nota fixada.' : 'Nota desafixada.');
    } catch (error) {
      onNotice(
        error instanceof Error ? error.message : 'Não foi possível fixar a nota.',
      );
    }
  }

  async function archiveNote() {
    if (!bridge || selectedNoteId === null) return;

    try {
      const response = await callBridge<{ note: Note }>(
        bridge.archive_note,
        selectedNoteId,
      );
      if (!response.ok) {
        onNotice(response.error.message);
        return;
      }
      setNotes((current) =>
        current.filter((note) => note.id !== selectedNoteId),
      );
      setSelectedNoteId(null);
      setDraft(emptyDraft);
      onNotice('Nota arquivada.');
    } catch (error) {
      onNotice(
        error instanceof Error
          ? error.message
          : 'Não foi possível arquivar a nota.',
      );
    }
  }

  async function restoreNote() {
    if (!bridge || selectedNoteId === null) return;

    try {
      const response = await callBridge<{ note: Note }>(
        bridge.restore_note,
        selectedNoteId,
      );
      if (!response.ok) {
        onNotice(response.error.message);
        return;
      }
      setNotes((current) =>
        current.filter((note) => note.id !== selectedNoteId),
      );
      setSelectedNoteId(null);
      setDraft(emptyDraft);
      onNotice('Nota restaurada.');
    } catch (error) {
      onNotice(
        error instanceof Error
          ? error.message
          : 'Não foi possível restaurar a nota.',
      );
    }
  }

  async function moveNoteToTrash() {
    if (!trashBridge || selectedNoteId === null) return;
    const selectedNote = notes.find((note) => note.id === selectedNoteId);
    if (
      !selectedNote ||
      !window.confirm(`Mover a nota ${selectedNote.title} para a lixeira?`)
    ) {
      return;
    }

    try {
      const response = await callBridge<{ item: TrashItem }>(
        trashBridge.move_note_to_trash,
        selectedNoteId,
      );
      if (!response.ok) {
        onNotice(response.error.message);
        return;
      }
      setNotes((current) =>
        current.filter((note) => note.id !== selectedNoteId),
      );
      setSelectedNoteId(null);
      setDraft(emptyDraft);
      onNotice('Nota movida para a lixeira.');
    } catch (error) {
      onNotice(
        error instanceof Error
          ? error.message
          : 'Não foi possível mover a nota para a lixeira.',
      );
    }
  }

  async function saveNote(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!bridge) return;

    const categoryId = draft.categoryId === null ? '' : String(draft.categoryId);
    const taskId = draft.taskId === null ? '' : String(draft.taskId);

    try {
      const response = selectedNoteId === null
        ? await callBridge<{ note: Note }>(
            bridge.create_note,
            draft.title,
            draft.contentMarkdown,
            categoryId,
            taskId,
          )
        : await callBridge<{ note: Note }>(
            bridge.update_note,
            String(selectedNoteId),
            draft.title,
            draft.contentMarkdown,
            categoryId,
            taskId,
          );

      if (!response.ok) {
        onNotice(response.error.message);
        return;
      }
      storeNote(response.note);
      onNotice(selectedNoteId === null ? 'Nota criada.' : 'Nota salva.');
    } catch (error) {
      onNotice(
        error instanceof Error
          ? error.message
          : 'Não foi possível salvar a nota.',
      );
    }
  }

  const selectedCategoryIsUnavailable =
    draft.categoryId !== null &&
    !categories.some((category) => category.id === draft.categoryId);
  const selectedTaskIsUnavailable =
    draft.taskId !== null && !tasks.some((task) => task.id === draft.taskId);
  const selectedNote = notes.find((note) => note.id === selectedNoteId);

  return (
    <section className="notes-page" aria-labelledby="notes-title">
      <header className="page-header notes-header">
        <div>
          <p className="eyebrow">CONTEÚDO EM MARKDOWN</p>
          <h1 id="notes-title">Minhas notas</h1>
        </div>
        <div className="notes-header-actions">
          <button
            className="secondary-button"
            type="button"
            onClick={() => void importMarkdownNote()}
            disabled={!bridge || transferring}
          >
            Importar .md
          </button>
          <button
            className="primary-button"
            type="button"
            onClick={startNewNote}
            disabled={!bridge || transferring}
          >
            + Nova nota
          </button>
        </div>
      </header>

      <div className="notes-layout">
        <aside className="note-list" aria-label="Notas salvas">
          <div className="note-list-heading">
            <strong>{showArchived ? 'Arquivadas' : 'Ativas'}</strong>
            <span>{loading ? 'Carregando...' : notes.length}</span>
          </div>
          <label className="sr-only" htmlFor="note-search">
            Pesquisar notas
          </label>
          <input
            className="note-search"
            id="note-search"
            type="search"
            value={searchQuery}
            onChange={(event) => changeSearchQuery(event.target.value)}
            placeholder="Pesquisar notas"
            disabled={!bridge}
          />
          <div className="note-list-tabs" aria-label="Filtrar notas">
            <button
              type="button"
              className={!showArchived ? 'is-active' : ''}
              aria-pressed={!showArchived}
              onClick={() => showNoteList(false)}
            >
              Ativas
            </button>
            <button
              type="button"
              className={showArchived ? 'is-active' : ''}
              aria-pressed={showArchived}
              onClick={() => showNoteList(true)}
            >
              Arquivadas
            </button>
          </div>
          {notes.length === 0 && !loading ? (
            <p className="empty-state">
              {searchQuery.trim()
                ? 'Nenhuma nota encontrada.'
                : showArchived
                  ? 'Nenhuma nota arquivada.'
                  : 'Crie sua primeira nota em Markdown.'}
            </p>
          ) : (
            notes.map((note) => (
              <button
                className={`note-list-item ${selectedNoteId === note.id ? 'is-selected' : ''}`}
                type="button"
                key={note.id}
                onClick={() => selectNote(note)}
                aria-pressed={selectedNoteId === note.id}
              >
                <span className="note-list-title">
                  <strong>{note.title}</strong>
                  {note.pinned && <small>Fixada</small>}
                </span>
                <span>{note.contentMarkdown || 'Nota sem conteúdo'}</span>
              </button>
            ))
          )}
        </aside>

        <form className="note-editor" onSubmit={saveNote}>
          <div className="note-editor-toolbar">
            <strong>
              {showArchived
                ? selectedNote
                  ? 'Nota arquivada'
                  : 'Selecione uma nota arquivada'
                : selectedNoteId === null
                  ? 'Nova nota'
                  : 'Editar nota'}
            </strong>
            <div className="note-editor-actions">
              {selectedNote && (
                <button
                  className="secondary-button"
                  type="button"
                  onClick={() => void exportMarkdownNote()}
                  disabled={transferring}
                >
                  Exportar .md
                </button>
              )}
              {selectedNote && !showArchived && (
                <button
                  className="secondary-button"
                  type="button"
                  onClick={() => void togglePinned()}
                >
                  {selectedNote.pinned ? 'Desafixar' : 'Fixar'}
                </button>
              )}
              {selectedNote && !showArchived && (
                <button
                  className="secondary-button"
                  type="button"
                  onClick={() => void archiveNote()}
                >
                  Arquivar
                </button>
              )}
              {selectedNote && showArchived && (
                <button
                  className="secondary-button"
                  type="button"
                  onClick={() => void restoreNote()}
                >
                  Restaurar
                </button>
              )}
              {selectedNote && (
                <button
                  className="danger-button"
                  type="button"
                  onClick={() => void moveNoteToTrash()}
                  disabled={!trashBridge}
                >
                  Mover para a lixeira
                </button>
              )}
              {!showArchived && (
                <button
                  className="primary-button"
                  type="submit"
                  disabled={!bridge}
                >
                  Salvar
                </button>
              )}
            </div>
          </div>

          <label className="note-field" htmlFor="note-title">
            <span>Título</span>
            <input
              id="note-title"
              value={draft.title}
              onChange={(event) =>
                setDraft((current) => ({ ...current, title: event.target.value }))
              }
              placeholder="Título da nota"
              disabled={!bridge || showArchived}
            />
          </label>

          <div className="note-reference-fields">
            <label className="note-field" htmlFor="note-category">
              <span>Categoria opcional</span>
              <select
                id="note-category"
                value={draft.categoryId ?? ''}
                disabled={!bridge || showArchived}
                onChange={(event) =>
                  setDraft((current) => ({
                    ...current,
                    categoryId: event.target.value
                      ? Number(event.target.value)
                      : null,
                  }))
                }
              >
                <option value="">Sem categoria</option>
                {selectedCategoryIsUnavailable && (
                  <option value={draft.categoryId ?? ''} disabled>
                    Categoria arquivada
                  </option>
                )}
                {categories.map((category) => (
                  <option key={category.id} value={category.id}>
                    {category.name}
                  </option>
                ))}
              </select>
            </label>

            <label className="note-field" htmlFor="note-task">
              <span>Tarefa opcional</span>
              <select
                id="note-task"
                value={draft.taskId ?? ''}
                disabled={!bridge || showArchived}
                onChange={(event) =>
                  setDraft((current) => ({
                    ...current,
                    taskId: event.target.value
                      ? Number(event.target.value)
                      : null,
                  }))
                }
              >
                <option value="">Sem tarefa vinculada</option>
                {selectedTaskIsUnavailable && (
                  <option value={draft.taskId ?? ''} disabled>
                    Tarefa fora da semana atual
                  </option>
                )}
                {tasks.map((task) => (
                  <option key={task.id} value={task.id}>
                    {task.title}
                  </option>
                ))}
              </select>
            </label>
          </div>

          <div className="note-workspace">
            <label className="note-field note-markdown-field" htmlFor="note-content">
              <span>Markdown</span>
              <textarea
                id="note-content"
                value={draft.contentMarkdown}
                onChange={(event) =>
                  setDraft((current) => ({
                    ...current,
                    contentMarkdown: event.target.value,
                  }))
                }
                placeholder="# Título&#10;&#10;Escreva sua nota aqui."
                disabled={!bridge || showArchived}
              />
            </label>

            <section className="note-preview" aria-label="Prévia da nota">
              <span className="note-preview-label">PRÉVIA</span>
              <div className="markdown-content">
                {draft.contentMarkdown ? (
                  <ReactMarkdown>{draft.contentMarkdown}</ReactMarkdown>
                ) : (
                  <p className="empty-state">A prévia aparecerá aqui.</p>
                )}
              </div>
            </section>
          </div>
        </form>
      </div>
    </section>
  );
}
