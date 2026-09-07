import { useCallback, useEffect, useRef, useState, type FormEvent } from 'react';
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
  onDirtyChange,
  requestedNote,
}: {
  requestedNote?: Note | null;
  bridge: NoteBridge | null;
  trashBridge: TrashBridge | null;
  categories: Category[];
  tasks: TaskOption[];
  onNotice: (message: string) => void;
  onError: (message: string) => void;
  onDirtyChange: (dirty: boolean) => void;
}) {
  const [notes, setNotes] = useState<Note[]>([]);
  const [selectedNoteId, setSelectedNoteId] = useState<number | null>(null);
  const [draft, setDraft] = useState<NoteDraft>(emptyDraft);
  const [view, setView] = useState<NotesView>('library');
  const [editorMode, setEditorMode] = useState<EditorMode>('preview');
  const [loading, setLoading] = useState(false);
  const [transferring, setTransferring] = useState(false);
  const [saving, setSaving] = useState(false);
  const savingRef = useRef(false);
  const [categoryFilter, setCategoryFilter] = useState('');
  const [showArchived, setShowArchived] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [trashConfirmationOpen, setTrashConfirmationOpen] = useState(false);
  const selectedNote = notes.find((note) => note.id === selectedNoteId);
  const originalDraft = selectedNote ? draftFromNote(selectedNote) : emptyDraft;
  const dirty = view === 'editor' && (
    draft.title !== originalDraft.title ||
    draft.contentMarkdown !== originalDraft.contentMarkdown ||
    draft.categoryId !== originalDraft.categoryId ||
    draft.taskId !== originalDraft.taskId
  );

  useEffect(() => {
    onDirtyChange(dirty);
    return () => onDirtyChange(false);
  }, [dirty, onDirtyChange]);

  function canDiscardDraft(): boolean {
    return !dirty || window.confirm('Descartar as alterações não salvas desta nota?');
  }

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

  useEffect(() => {
    if (!requestedNote) return;
    setShowArchived(requestedNote.archived);
    setNotes(current => [requestedNote, ...current.filter(note => note.id !== requestedNote.id)]);
    openNote(requestedNote);
  }, [requestedNote]);

  function openNote(note: Note) {
    setTrashConfirmationOpen(false);
    setSelectedNoteId(note.id);
    setDraft(draftFromNote(note));
    setEditorMode('preview');
    setView('editor');
  }

  function startNewNote() {
    setTrashConfirmationOpen(false);
    setShowArchived(false);
    setSearchQuery('');
    setSelectedNoteId(null);
    setDraft(emptyDraft);
    setEditorMode('write');
    setView('editor');
  }

  function returnToLibrary() {
    setTrashConfirmationOpen(false);
    setSelectedNoteId(null);
    setDraft(emptyDraft);
    setView('library');
  }

  function storeNote(note: Note, replaceDraft = true) {
    setNotes((current) =>
      [note, ...current.filter((item) => item.id !== note.id)].sort(
        (first, second) =>
          Number(second.pinned) - Number(first.pinned) ||
          second.updatedAt.localeCompare(first.updatedAt),
      ),
    );
    setSelectedNoteId(note.id);
    if (replaceDraft) setDraft(draftFromNote(note));
    setView('editor');
  }

  function showNoteList(archived: boolean) {
    setTrashConfirmationOpen(false);
    setShowArchived(archived);
    setSelectedNoteId(null);
    setDraft(emptyDraft);
    setView('library');
  }

  function changeSearchQuery(value: string) {
    setTrashConfirmationOpen(false);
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
      storeNote(response.note, false);
      onNotice(response.note.pinned ? 'Nota fixada.' : 'Nota desafixada.');
    } catch (error) {
      onNotice(
        error instanceof Error ? error.message : 'Não foi possível fixar a nota.',
      );
    }
  }

  async function archiveNote() {
    if (!bridge || selectedNoteId === null || !canDiscardDraft()) return;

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

  function requestMoveNoteToTrash() {
    if (!trashBridge || selectedNoteId === null || !canDiscardDraft()) return;
    setTrashConfirmationOpen(true);
  }

  async function confirmMoveNoteToTrash() {
    if (!trashBridge || selectedNoteId === null) return;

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
    if (!bridge || savingRef.current) return;
    savingRef.current = true;
    setSaving(true);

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
    } finally {
      savingRef.current = false;
      setSaving(false);
    }
  }

  const selectedCategoryIsUnavailable =
    draft.categoryId !== null &&
    !categories.some((category) => category.id === draft.categoryId);
  const selectedTaskIsUnavailable =
    draft.taskId !== null && !tasks.some((task) => task.id === draft.taskId);
  const selectedCategory = categories.find(
    (category) => category.id === draft.categoryId,
  );
  const selectedTask = tasks.find((task) => task.id === draft.taskId);
  const library = buildNoteLibrary(notes.filter(note => !categoryFilter || (categoryFilter === 'none' ? note.categoryId === null : note.categoryId === Number(categoryFilter))), categories);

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
              data-new-note onClick={startNewNote}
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
            <label className="filter-control">Categoria<select aria-label="Filtrar notas por categoria" value={categoryFilter} onChange={e => setCategoryFilter(e.target.value)}><option value="">Todas</option><option value="none">Sem categoria</option>{categories.map(category => <option key={category.id} value={category.id}>{category.name}{category.archived ? ' (arquivada)' : ''}</option>)}</select></label>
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
      aria-busy={saving}
      inert={saving}
    >
      <form className="note-editor" onSubmit={saveNote}>
        <div className="note-editor-toolbar">
          <button
            className="note-back-button"
            type="button"
            onClick={() => { if (canDiscardDraft()) returnToLibrary(); }}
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
                aria-label="Mover nota para a lixeira"
                title="Retirar esta nota das listas ativas"
                onClick={requestMoveNoteToTrash}
                disabled={!trashBridge}
              >
                Mover para a lixeira
              </button>
            )}
            {!showArchived && editorMode === 'preview' && (
              <button
                className="secondary-button note-edit-action"
                type="button"
                aria-label="Editar nota"
                title="Abrir os campos para editar esta nota"
                onClick={() => setEditorMode('write')}
              >
                <span className="ui-emoji" aria-hidden="true">✏️</span>
                Editar nota
              </button>
            )}
            {!showArchived && editorMode === 'write' && (
              <button
                className="primary-button"
                type="submit"
                disabled={!bridge || saving}
              >
                {saving ? 'Salvando...' : selectedNote ? 'Salvar alterações' : 'Salvar nota'}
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
                  {categories.filter(category => !category.archived || category.id === draft.categoryId).map((category) => (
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

            <div className="note-field note-markdown-field">
              <label htmlFor="note-content">Conteúdo Markdown</label>
              <div className="note-markdown-control">
                <button
                  className="note-preview-action"
                  type="button"
                  aria-label="Visualizar nota formatada"
                  title="Visualizar o conteúdo Markdown formatado"
                  onClick={() => setEditorMode('preview')}
                >
                  Visualizar nota
                </button>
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
              </div>
            </div>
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
      {trashConfirmationOpen && selectedNote && (
        <div
          className="note-trash-backdrop"
          onMouseDown={(event) => {
            if (event.target === event.currentTarget) {
              setTrashConfirmationOpen(false);
            }
          }}
        >
          <section
            className="note-trash-dialog"
            role="dialog"
            aria-modal="true"
            aria-labelledby="note-trash-title"
            aria-describedby="note-trash-description"
            onKeyDown={(event) => {
              if (event.key === 'Escape') {
                event.preventDefault();
                setTrashConfirmationOpen(false);
              }
            }}
          >
            <button
              className="note-trash-close"
              type="button"
              aria-label="Fechar confirmação"
              title="Cancelar e fechar"
              onClick={() => setTrashConfirmationOpen(false)}
            >
              <span aria-hidden="true">×</span>
            </button>
            <div className="note-trash-heading">
              <span className="note-trash-icon ui-emoji" aria-hidden="true">🗑️</span>
              <div>
                <p className="eyebrow">REMOÇÃO RECUPERÁVEL</p>
                <h2 id="note-trash-title">Mover esta nota para a lixeira?</h2>
              </div>
            </div>
            <p id="note-trash-description">
              A nota <strong>“{selectedNote.title}”</strong> sairá das notas
              ativas, mas poderá ser restaurada depois na tela Lixeira. Nada
              será apagado definitivamente.
            </p>
            <div className="note-trash-actions">
              <button
                className="secondary-button"
                type="button"
                autoFocus
                onClick={() => setTrashConfirmationOpen(false)}
              >
                Cancelar
              </button>
              <button
                className="danger-button"
                type="button"
                aria-label="Confirmar envio da nota para a lixeira"
                onClick={() => void confirmMoveNoteToTrash()}
              >
                Mover para a lixeira
              </button>
            </div>
          </section>
        </div>
      )}
    </section>
  );
}
