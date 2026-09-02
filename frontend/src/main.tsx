import {
  useCallback,
  useEffect,
  useMemo,
  useState,
  type FormEvent,
  type KeyboardEvent,
} from 'react';
import { createRoot } from 'react-dom/client';
import brandLogo from '../../BrandKit/taskmy.png';
import {
  callBridge,
  connectBridge,
  type BridgeResponse,
  type TaskBridge,
} from './bridge';
import './styles.css';

type TaskStatus = 'not_started' | 'in_progress' | 'completed';

type Task = {
  id: number;
  title: string;
  status: TaskStatus;
  plannedDate: string | null;
  category: string | null;
  categoryColor: string | null;
  totalSubtasks: number;
  completedSubtasks: number;
  openSubtasks: number;
};

type WeekColumn = {
  label: string;
  plannedDate: string | null;
};

const dayNames = ['Backlog', 'Terça', 'Quarta'];

function toIsoDate(value: Date): string {
  return value.toISOString().slice(0, 10);
}

function getWeekStart(): Date {
  const today = new Date();
  today.setHours(0, 0, 0, 0);
  const daysSinceMonday = (today.getDay() + 6) % 7;
  today.setDate(today.getDate() - daysSinceMonday);
  return today;
}

function addDays(value: Date, amount: number): string {
  const result = new Date(value);
  result.setDate(result.getDate() + amount);
  return toIsoDate(result);
}

function formatDate(value: Date): string {
  return new Intl.DateTimeFormat('pt-BR', {
    day: '2-digit',
    month: 'long',
  }).format(value);
}

function App() {
  const [bridge, setBridge] = useState<TaskBridge | null>(null);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [selectedTaskId, setSelectedTaskId] = useState<number | null>(null);
  const [title, setTitle] = useState('');
  const [notice, setNotice] = useState('');
  const [bridgeError, setBridgeError] = useState('');
  const [loading, setLoading] = useState(false);
  const weekStart = useMemo(getWeekStart, []);

  const columns = useMemo<WeekColumn[]>(
    () => [
      { label: dayNames[0], plannedDate: null },
      { label: dayNames[1], plannedDate: addDays(weekStart, 1) },
      { label: dayNames[2], plannedDate: addDays(weekStart, 2) },
    ],
    [weekStart],
  );

  const loadTasks = useCallback(async () => {
    if (!bridge) return;

    setLoading(true);
    try {
      const response = await callBridge<{ tasks: Task[] }>(
        bridge.list_week_tasks,
        toIsoDate(weekStart),
      );
      if (response.ok) {
        setTasks(response.tasks);
        setBridgeError('');
      } else {
        setBridgeError(response.error.message);
      }
    } catch (error) {
      setBridgeError(
        error instanceof Error
          ? error.message
          : 'Não foi possível carregar as tarefas.',
      );
    } finally {
      setLoading(false);
    }
  }, [bridge, weekStart]);

  useEffect(() => {
    connectBridge()
      .then(setBridge)
      .catch((error: unknown) => {
        setBridgeError(
          error instanceof Error
            ? error.message
            : 'A ponte desktop não está disponível.',
        );
      });
  }, []);

  useEffect(() => {
    void loadTasks();
  }, [loadTasks]);

  async function handleCreateTask(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!bridge || !title.trim()) {
      setNotice('Informe um título para criar a tarefa.');
      return;
    }

    const response = await callBridge<{ task: Task }>(
      bridge.create_task,
      title,
    );
    if (!response.ok) {
      setNotice(response.error.message);
      return;
    }

    setTasks((current) => [...current, response.task]);
    setSelectedTaskId(response.task.id);
    setTitle('');
    setNotice('Tarefa criada no backlog.');
  }

  async function handleToggleTask(taskId: number) {
    if (!bridge) return;

    const response = await callBridge<{ task: Task }>(
      bridge.toggle_task_completion,
      taskId,
    );
    if (!response.ok) {
      setNotice(response.error.message);
      return;
    }

    setTasks((current) =>
      current.map((task) =>
        task.id === response.task.id ? response.task : task,
      ),
    );
    setNotice(
      response.task.status === 'completed'
        ? 'Tarefa concluída.'
        : 'Tarefa reaberta.',
    );
  }

  const completedCount = tasks.filter(
    (task) => task.status === 'completed',
  ).length;

  return (
    <main className="app-shell">
      <aside className="sidebar">
        <img className="brand-logo" src={brandLogo} alt="taskMy" />
        <p className="eyebrow">ORGANIZAÇÃO PESSOAL</p>
        <nav aria-label="Navegação principal">
          <a className="nav-item active" href="#week">
            <span aria-hidden="true">▦</span>
            Semana
          </a>
          <a className="nav-item" href="#backlog">
            <span aria-hidden="true">◫</span>
            Backlog
          </a>
        </nav>
        <div className="sidebar-footer">
          <div className="mini-stat">
            <strong>{completedCount}</strong>
            <span>concluídas</span>
          </div>
          <div className="mini-stat">
            <strong>{tasks.length - completedCount}</strong>
            <span>pendentes</span>
          </div>
        </div>
      </aside>

      <section className="page-content" id="week">
        <header className="page-header">
          <div>
            <p className="eyebrow">
              SEMANA DE {formatDate(weekStart).toUpperCase()}
            </p>
            <h1>Minha semana</h1>
          </div>
          <form className="capture-form" onSubmit={handleCreateTask}>
            <label htmlFor="new-task-title" className="sr-only">
              Título da nova tarefa
            </label>
            <input
              id="new-task-title"
              value={title}
              onChange={(event) => setTitle(event.target.value)}
              placeholder="Nova tarefa"
              disabled={!bridge}
            />
            <button className="primary-button" type="submit" disabled={!bridge}>
              + Capturar
            </button>
          </form>
        </header>

        <div className="week-toolbar">
          <strong>{formatDate(weekStart)}</strong>
          <span className="spacer" />
          <span className="data-pill">
            {loading ? 'Carregando...' : `${tasks.length} tarefas locais`}
          </span>
        </div>

        {bridgeError && (
          <div className="bridge-error" role="alert">
            <strong>Aplicativo desktop necessário.</strong>
            <span>{bridgeError}</span>
          </div>
        )}

        <div className="column-board">
          {columns.map((column) => {
            const columnTasks = tasks.filter(
              (task) => task.plannedDate === column.plannedDate,
            );
            return (
              <section className="day-column" key={column.label}>
                <div className="column-title">
                  <div>
                    <span className="day-dot" aria-hidden="true" />
                    <strong>{column.label}</strong>
                  </div>
                  <span>{columnTasks.length}</span>
                </div>
                <div className="task-stack">
                  {columnTasks.map((task) => (
                    <TaskCard
                      key={task.id}
                      task={task}
                      selected={selectedTaskId === task.id}
                      onSelect={setSelectedTaskId}
                      onToggle={handleToggleTask}
                    />
                  ))}
                  {columnTasks.length === 0 && (
                    <p className="empty-state">Nenhuma tarefa aqui ainda.</p>
                  )}
                </div>
              </section>
            );
          })}
        </div>
      </section>

      {notice && (
        <button
          className="notice"
          type="button"
          onClick={() => setNotice('')}
          aria-label="Fechar aviso"
        >
          {notice} <span aria-hidden="true">×</span>
        </button>
      )}
    </main>
  );
}

