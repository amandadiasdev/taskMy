import type { Dashboard, DashboardTask } from './bridge';

function formatDay(value: string): string {
  return new Date(`${value}T12:00:00`).toLocaleDateString('pt-BR', {
    weekday: 'short', day: '2-digit', month: 'short',
  });
}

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
  onOpenTask,
}: {
  title: string;
  description: string;
  tasks: DashboardTask[];
  emptyMessage: string;
  kind: 'planning' | 'overdue';
  onOpenWeek: () => void;
  onOpenTask: (id: number) => void;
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
              <span aria-hidden="true">{kind === 'planning' ? '⚠️' : '⌛'}</span>
              <button type="button" onClick={() => onOpenTask(task.id)}>{task.title}</button>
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
  onOpenTask,
  onOpenGifts,
}: {
  dashboard: Dashboard | null;
  loading: boolean;
  onOpenWeek: () => void;
  onOpenTask: (id: number) => void;
  onOpenGifts: (id?: number) => void;
}) {
  return (
    <section className="page-content dashboard-page" aria-labelledby="dashboard-title">
      <header className="page-header dashboard-header">
        <div>
          <p className="eyebrow">UM DIA DE CADA VEZ</p>
          <h1 id="dashboard-title">Hoje e próximos dias</h1>
          <p className="overview-intro">Suas tarefas, prazos e pessoas para lembrar.</p>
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
          <section className="overview-days" aria-label="Tarefas de hoje e dos próximos dois dias">
            {dashboard.days.map((day, index) => (
              <article className={`overview-day ${index === 0 ? 'is-today' : ''}`} key={day.date} data-day={day.date}>
                <header className="overview-day-heading">
                  <div>
                    <p className="eyebrow">{formatDay(day.date)}</p>
                    <h2>{['Hoje', 'Amanhã', 'Depois de amanhã'][index]}</h2>
                  </div>
                  <span className="overview-count" title="Tarefas pendentes">{day.tasks.filter(task => !task.completed).length}</span>
                </header>
                {day.tasks.length ? <ul className="overview-task-list">
                  {day.tasks.map(task => <li key={task.id}>
                    <button type="button" className={`overview-task ${task.completed ? 'is-completed' : ''}`}
                      onClick={() => onOpenTask(task.id)}>
                      <span className="overview-task-title">{task.title}</span>
                      <span className="overview-task-labels">
                        {task.planned && <span>Planejada</span>}
                        {task.due && <span className="is-due">Prazo final</span>}
                        {task.completed && <span className="is-done">✓ Concluída</span>}
                      </span>
                    </button>
                  </li>)}
                </ul> : <p className="overview-empty">Nenhuma tarefa planejada ou com prazo neste dia.</p>}
              </article>
            ))}
          </section>

          <section className="overview-birthdays" aria-labelledby="birthdays-title">
            <header className="overview-birthday-heading">
              <div><p className="eyebrow">PESSOAS QUERIDAS</p><h2 id="birthdays-title">Aniversários nos próximos 30 dias</h2></div>
              <button className="secondary-button" type="button" onClick={() => onOpenGifts()}>Abrir Presentes</button>
            </header>
            {dashboard.birthdays.length ? <ul className="overview-birthday-list">
              {dashboard.birthdays.map(person => <li key={person.id}>
                <span className="birthday-icon" aria-hidden="true">🎂</span>
                <div><strong>{person.name}</strong><span>{formatDay(person.date)}</span></div>
                <span className={`birthday-countdown ${person.daysUntil === 0 ? 'is-today' : ''}`}>
                  {person.daysUntil === 0 ? 'Hoje!' : person.daysUntil === 1 ? 'Amanhã' : `Em ${person.daysUntil} dias`}
                </span>
                <button className="secondary-button" type="button" aria-label={`Ver presentes de ${person.name}`}
                  onClick={() => onOpenGifts(person.id)}>Ver presentes</button>
              </li>)}
            </ul> : <p className="overview-empty">Nenhum aniversário neste período. Adicione as datas das pessoas na aba Presentes.</p>}
          </section>

          <div className="dashboard-section-heading"><p className="eyebrow">SEU RESUMO</p><h2>Andamento das tarefas</h2></div>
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
                <span>Em andamento</span>
                <strong>{dashboard.inProgressTasks}</strong>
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
                onOpenTask={onOpenTask}
              />
              <AttentionList
                title="Prazo vencido"
                description="O prazo final passou e a tarefa ainda não foi concluída."
                tasks={dashboard.overdueTasks}
                emptyMessage="Nenhum prazo final vencido."
                kind="overdue"
                onOpenWeek={onOpenWeek}
                onOpenTask={onOpenTask}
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
