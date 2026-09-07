import { useEffect, useRef, useState } from 'react';
import type { TrashItem } from './bridge';

function formatRemovalDate(value: string): string {
  return new Intl.DateTimeFormat('pt-BR', {
    dateStyle: 'medium',
    timeStyle: 'short',
  }).format(new Date(value));
}

export function TrashPage({
  items,
  loading,
  onRestore,
  onDelete,
}: {
  items: TrashItem[];
  loading: boolean;
  onRestore: (item: TrashItem) => void;
  onDelete: (item: TrashItem) => Promise<boolean>;
}) {
  const [pendingDeletion, setPendingDeletion] = useState<TrashItem | null>(null);
  const [deleting, setDeleting] = useState(false);
  const [deleteError, setDeleteError] = useState('');
  const dialogRef = useRef<HTMLDialogElement>(null);
  const cancelRef = useRef<HTMLButtonElement>(null);
  const openerRef = useRef<HTMLButtonElement | null>(null);

  useEffect(() => {
    if (!pendingDeletion) return;
    const dialog = dialogRef.current;
    const opener = openerRef.current;
    dialog?.showModal();
    cancelRef.current?.focus();
    return () => {
      dialog?.close();
      if (opener?.isConnected) opener.focus();
    };
  }, [pendingDeletion]);

  async function confirmDeletion() {
    if (!pendingDeletion || deleting) return;
    setDeleting(true);
    setDeleteError('');
    try {
      if (await onDelete(pendingDeletion)) {
        setPendingDeletion(null);
      } else {
        setDeleteError('Não foi possível excluir o item. Tente novamente.');
      }
    } catch {
      setDeleteError('Não foi possível excluir o item. Tente novamente.');
    } finally {
      setDeleting(false);
    }
  }

  return (
    <section className="page-content trash-page" aria-labelledby="trash-title">
      <header className="page-header trash-header">
        <div>
          <p className="eyebrow">REMOÇÃO RECUPERÁVEL</p>
          <h1 id="trash-title">Lixeira</h1>
          <p>
            Seus itens permanecem seguros até você decidir restaurá-los.
          </p>
        </div>
      </header>

      {loading ? (
        <p className="trash-state" role="status">Carregando a lixeira...</p>
      ) : items.length === 0 ? (
        <div className="trash-state is-empty">
          <span aria-hidden="true">✓</span>
          <strong>A lixeira está vazia</strong>
          <p>Nenhum item aguarda restauração.</p>
        </div>
      ) : (
        <ul className="trash-list">
          {items.map((item) => (
            <li className="trash-item" key={`${item.kind}-${item.id}`}>
              <span className={`trash-kind is-${item.kind}`}>
                {{ task: 'Tarefa', note: 'Nota', gift: 'Presente', gift_person: 'Lista de presentes' }[item.kind]}
              </span>
              <div>
                <strong>{item.title}</strong>
                <small>Removida em {formatRemovalDate(item.trashedAt)}</small>
              </div>
              <div className="trash-item-actions">
                <button
                  className="secondary-button"
                  type="button"
                  onClick={() => onRestore(item)}
                >
                  Restaurar
                </button>
                <button
                  className="danger-button"
                  type="button"
                  onClick={(event) => {
                    openerRef.current = event.currentTarget;
                    setDeleteError('');
                    setPendingDeletion(item);
                  }}
                >
                  Excluir permanentemente
                </button>
              </div>
            </li>
          ))}
        </ul>
      )}
      {pendingDeletion && (
        <dialog
          ref={dialogRef}
          className="note-trash-dialog permanent-delete-dialog"
          aria-labelledby="permanent-delete-title"
          aria-describedby="permanent-delete-description"
          aria-busy={deleting}
          onKeyDown={(event) => {
            if (event.key !== 'Tab') return;
            const buttons = event.currentTarget.querySelectorAll<HTMLButtonElement>('button:not(:disabled)');
            const first = buttons[0];
            const last = buttons[buttons.length - 1];
            if (!first) {
              event.preventDefault();
            } else if (event.shiftKey && document.activeElement === first) {
              event.preventDefault();
              last.focus();
            } else if (!event.shiftKey && document.activeElement === last) {
              event.preventDefault();
              first.focus();
            }
          }}
          onCancel={(event) => {
            event.preventDefault();
            if (!deleting) setPendingDeletion(null);
          }}
        >
          <button
            className="note-trash-close"
            type="button"
            aria-label="Fechar confirmação"
            disabled={deleting}
            onClick={() => setPendingDeletion(null)}
          >
            <span aria-hidden="true">×</span>
          </button>
          <div className="note-trash-heading">
            <span className="note-trash-icon ui-emoji" aria-hidden="true">🗑️</span>
            <div>
              <p className="eyebrow">EXCLUSÃO PERMANENTE</p>
              <h2 id="permanent-delete-title">
                Excluir {{ note: 'esta nota', task: 'esta tarefa', gift: 'este presente', gift_person: 'esta lista' }[pendingDeletion.kind]}?
              </h2>
            </div>
          </div>
          <p id="permanent-delete-description">
            <strong>“{pendingDeletion.title}”</strong> será excluída permanentemente.
            {' '}Esta ação não pode ser desfeita.
            {pendingDeletion.kind === 'gift_person' && ' Todos os presentes desta pessoa também serão excluídos.'}
          </p>
          {deleteError && <p className="trash-blocked-message" role="alert">{deleteError}</p>}
          <div className="note-trash-actions">
            <button
              ref={cancelRef}
              className="secondary-button"
              type="button"
              autoFocus
              disabled={deleting}
              onClick={() => setPendingDeletion(null)}
            >
              Cancelar
            </button>
            <button
              className="danger-button"
              type="button"
              disabled={deleting}
              onClick={() => void confirmDeletion()}
            >
              {deleting ? 'Excluindo...' : 'Excluir permanentemente'}
            </button>
          </div>
        </dialog>
      )}
    </section>
  );
}
