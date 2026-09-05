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
import { buildNoteLibrary } from './note-library';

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

type NotesView = 'library' | 'editor';
type EditorMode = 'write' | 'preview';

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

function formatNoteDate(value: string): string {
  return new Intl.DateTimeFormat('pt-BR', {
    day: '2-digit',
    month: 'short',
  }).format(new Date(value));
}

function NoteLibraryItem({
  note,
  compact = false,
  onOpen,
}: {
  note: Note;
  compact?: boolean;
  onOpen: (note: Note) => void;
}) {
  return (
    <button
      className={`note-library-item ${compact ? 'is-compact' : ''}`}
      type="button"
      onClick={() => onOpen(note)}
    >
      <span className="note-library-item-heading">
        <strong>{note.title}</strong>
        {note.pinned && <small>Fixada</small>}
      </span>
      {!compact && (
        <span className="note-library-excerpt">
          {note.contentMarkdown || 'Nota sem conteúdo'}
        </span>
      )}
      <time dateTime={note.updatedAt}>{formatNoteDate(note.updatedAt)}</time>
    </button>
  );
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
  const [view, setView] = useState<NotesView>('library');
  const [editorMode, setEditorMode] = useState<EditorMode>('preview');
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

  function openNote(note: Note) {
    setSelectedNoteId(note.id);
    setDraft(draftFromNote(note));
    setEditorMode('preview');
    setView('editor');
  }

  function startNewNote() {
    setShowArchived(false);
    setSearchQuery('');
    setSelectedNoteId(null);
    setDraft(emptyDraft);
    setEditorMode('write');
    setView('editor');
  }

  function returnToLibrary() {
    setSelectedNoteId(null);
    setDraft(emptyDraft);
    setView('library');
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
    setView('editor');
  }

  function showNoteList(archived: boolean) {
    setShowArchived(archived);
    setSelectedNoteId(null);
    setDraft(emptyDraft);
    setView('library');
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
      setEditorMode('preview');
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
      returnToLibrary();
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
      returnToLibrary();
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
      returnToLibrary();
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
    const creatingNote = selectedNoteId === null;

    try {
      const response = creatingNote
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
      setEditorMode('preview');
      onNotice(creatingNote ? 'Nota criada.' : 'Nota salva.');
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
  const selectedCategory = categories.find(
    (category) => category.id === draft.categoryId,
  );
  const selectedTask = tasks.find((task) => task.id === draft.taskId);
  const library = buildNoteLibrary(notes, categories);

  if (view === 'library') {
    return (
      <section
        className="notes-page notes-library-page"
        aria-labelledby="notes-title"
      >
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

        <div className="notes-library">
          <aside
            className="notes-library-sidebar"
            aria-label="Biblioteca de notas"
          >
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

            <nav className="note-collections" aria-label="Coleções de notas">
              <section className="note-collection">
                <div className="note-collection-heading">
                  <strong>Recentes</strong>
                  <span>{library.recent.length}</span>
                </div>
                {library.recent.map((note) => (
                  <NoteLibraryItem
                    compact
                    key={`recent-${note.id}`}
                    note={note}
                    onOpen={openNote}
                  />
                ))}
              </section>

              <div className="note-collection-divider">
                <span>Categorias</span>
              </div>
              {library.collections.map((collection) => (
                <section className="note-collection" key={collection.key}>
                  <div className="note-collection-heading">
                    <strong>
                      <span className="note-collection-emoji" aria-hidden="true">
                        {collection.emoji ?? '📄'}
                      </span>
                      <span
                        className="category-swatch"
                        style={{
                          backgroundColor: collection.color ?? 'var(--border)',
                        }}
                        aria-hidden="true"
                      />
                      {collection.label}
                    </strong>
                    <span>{collection.notes.length}</span>
                  </div>
                  {collection.notes.map((note) => (
                    <NoteLibraryItem
                      compact
                      key={`${collection.key}-${note.id}`}
                      note={note}
                      onOpen={openNote}
                    />
                  ))}
                </section>
              ))}
            </nav>
          </aside>

          <section
            className="notes-library-overview"
            aria-labelledby="all-notes-title"
          >
            <div className="notes-overview-heading">
              <div>
                <p className="eyebrow">BIBLIOTECA</p>
                <h2 id="all-notes-title">
                  {searchQuery.trim()
                    ? 'Resultados'
                    : showArchived
                      ? 'Notas arquivadas'
                      : 'Todas as notas'}
                </h2>
              </div>
              <span>{loading ? 'Carregando...' : `${notes.length} notas`}</span>
            </div>
            {notes.length === 0 && !loading ? (
              <div className="notes-empty-state">
                <strong>Nenhuma nota por aqui.</strong>
                <p>
                  {searchQuery.trim()
                    ? 'Tente pesquisar com outro termo.'
                    : showArchived
                      ? 'As notas arquivadas aparecerão nesta biblioteca.'
                      : 'Crie sua primeira nota e organize-a por categoria.'}
                </p>
              </div>
            ) : (
              <div className="notes-overview-list">
                {notes.map((note) => (
                  <NoteLibraryItem key={note.id} note={note} onOpen={openNote} />
                ))}
              </div>
            )}
          </section>
        </div>
      </section>
    );
  }

  return (
    <section
      className="notes-page note-editor-page"
      aria-labelledby="note-document-title"
    >
      <form className="note-editor" onSubmit={saveNote}>
        <div className="note-editor-toolbar">
          <button
            className="note-back-button"
            type="button"
            onClick={returnToLibrary}
          >
            <span aria-hidden="true">‹</span> Todas as notas
          </button>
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
                Lixeira
              </button>
            )}
          </div>
        </div>

        <div className="note-document-heading">
          <p className="note-breadcrumb">
            Notas <span aria-hidden="true">›</span>{' '}
            {selectedCategory
              ? `${selectedCategory.emoji} ${selectedCategory.name}`
              : showArchived
                ? 'Arquivadas'
                : 'Sem categoria'}
          </p>
          {editorMode === 'write' && !showArchived ? (
            <label className="note-title-field" htmlFor="note-title">
              <span className="sr-only">Título</span>
              <input
                id="note-title"
                value={draft.title}
                onChange={(event) =>
                  setDraft((current) => ({
                    ...current,
                    title: event.target.value,
                  }))
                }
                placeholder="Título da nota"
                autoFocus
              />
            </label>
          ) : (
            <h1 id="note-document-title">{draft.title || 'Nota sem título'}</h1>
          )}
          <div className="note-document-meta">
            <span>
              {selectedCategory
                ? `${selectedCategory.emoji} ${selectedCategory.name}`
                : 'Sem categoria'}
            </span>
            {selectedTask && <span>Vinculada a {selectedTask.title}</span>}
            {selectedNote && (
              <time dateTime={selectedNote.updatedAt}>
                Atualizada em {formatNoteDate(selectedNote.updatedAt)}
              </time>
            )}
          </div>
        </div>

        {!showArchived && (
          <div className="note-mode-toolbar" aria-label="Modo da nota">
            <button
              type="button"
              className={editorMode === 'write' ? 'is-active' : ''}
              aria-pressed={editorMode === 'write'}
              onClick={() => setEditorMode('write')}
            >
              Editar Markdown
            </button>
            <button
              type="button"
              className={editorMode === 'preview' ? 'is-active' : ''}
              aria-pressed={editorMode === 'preview'}
              onClick={() => setEditorMode('preview')}
            >
              Visualizar
            </button>
            {editorMode === 'write' && (
              <button
                className="primary-button"
                type="submit"
                disabled={!bridge}
              >
                Salvar
              </button>
            )}
          </div>
        )}

        {editorMode === 'write' && !showArchived ? (
          <div className="note-writing-area">
            <div className="note-reference-fields">
              <label className="note-field" htmlFor="note-category">
                <span>Categoria opcional</span>
                <select
                  id="note-category"
                  value={draft.categoryId ?? ''}
                  disabled={!bridge}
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
                      {category.emoji} {category.name}
                    </option>
                  ))}
                </select>
              </label>

              <label className="note-field" htmlFor="note-task">
                <span>Tarefa opcional</span>
                <select
                  id="note-task"
                  value={draft.taskId ?? ''}
                  disabled={!bridge}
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

            <label
              className="note-field note-markdown-field"
              htmlFor="note-content"
            >
              <span>Conteúdo Markdown</span>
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
              />
            </label>
          </div>
        ) : (
          <article className="note-document" aria-label="Conteúdo da nota">
            <div className="markdown-content">
              {draft.contentMarkdown ? (
                <ReactMarkdown>{draft.contentMarkdown}</ReactMarkdown>
              ) : (
                <p className="empty-state">
                  Esta nota ainda não possui conteúdo.
                </p>
              )}
            </div>
          </article>
        )}
      </form>
    </section>
  );
}
