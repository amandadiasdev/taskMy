import { useCallback, useEffect, useState, type FormEvent } from 'react';
import ReactMarkdown from 'react-markdown';
import {
  callBridge,
  type Category,
  type Note,
  type NoteBridge,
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
  categories,
  tasks,
  onNotice,
  onError,
}: {
  bridge: NoteBridge | null;
  categories: Category[];
  tasks: TaskOption[];
  onNotice: (message: string) => void;
  onError: (message: string) => void;
}) {
  const [notes, setNotes] = useState<Note[]>([]);
  const [selectedNoteId, setSelectedNoteId] = useState<number | null>(null);
  const [draft, setDraft] = useState<NoteDraft>(emptyDraft);
  const [loading, setLoading] = useState(false);

  const loadNotes = useCallback(async () => {
    if (!bridge) return;

    setLoading(true);
    try {
      const response = await callBridge<{ notes: Note[] }>(bridge.list_notes);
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
  }, [bridge, onError]);

  useEffect(() => {
    void loadNotes();
  }, [loadNotes]);

  function selectNote(note: Note) {
    setSelectedNoteId(note.id);
    setDraft(draftFromNote(note));
  }

  function startNewNote() {
    setSelectedNoteId(null);
    setDraft(emptyDraft);
  }

  function storeNote(note: Note) {
    setNotes((current) => [
      note,
      ...current.filter((item) => item.id !== note.id),
    ]);
    setSelectedNoteId(note.id);
    setDraft(draftFromNote(note));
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

  return (
    <section className="notes-page" aria-labelledby="notes-title">
      <header className="page-header notes-header">
        <div>
          <p className="eyebrow">CONTEÚDO EM MARKDOWN</p>
          <h1 id="notes-title">Minhas notas</h1>
        </div>
        <button
          className="primary-button"
          type="button"
          onClick={startNewNote}
          disabled={!bridge}
        >
          + Nova nota
        </button>
      </header>

      <div className="notes-layout">
        <aside className="note-list" aria-label="Notas salvas">
          <div className="note-list-heading">
            <strong>Notas</strong>
            <span>{loading ? 'Carregando...' : notes.length}</span>
          </div>
          {notes.length === 0 && !loading ? (
            <p className="empty-state">Crie sua primeira nota em Markdown.</p>
          ) : (
            notes.map((note) => (
              <button
                className={`note-list-item ${selectedNoteId === note.id ? 'is-selected' : ''}`}
                type="button"
                key={note.id}
                onClick={() => selectNote(note)}
                aria-pressed={selectedNoteId === note.id}
              >
                <strong>{note.title}</strong>
                <span>{note.contentMarkdown || 'Nota sem conteúdo'}</span>
              </button>
            ))
          )}
        </aside>

        <form className="note-editor" onSubmit={saveNote}>
          <div className="note-editor-toolbar">
            <strong>{selectedNoteId === null ? 'Nova nota' : 'Editar nota'}</strong>
            <button className="primary-button" type="submit" disabled={!bridge}>
              Salvar
            </button>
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
              disabled={!bridge}
            />
          </label>

          <div className="note-reference-fields">
            <label className="note-field" htmlFor="note-category">
              <span>Categoria opcional</span>
              <select
                id="note-category"
                value={draft.categoryId ?? ''}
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
                disabled={!bridge}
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