function TaskCard({
  task,
  selected,
  onSelect,
  onToggle,
}: {
  task: Task;
  selected: boolean;
  onSelect: (id: number) => void;
  onToggle: (id: number) => void;
}) {
  const statusLabel =
    task.status === 'completed'
      ? 'Concluída'
      : task.status === 'in_progress'
        ? 'Em andamento'
        : 'Não iniciada';

  function selectCard() {
    onSelect(task.id);
  }

  function handleCardKeyDown(event: KeyboardEvent<HTMLElement>) {
    if (event.key === 'Enter' || event.key === ' ') {
      event.preventDefault();
      selectCard();
    }
  }

  return (
    <article
      className={`task-card ${task.status === 'completed' ? 'is-done' : ''} ${selected ? 'is-selected' : ''}`}
      onClick={selectCard}
      onKeyDown={handleCardKeyDown}
      role="button"
      tabIndex={0}
      aria-label={`Selecionar tarefa ${task.title}`}
      aria-pressed={selected}
    >
      <div className="task-card-top">
        <button
          className={`completion-button ${task.status === 'completed' ? 'checked' : ''}`}
          type="button"
          aria-label={
            task.status === 'completed'
              ? `Reabrir tarefa ${task.title}`
              : `Concluir tarefa ${task.title}`
          }
          onClick={(event) => {
            event.stopPropagation();
            void onToggle(task.id);
          }}
        >
          {task.status === 'completed' ? '✓' : ''}
        </button>
        <span
          className="status-label"
          data-status={task.status}
          title={statusLabel}
        >
          {task.status === 'completed' ? '✓' : task.status === 'in_progress' ? '▶' : '○'}{' '}
          {statusLabel}
        </span>
      </div>
      <h2>{task.title}</h2>
      <div className="task-meta">
        <span>
          {task.totalSubtasks
            ? `${task.completedSubtasks}/${task.totalSubtasks} subtarefas`
            : 'Sem subtarefas'}
        </span>
        {task.openSubtasks > 0 && (
          <span className="blocked-label">{task.openSubtasks} aberta(s)</span>
        )}
      </div>
    </article>
  );
}

createRoot(document.getElementById('root')!).render(<App />);
