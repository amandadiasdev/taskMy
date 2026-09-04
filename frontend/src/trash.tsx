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
}: {
  items: TrashItem[];
  loading: boolean;
  onRestore: (item: TrashItem) => void;
}) {
  return (
    <section className="page-content trash-page" aria-labelledby="trash-title">
      <header className="page-header trash-header">
        <div>
          <p className="eyebrow">REMOÇÃO RECUPERÁVEL</p>
          <h1 id="trash-title">Lixeira</h1>
          <p>
            Tarefas e notas permanecem seguras até você decidir restaurá-las.
          </p>
        </div>
      </header>

      {loading ? (
        <p className="trash-state" role="status">Carregando a lixeira...</p>
      ) : items.length === 0 ? (
        <div className="trash-state is-empty">
          <span aria-hidden="true">✓</span>
          <strong>A lixeira está vazia</strong>
          <p>Nenhuma tarefa ou nota aguarda restauração.</p>
        </div>
      ) : (
        <ul className="trash-list">
          {items.map((item) => (
            <li className="trash-item" key={`${item.kind}-${item.id}`}>
              <span className={`trash-kind is-${item.kind}`}>
                {item.kind === 'task' ? 'Tarefa' : 'Nota'}
              </span>
              <div>
                <strong>{item.title}</strong>
                <small>Removida em {formatRemovalDate(item.trashedAt)}</small>
              </div>
              <button
                className="secondary-button"
                type="button"
                onClick={() => onRestore(item)}
              >
                Restaurar
              </button>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
