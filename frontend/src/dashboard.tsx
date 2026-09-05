import type { Dashboard, DashboardTask } from './bridge';

function formatDuration(totalSeconds: number): string {
  const totalMinutes = Math.floor(totalSeconds / 60);
  const hours = Math.floor(totalMinutes / 60);
  const minutes = totalMinutes % 60;
  if (hours > 0) {
    return `${hours}h ${minutes}min`;
  }
  return `${minutes} min`;
}

function AttentionList({
  title,
  description,
  tasks,
  emptyMessage,
  kind,
  onOpenWeek,
}: {
  title: string;
  description: string;
  tasks: DashboardTask[];
  emptyMessage: string;
  kind: 'planning' | 'overdue';
  onOpenWeek: () => void;
}) {
  return (
    <article className={`attention-card is-${kind}`}>
      <div className="attention-card-heading">
        <div>
          <h2>{title}</h2>
          <p>{description}</p>
        </div>
        <strong aria-label={`${tasks.length} tarefas`}>{tasks.length}</strong>
      </div>
      {tasks.length > 0 ? (
        <ul>
          {tasks.map((task) => (
            <li key={task.id}>
              <span aria-hidden="true">{kind === 'planning' ? '⚠' : '⌛'}</span>
              <span>{task.title}</span>
            </li>
          ))}
        </ul>
      ) : (
        <p className="dashboard-empty">{emptyMessage}</p>
      )}
      <button className="dashboard-link" type="button" onClick={onOpenWeek}>
        Abrir planejamento semanal
      </button>
    </article>
  );
}

export function DashboardPage({
  dashboard,
  loading,
  onOpenWeek,
}: {
  dashboard: Dashboard | null;
  loading: boolean;
  onOpenWeek: () => void;
}) {
  return (
    <section className="page-content dashboard-page" aria-labelledby="dashboard-title">
      <header className="page-header dashboard-header">
        <div>
          <p className="eyebrow">VISÃO GERAL LOCAL</p>
          <h1 id="dashboard-title">Meu momento</h1>
        </div>
        <button className="primary-button" type="button" onClick={onOpenWeek}>
          Abrir semana
        </button>
      </header>

      {loading && !dashboard ? (
        <p className="dashboard-loading" role="status">
          Carregando sua visão geral...
        </p>
      ) : dashboard ? (
        <>
          <section className="dashboard-metrics" aria-label="Resumo das tarefas">
            <article className="metric-card is-pending">
              <span className="metric-icon" aria-hidden="true">⏳</span>
              <div>
                <span>Pendentes</span>
                <strong>{dashboard.pendingTasks}</strong>
              </div>
            </article>
            <article className="metric-card is-completed">
              <span className="metric-icon" aria-hidden="true">✅</span>
              <div>
                <span>Concluídas</span>
                <strong>{dashboard.completedTasks}</strong>
              </div>
            </article>
            <article className="metric-card is-time">
              <span className="metric-icon" aria-hidden="true">⏱️</span>
              <div>
                <span>Tempo realizado</span>
                <strong>{formatDuration(dashboard.totalActualTimeSeconds)}</strong>
              </div>
            </article>
            <article className="metric-card is-active">
              <span className="metric-icon" aria-hidden="true">▶️</span>
              <div>
                <span>Sessão atual</span>
                <strong>{dashboard.activeTask ? 'Em andamento' : 'Nenhuma'}</strong>
                {dashboard.activeTask && <small>{dashboard.activeTask.title}</small>}
              </div>
            </article>
          </section>

          <section className="dashboard-section" aria-labelledby="attention-title">
            <div className="dashboard-section-heading">
              <div>
                <p className="eyebrow">PRECISA DE ATENÇÃO</p>
                <h2 id="attention-title">Organize o que ficou para trás</h2>
              </div>
            </div>
            <div className="attention-grid">
              <AttentionList
                title="Planejamento perdido"
                description="A data planejada passou, mas a tarefa segue aberta."
                tasks={dashboard.planningMissedTasks}
                emptyMessage="Nenhum planejamento perdido."
                kind="planning"
                onOpenWeek={onOpenWeek}
              />
              <AttentionList
                title="Prazo vencido"
                description="O prazo final passou e a tarefa ainda não foi concluída."
                tasks={dashboard.overdueTasks}
                emptyMessage="Nenhum prazo final vencido."
                kind="overdue"
                onOpenWeek={onOpenWeek}
              />
            </div>
          </section>
        </>
      ) : (
        <p className="dashboard-loading" role="status">
          A visão geral ainda não está disponível.
        </p>
      )}
    </section>
  );
}
