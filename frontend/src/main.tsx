import {
  useCallback,
  useEffect,
  useMemo,
  useState,
  type DragEvent,
  type FormEvent,
  type KeyboardEvent,
} from 'react';
import { createRoot } from 'react-dom/client';
import brandLogo from '../../BrandKit/taskmy.png';
import {
  callBridge,
  connectBackupBridge,
  connectBridge,
  connectDashboardBridge,
  connectNoteBridge,
  connectSearchBridge,
  connectTrashBridge,
  type BackupBridge,
  type Category,
  type Dashboard,
  type DashboardBridge,
  type NoteBridge,
  type SearchBridge,
  type SearchResult,
  type TaskBridge,
  type TrashBridge,
  type TrashItem,
} from './bridge';
import { DashboardPage } from './dashboard';
import { GlobalSearchPage } from './global-search';
import { NotesPage } from './notes';
import { SettingsPage } from './settings';
import { TrashPage } from './trash';
import './styles.css';

type TaskStatus = 'not_started' | 'in_progress' | 'completed';
type TaskPriority = 'low' | 'medium' | 'high';

type Subtask = {
  id: number;
  title: string;
  completed: boolean;
};

type Task = {
  id: number;
  title: string;
  description: string | null;
  priority: TaskPriority | null;
  plannedTimeMinutes: number | null;
  status: TaskStatus;
  plannedDate: string | null;
  dueDate: string | null;
  categoryId: number | null;
  category: string | null;
  categoryColor: string | null;
  totalSubtasks: number;
  completedSubtasks: number;
  openSubtasks: number;
  subtasks: Subtask[];
  actualTimeSeconds: number;
  activeWorkSessionId: number | null;
  planningMissed: boolean;
  overdue: boolean;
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

function formatDuration(totalSeconds: number): string {
  const totalMinutes = Math.floor(totalSeconds / 60);
  const hours = Math.floor(totalMinutes / 60);
  const minutes = totalMinutes % 60;
  if (hours > 0) {
    return `${hours}h ${minutes}min`;
  }
  return `${minutes} min`;
}

function App() {
  const [bridge, setBridge] = useState<TaskBridge | null>(null);
  const [dashboardBridge, setDashboardBridge] =
    useState<DashboardBridge | null>(null);
  const [noteBridge, setNoteBridge] = useState<NoteBridge | null>(null);
  const [searchBridge, setSearchBridge] = useState<SearchBridge | null>(null);
  const [trashBridge, setTrashBridge] = useState<TrashBridge | null>(null);
  const [backupBridge, setBackupBridge] = useState<BackupBridge | null>(null);
  const [activeView, setActiveView] = useState<
    'dashboard' | 'week' | 'notes' | 'trash' | 'settings' | 'search'
  >('dashboard');
  const [dashboard, setDashboard] = useState<Dashboard | null>(null);
  const [dashboardLoading, setDashboardLoading] = useState(false);
  const [trashItems, setTrashItems] = useState<TrashItem[]>([]);
  const [trashLoading, setTrashLoading] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [submittedSearch, setSubmittedSearch] = useState('');
  const [searchResults, setSearchResults] = useState<SearchResult[]>([]);
  const [searchLoading, setSearchLoading] = useState(false);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [selectedTaskId, setSelectedTaskId] = useState<number | null>(null);
  const [title, setTitle] = useState('');
  const [subtaskTitle, setSubtaskTitle] = useState('');
  const [categories, setCategories] = useState<Category[]>([]);
  const [categoryFilter, setCategoryFilter] = useState<number | null>(null);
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

  const selectedTask = tasks.find((task) => task.id === selectedTaskId);
  const activeTaskId = tasks.find(
    (task) => task.activeWorkSessionId !== null,
  )?.id ?? null;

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

  const loadCategories = useCallback(async () => {
    if (!bridge) return;

    try {
      const response = await callBridge<{ categories: Category[] }>(
        bridge.list_categories,
      );
      if (response.ok) {
        setCategories(response.categories);
      } else {
        setBridgeError(response.error.message);
      }
    } catch (error) {
      setBridgeError(
        error instanceof Error
          ? error.message
          : 'Não foi possível carregar as categorias.',
      );
    }
  }, [bridge]);

  const loadDashboard = useCallback(async () => {
    if (!dashboardBridge) return;

    setDashboardLoading(true);
    try {
      const response = await callBridge<{ dashboard: Dashboard }>(
        dashboardBridge.get_dashboard,
        toIsoDate(new Date()),
      );
      if (response.ok) {
        setDashboard(response.dashboard);
        setBridgeError('');
      } else {
        setBridgeError(response.error.message);
      }
    } catch (error) {
      setBridgeError(
        error instanceof Error
          ? error.message
          : 'Não foi possível carregar a visão geral.',
      );
    } finally {
      setDashboardLoading(false);
    }
  }, [dashboardBridge]);

  const loadTrash = useCallback(async () => {
    if (!trashBridge) return;

    setTrashLoading(true);
    try {
      const response = await callBridge<{ items: TrashItem[] }>(
        trashBridge.list_trash,
      );
      if (response.ok) {
        setTrashItems(response.items);
        setBridgeError('');
      } else {
        setBridgeError(response.error.message);
      }
    } catch (error) {
      setBridgeError(
        error instanceof Error
          ? error.message
          : 'Não foi possível carregar a lixeira.',
      );
    } finally {
      setTrashLoading(false);
    }
  }, [trashBridge]);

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
    connectDashboardBridge()
      .then(setDashboardBridge)
      .catch((error: unknown) => {
        setBridgeError(
          error instanceof Error
            ? error.message
            : 'A ponte da dashboard não está disponível.',
        );
      });
  }, []);

  useEffect(() => {
    connectNoteBridge()
      .then(setNoteBridge)
      .catch((error: unknown) => {
        setBridgeError(
          error instanceof Error
            ? error.message
            : 'A ponte de notas não está disponível.',
        );
      });
  }, []);

  useEffect(() => {
    connectSearchBridge()
      .then(setSearchBridge)
      .catch((error: unknown) => {
        setBridgeError(
          error instanceof Error
            ? error.message
            : 'A ponte de busca não está disponível.',
        );
      });
  }, []);

  useEffect(() => {
    connectTrashBridge()
      .then(setTrashBridge)
      .catch((error: unknown) => {
        setBridgeError(
          error instanceof Error
            ? error.message
            : 'A ponte da lixeira não está disponível.',
        );
      });
  }, []);

  useEffect(() => {
    connectBackupBridge()
      .then(setBackupBridge)
      .catch((error: unknown) => {
        setBridgeError(
          error instanceof Error
            ? error.message
            : 'A ponte de backups não está disponível.',
        );
      });
  }, []);

  useEffect(() => {
    void loadTasks();
  }, [loadTasks]);

  useEffect(() => {
    void loadCategories();
  }, [loadCategories]);

  useEffect(() => {
    if (activeView === 'dashboard') {
      void loadDashboard();
    }
  }, [activeView, loadDashboard]);

  useEffect(() => {
    if (activeView === 'trash') {
      void loadTrash();
    }
  }, [activeView, loadTrash]);

  function replaceTask(updatedTask: Task) {
    setTasks((current) =>
      current.map((task) =>
        task.id === updatedTask.id ? updatedTask : task,
      ),
    );
  }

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

  async function handleCreateCategory(
    name: string,
    color: string,
  ): Promise<boolean> {
    if (!bridge) return false;

    const response = await callBridge<{ category: Category }>(
      bridge.create_category,
      name,
      color,
    );
    if (!response.ok) {
      setNotice(response.error.message);
      return false;
    }

    setCategories((current) => [...current, response.category]);
    setNotice('Categoria criada.');
    return true;
  }

  async function handleUpdateCategory(
    categoryId: number,
    name: string,
    color: string,
  ): Promise<boolean> {
    if (!bridge) return false;

    const response = await callBridge<{ category: Category }>(
      bridge.update_category,
      categoryId,
      name,
      color,
    );
    if (!response.ok) {
      setNotice(response.error.message);
      return false;
    }

    setCategories((current) =>
      current.map((category) =>
        category.id === response.category.id ? response.category : category,
      ),
    );
    await loadTasks();
    setNotice('Categoria atualizada.');
    return true;
  }

  async function handleArchiveCategory(categoryId: number): Promise<boolean> {
    if (!bridge) return false;

    const response = await callBridge<{ category: Category }>(
      bridge.archive_category,
      categoryId,
    );
    if (!response.ok) {
      setNotice(response.error.message);
      return false;
    }

    setCategories((current) =>
      current.filter((category) => category.id !== categoryId),
    );
    if (categoryFilter === categoryId) {
      setCategoryFilter(null);
    }
    setNotice('Categoria arquivada.');
    return true;
  }

  async function handleAssignTaskCategory(
    taskId: number,
    categoryId: number | null,
  ) {
    if (!bridge) return;

    const response = await callBridge<{ task: Task }>(
      bridge.assign_task_category,
      taskId,
      categoryId === null ? '' : String(categoryId),
    );
    if (!response.ok) {
      setNotice(response.error.message);
      return;
    }

    replaceTask(response.task);
    setNotice(categoryId === null ? 'Categoria removida.' : 'Categoria definida.');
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

    replaceTask(response.task);
    setNotice(
      response.task.status === 'completed'
        ? 'Tarefa concluída.'
        : 'Tarefa reaberta.',
    );
  }

  async function handleUpdateTaskDetails(
    taskId: number,
    updatedTitle: string,
    description: string,
    priority: TaskPriority | null,
    plannedTimeMinutes: number | null,
  ) {
    if (!bridge) return;

    const response = await callBridge<{ task: Task }>(
      bridge.update_task_details,
      taskId,
      updatedTitle,
      description,
      priority ?? '',
      plannedTimeMinutes === null ? '' : String(plannedTimeMinutes),
    );
    if (!response.ok) {
      setNotice(response.error.message);
      return;
    }

    replaceTask(response.task);
    setNotice('Detalhes da tarefa salvos.');
  }

  async function handleMoveTaskToTrash(taskId: number) {
    if (!trashBridge) return;
    const task = tasks.find((item) => item.id === taskId);
    if (
      !task ||
      !window.confirm(`Mover a tarefa ${task.title} para a lixeira?`)
    ) {
      return;
    }

    const response = await callBridge<{ item: TrashItem }>(
      trashBridge.move_task_to_trash,
      taskId,
    );
    if (!response.ok) {
      setNotice(response.error.message);
      return;
    }

    setTasks((current) => current.filter((item) => item.id !== taskId));
    setSelectedTaskId(null);
    setTrashItems((current) => [response.item, ...current]);
    setNotice('Tarefa movida para a lixeira.');
    void loadDashboard();
  }

  async function handleRestoreTrashItem(item: TrashItem) {
    if (!trashBridge) return;
    const method = item.kind === 'task'
      ? trashBridge.restore_task_from_trash
      : trashBridge.restore_note_from_trash;
    const response = await callBridge<{ item: TrashItem }>(method, item.id);
    if (!response.ok) {
      setNotice(response.error.message);
      return;
    }

    setTrashItems((current) =>
      current.filter(
        (currentItem) =>
          currentItem.kind !== item.kind || currentItem.id !== item.id,
      ),
    );
    setNotice(item.kind === 'task' ? 'Tarefa restaurada.' : 'Nota restaurada.');
    if (item.kind === 'task') {
      void loadTasks();
      void loadDashboard();
    }
  }

  async function handlePlanTask(taskId: number, plannedDate: string | null) {
    if (!bridge) return;

    const response = await callBridge<{ task: Task }>(
      bridge.plan_task,
      taskId,
      plannedDate ?? '',
    );
    if (!response.ok) {
      setNotice(response.error.message);
      return;
    }

    replaceTask(response.task);
    setNotice(
      plannedDate
        ? 'Tarefa planejada para este dia.'
        : 'Tarefa voltou para o backlog.',
    );
  }

  async function handleSetDueDate(taskId: number, dueDate: string | null) {
    if (!bridge) return;

    const response = await callBridge<{ task: Task }>(
      bridge.set_due_date,
      taskId,
      dueDate ?? '',
    );
    if (!response.ok) {
      setNotice(response.error.message);
      return;
    }

    replaceTask(response.task);
    setNotice(dueDate ? 'Prazo final definido.' : 'Prazo final removido.');
  }

  async function handleAddSubtask(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!bridge || !selectedTask || !subtaskTitle.trim()) {
      setNotice('Informe um título para criar a subtarefa.');
      return;
    }

    const response = await callBridge<{ task: Task }>(
      bridge.add_subtask,
      selectedTask.id,
      subtaskTitle,
    );
    if (!response.ok) {
      setNotice(response.error.message);
      return;
    }

    replaceTask(response.task);
    setSubtaskTitle('');
    setNotice('Subtarefa adicionada.');
  }

  async function handleToggleSubtask(taskId: number, subtaskId: number) {
    if (!bridge) return;

    const response = await callBridge<{ task: Task }>(
      bridge.toggle_subtask,
      taskId,
      subtaskId,
    );
    if (!response.ok) {
      setNotice(response.error.message);
      return;
    }

    replaceTask(response.task);
  }

  async function handleStartWorkSession(taskId: number) {
    if (!bridge) return;

    const response = await callBridge<{ task: Task }>(
      bridge.start_work_session,
      taskId,
    );
    if (!response.ok) {
      setNotice(response.error.message);
      return;
    }

    replaceTask(response.task);
    setNotice('Sessão de trabalho iniciada.');
  }

  async function handleStopWorkSession(taskId: number) {
    if (!bridge) return;

    const response = await callBridge<{ task: Task }>(
      bridge.stop_work_session,
      taskId,
    );
    if (!response.ok) {
      setNotice(response.error.message);
      return;
    }

    replaceTask(response.task);
    setNotice('Sessão de trabalho encerrada.');
  }

  async function handleGlobalSearch(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const normalizedQuery = searchQuery.trim();
    if (!searchBridge || !normalizedQuery) {
      setNotice('Informe um termo para buscar tarefas e notas.');
      return;
    }

    setSearchLoading(true);
    setActiveView('search');
    try {
      const response = await callBridge<{ results: SearchResult[] }>(
        searchBridge.search,
        normalizedQuery,
      );
      if (!response.ok) {
        setBridgeError(response.error.message);
        return;
      }

      setSubmittedSearch(normalizedQuery);
      setSearchResults(response.results);
      setBridgeError('');
    } catch (error) {
      setBridgeError(
        error instanceof Error
          ? error.message
          : 'Não foi possível realizar a busca.',
      );
    } finally {
      setSearchLoading(false);
    }
  }

  async function handleDrop(
    event: DragEvent<HTMLElement>,
    plannedDate: string | null,
  ) {
    event.preventDefault();
    const taskId = Number(event.dataTransfer.getData('text/taskmy-id'));
    if (!Number.isInteger(taskId)) return;
    await handlePlanTask(taskId, plannedDate);
  }

  const completedCount = tasks.filter(
    (task) => task.status === 'completed',
  ).length;
  const sidebarCompletedCount = dashboard?.completedTasks ?? completedCount;
  const sidebarPendingCount =
    dashboard?.pendingTasks ?? tasks.length - completedCount;
  const visibleTasks = tasks.filter(
    (task) => categoryFilter === null || task.categoryId === categoryFilter,
  );

  return (
    <main className="app-shell">
      <aside className="sidebar">
        <img className="brand-logo" src={brandLogo} alt="taskMy" />
        <p className="eyebrow">ORGANIZAÇÃO PESSOAL</p>
        <nav aria-label="Navegação principal">
          <button
            className={`nav-item ${activeView === 'dashboard' ? 'active' : ''}`}
            type="button"
            onClick={() => setActiveView('dashboard')}
          >
            <span aria-hidden="true">⌂</span>
            Visão geral
          </button>
          <button
            className={`nav-item ${activeView === 'week' ? 'active' : ''}`}
            type="button"
            onClick={() => setActiveView('week')}
          >
            <span aria-hidden="true">▦</span>
            Semana
          </button>
          <button
            className={`nav-item ${activeView === 'notes' ? 'active' : ''}`}
            type="button"
            onClick={() => setActiveView('notes')}
          >
            <span aria-hidden="true">✎</span>
            Notas
          </button>
          <button
            className="nav-item"
            type="button"
            onClick={() => setActiveView('week')}
          >
            <span aria-hidden="true">◫</span>
            Backlog
          </button>
          <button
            className={`nav-item ${activeView === 'trash' ? 'active' : ''}`}
            type="button"
            onClick={() => setActiveView('trash')}
          >
            <span aria-hidden="true">♲</span>
            Lixeira
          </button>
          <button
            className={`nav-item ${activeView === 'settings' ? 'active' : ''}`}
            type="button"
            onClick={() => setActiveView('settings')}
          >
            <span aria-hidden="true">⚙</span>
            Configurações
          </button>
        </nav>
        <form
          className="global-search-form"
          role="search"
          onSubmit={handleGlobalSearch}
        >
          <label htmlFor="global-search">Busca global</label>
          <div>
            <input
              id="global-search"
              type="search"
              value={searchQuery}
              onChange={(event) => setSearchQuery(event.target.value)}
              placeholder="Tarefas e notas"
              disabled={!searchBridge}
            />
            <button type="submit" disabled={!searchBridge}>
              Buscar
            </button>
          </div>
        </form>
        <CategoryManager
          categories={categories}
          onCreate={handleCreateCategory}
          onUpdate={handleUpdateCategory}
          onArchive={handleArchiveCategory}
        />
        <div className="sidebar-footer">
          <div className="mini-stat">
            <strong>{sidebarCompletedCount}</strong>
            <span>concluídas</span>
          </div>
          <div className="mini-stat">
            <strong>{sidebarPendingCount}</strong>
            <span>pendentes</span>
          </div>
        </div>
      </aside>

      {activeView === 'dashboard' ? (
        <DashboardPage
          dashboard={dashboard}
          loading={dashboardLoading}
          onOpenWeek={() => setActiveView('week')}
        />
      ) : activeView === 'week' ? (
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
          <label className="category-filter" htmlFor="category-filter">
            <span>Filtrar</span>
            <select
              id="category-filter"
              value={categoryFilter ?? ''}
              onChange={(event) =>
                setCategoryFilter(
                  event.target.value ? Number(event.target.value) : null,
                )
              }
            >
              <option value="">Todas as categorias</option>
              {categories.map((category) => (
                <option key={category.id} value={category.id}>
                  {category.name}
                </option>
              ))}
            </select>
          </label>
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

        <p className="planning-hint">
          Arraste uma tarefa entre as colunas ou selecione o dia no painel da tarefa.
        </p>

        <div className="column-board">
          {columns.map((column) => {
            const columnTasks = visibleTasks.filter(
              (task) => task.plannedDate === column.plannedDate,
            );
            return (
              <section
                className="day-column"
                key={column.label}
                onDragOver={(event) => event.preventDefault()}
                onDrop={(event) => void handleDrop(event, column.plannedDate)}
              >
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
                      onDragStart={(event, taskId) => {
                        event.dataTransfer.effectAllowed = 'move';
                        event.dataTransfer.setData(
                          'text/taskmy-id',
                          String(taskId),
                        );
                      }}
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

        {selectedTask && (
          <div
            className="task-detail-backdrop"
            onMouseDown={(event) => {
              if (event.target === event.currentTarget) {
                setSelectedTaskId(null);
              }
            }}
          >
            <TaskDetails
              task={selectedTask}
              columns={columns}
              subtaskTitle={subtaskTitle}
              onSubtaskTitleChange={setSubtaskTitle}
              onPlan={handlePlanTask}
              onDueDate={handleSetDueDate}
              onAddSubtask={handleAddSubtask}
              onToggleSubtask={handleToggleSubtask}
              onUpdateDetails={handleUpdateTaskDetails}
              categories={categories}
              onCategory={handleAssignTaskCategory}
              activeTaskId={activeTaskId}
              onStartWorkSession={handleStartWorkSession}
              onStopWorkSession={handleStopWorkSession}
              onMoveToTrash={handleMoveTaskToTrash}
              onClose={() => setSelectedTaskId(null)}
            />
          </div>
        )}
      </section>
      ) : activeView === 'notes' ? (
        <section className="page-content">
          <NotesPage
            bridge={noteBridge}
            trashBridge={trashBridge}
            categories={categories}
            tasks={tasks.map((task) => ({ id: task.id, title: task.title }))}
            onNotice={setNotice}
            onError={setBridgeError}
          />
          {bridgeError && (
            <div className="bridge-error notes-bridge-error" role="alert">
              <strong>Não foi possível acessar as notas.</strong>
              <span>{bridgeError}</span>
            </div>
          )}
        </section>
      ) : activeView === 'trash' ? (
        <TrashPage
          items={trashItems}
          loading={trashLoading}
          onRestore={(item) => void handleRestoreTrashItem(item)}
        />
      ) : activeView === 'settings' ? (
        <SettingsPage bridge={backupBridge} />
      ) : (
        <section className="page-content">
          <GlobalSearchPage
            query={submittedSearch || searchQuery.trim()}
            results={searchResults}
            loading={searchLoading}
          />
          {bridgeError && (
            <div className="bridge-error search-bridge-error" role="alert">
              <strong>Não foi possível realizar a busca.</strong>
              <span>{bridgeError}</span>
            </div>
          )}
        </section>
      )}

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
  onDragStart,
}: {
  task: Task;
  selected: boolean;
  onSelect: (id: number) => void;
  onToggle: (id: number) => void;
  onDragStart: (event: DragEvent<HTMLElement>, taskId: number) => void;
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
      onDragStart={(event) => onDragStart(event, task.id)}
      role="button"
      tabIndex={0}
      draggable
      aria-label={`Abrir detalhes da tarefa ${task.title}`}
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
      {task.category && (
        <span className="category-label">
          <span
            className="category-swatch"
            style={{ backgroundColor: task.categoryColor ?? '#7A8B99' }}
            aria-hidden="true"
          />
          {task.category}
        </span>
      )}
      <div className="task-meta">
        <span>
          {task.totalSubtasks
            ? `${task.completedSubtasks}/${task.totalSubtasks} subtarefas`
            : 'Sem subtarefas'}
        </span>
        {task.openSubtasks > 0 && (
          <span className="blocked-label">{task.openSubtasks} aberta(s)</span>
        )}
        <span>{formatDuration(task.actualTimeSeconds)} realizados</span>
      </div>
      {(task.planningMissed || task.overdue) && (
        <div className="task-alerts" aria-label="Alertas da tarefa">
          {task.planningMissed && (
            <span className="planning-missed-label">
              <span aria-hidden="true">⚠</span> Planejamento perdido
            </span>
          )}
          {task.overdue && (
            <span className="overdue-label">
              <span aria-hidden="true">⌛</span> Prazo vencido
            </span>
          )}
        </div>
      )}
    </article>
  );
}

function TaskDetails({
  task,
  columns,
  categories,
  subtaskTitle,
  onSubtaskTitleChange,
  onPlan,
  onDueDate,
  onCategory,
  onAddSubtask,
  onToggleSubtask,
  onUpdateDetails,
  activeTaskId,
  onStartWorkSession,
  onStopWorkSession,
  onMoveToTrash,
  onClose,
}: {
  task: Task;
  columns: WeekColumn[];
  categories: Category[];
  subtaskTitle: string;
  onSubtaskTitleChange: (value: string) => void;
  onPlan: (taskId: number, plannedDate: string | null) => void;
  onDueDate: (taskId: number, dueDate: string | null) => void;
  onCategory: (taskId: number, categoryId: number | null) => void;
  onAddSubtask: (event: FormEvent<HTMLFormElement>) => void;
  onToggleSubtask: (taskId: number, subtaskId: number) => void;
  onUpdateDetails: (
    taskId: number,
    title: string,
    description: string,
    priority: TaskPriority | null,
    plannedTimeMinutes: number | null,
  ) => void;
  activeTaskId: number | null;
  onStartWorkSession: (taskId: number) => void;
  onStopWorkSession: (taskId: number) => void;
  onMoveToTrash: (taskId: number) => void;
  onClose: () => void;
}) {
  const sessionIsActive = task.activeWorkSessionId !== null;
  const anotherSessionIsActive =
    activeTaskId !== null && activeTaskId !== task.id;
  const [detailTitle, setDetailTitle] = useState(task.title);
  const [description, setDescription] = useState(task.description ?? '');
  const [priority, setPriority] = useState<TaskPriority | ''>(
    task.priority ?? '',
  );
  const [plannedTime, setPlannedTime] = useState(
    task.plannedTimeMinutes === null ? '' : String(task.plannedTimeMinutes),
  );

  useEffect(() => {
    setDetailTitle(task.title);
    setDescription(task.description ?? '');
    setPriority(task.priority ?? '');
    setPlannedTime(
      task.plannedTimeMinutes === null
        ? ''
        : String(task.plannedTimeMinutes),
    );
  }, [
    task.id,
    task.title,
    task.description,
    task.priority,
    task.plannedTimeMinutes,
  ]);

  useEffect(() => {
    function closeOnEscape(event: globalThis.KeyboardEvent) {
      if (event.key === 'Escape') {
        onClose();
      }
    }

    document.addEventListener('keydown', closeOnEscape);
    return () => document.removeEventListener('keydown', closeOnEscape);
  }, [onClose]);

  function handleDetailsSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    onUpdateDetails(
      task.id,
      detailTitle,
      description,
      priority || null,
      plannedTime ? Number(plannedTime) : null,
    );
  }

  return (
    <section
      className="task-details"
      role="dialog"
      aria-modal="true"
      aria-labelledby="selected-task-title"
    >
      <div className="detail-heading">
        <p className="eyebrow">TAREFA SELECIONADA</p>
        <div className="detail-title-row">
          <h2 id="selected-task-title">{task.title}</h2>
          <button
            className="detail-close-button"
            type="button"
            aria-label="Fechar detalhes da tarefa"
            onClick={onClose}
            autoFocus
          >
            <span aria-hidden="true">×</span>
          </button>
        </div>
        <form className="task-detail-form" onSubmit={handleDetailsSubmit}>
          <label className="detail-field" htmlFor="task-title">
            <span>Título</span>
            <input
              id="task-title"
              required
              value={detailTitle}
              onChange={(event) => setDetailTitle(event.target.value)}
            />
          </label>
          <label className="detail-field" htmlFor="task-description">
            <span>Descrição</span>
            <textarea
              id="task-description"
              rows={5}
              value={description}
              onChange={(event) => setDescription(event.target.value)}
              placeholder="Adicione contexto, links ou uma lista em Markdown"
            />
            <small>A descrição aceita formatação Markdown.</small>
          </label>
          <div className="detail-field-row">
            <label className="detail-field" htmlFor="task-priority">
              <span>Prioridade</span>
              <select
                id="task-priority"
                value={priority}
                onChange={(event) =>
                  setPriority(event.target.value as TaskPriority | '')
                }
              >
                <option value="">Sem prioridade</option>
                <option value="low">Baixa</option>
                <option value="medium">Média</option>
                <option value="high">Alta</option>
              </select>
            </label>
            <label className="detail-field" htmlFor="task-planned-time">
              <span>Tempo planejado</span>
              <div className="planned-time-input">
                <input
                  id="task-planned-time"
                  type="number"
                  min="1"
                  step="1"
                  value={plannedTime}
                  onChange={(event) => setPlannedTime(event.target.value)}
                  placeholder="60"
                />
                <span>min</span>
              </div>
            </label>
          </div>
          <button className="secondary-button" type="submit">
            Salvar detalhes
          </button>
        </form>
      </div>

      <div className="detail-controls">
        <label className="planning-control" htmlFor="task-planning">
          <span>Planejar em</span>
          <select
            id="task-planning"
            value={task.plannedDate ?? ''}
            onChange={(event) =>
              onPlan(task.id, event.target.value || null)
            }
          >
            {columns.map((column) => (
              <option key={column.label} value={column.plannedDate ?? ''}>
                {column.label}
              </option>
            ))}
          </select>
        </label>
        <label className="planning-control" htmlFor="task-due-date">
          <span>Prazo final</span>
          <input
            id="task-due-date"
            type="date"
            value={task.dueDate ?? ''}
            onChange={(event) =>
              onDueDate(task.id, event.target.value || null)
            }
          />
        </label>
        <label className="planning-control" htmlFor="task-category">
          <span>Categoria</span>
          <select
            id="task-category"
            value={task.categoryId ?? ''}
            onChange={(event) =>
              onCategory(
                task.id,
                event.target.value ? Number(event.target.value) : null,
              )
            }
          >
            <option value="">Sem categoria</option>
            {task.categoryId !== null &&
              task.category &&
              !categories.some((category) => category.id === task.categoryId) && (
                <option value={task.categoryId} disabled>
                  {task.category} (arquivada)
                </option>
              )}
            {categories.map((category) => (
              <option key={category.id} value={category.id}>
                {category.name}
              </option>
            ))}
          </select>
        </label>
        {task.dueDate && (
          <button
            className="clear-date-button"
            type="button"
            onClick={() => onDueDate(task.id, null)}
          >
            Remover prazo final
          </button>
        )}
        <div className="time-tracking-panel" aria-live="polite">
          <div className="time-summary">
            <span>Tempo realizado</span>
            <strong>{formatDuration(task.actualTimeSeconds)}</strong>
          </div>
          <button
            className={`time-button ${sessionIsActive ? 'is-active' : ''}`}
            type="button"
            disabled={
              !sessionIsActive &&
              (anotherSessionIsActive || task.status === 'completed')
            }
            onClick={() =>
              sessionIsActive
                ? onStopWorkSession(task.id)
                : onStartWorkSession(task.id)
            }
          >
            {sessionIsActive ? 'Parar sessão' : 'Iniciar sessão'}
          </button>
          {anotherSessionIsActive && (
            <small>Encerre a sessão ativa antes de iniciar outra.</small>
          )}
          {task.status === 'completed' && !sessionIsActive && (
            <small>Reabra a tarefa para iniciar uma sessão.</small>
          )}
        </div>
        <button
          className="danger-button"
          type="button"
          disabled={sessionIsActive}
          onClick={() => onMoveToTrash(task.id)}
        >
          Mover para a lixeira
        </button>
        {sessionIsActive && (
          <small className="trash-blocked-message">
            Encerre a sessão de trabalho antes de remover esta tarefa.
          </small>
        )}
      </div>

      {(task.planningMissed || task.overdue) && (
        <div className="detail-alerts" role="status">
          {task.planningMissed && (
            <span>
              <span aria-hidden="true">⚠</span> Planejamento perdido
            </span>
          )}
          {task.overdue && (
            <span>
              <span aria-hidden="true">⌛</span> Prazo vencido
            </span>
          )}
        </div>
      )}

      <div className="subtask-section">
        <div className="subtask-heading">
          <strong>Subtarefas</strong>
          <span>
            {task.completedSubtasks}/{task.totalSubtasks} concluídas
          </span>
        </div>
        {task.subtasks.length > 0 ? (
          <ul className="subtask-list">
            {task.subtasks.map((subtask) => (
              <li key={subtask.id}>
                <button
                  className={`subtask-toggle ${subtask.completed ? 'is-complete' : ''}`}
                  type="button"
                  aria-pressed={subtask.completed}
                  onClick={() => onToggleSubtask(task.id, subtask.id)}
                >
                  <span aria-hidden="true">
                    {subtask.completed ? '✓' : '○'}
                  </span>
                  {subtask.title}
                </button>
              </li>
            ))}
          </ul>
        ) : (
          <p className="subtask-empty">Adicione etapas menores para acompanhar o progresso.</p>
        )}
        <form className="subtask-form" onSubmit={onAddSubtask}>
          <label htmlFor="new-subtask-title" className="sr-only">
            Título da nova subtarefa
          </label>
          <input
            id="new-subtask-title"
            value={subtaskTitle}
            onChange={(event) => onSubtaskTitleChange(event.target.value)}
            placeholder="Nova subtarefa"
          />
          <button className="secondary-button" type="submit">
            Adicionar
          </button>
        </form>
      </div>
    </section>
  );
}

function CategoryManager({
  categories,
  onCreate,
  onUpdate,
  onArchive,
}: {
  categories: Category[];
  onCreate: (name: string, color: string) => Promise<boolean>;
  onUpdate: (
    categoryId: number,
    name: string,
    color: string,
  ) => Promise<boolean>;
  onArchive: (categoryId: number) => Promise<boolean>;
}) {
  const [name, setName] = useState('');
  const [color, setColor] = useState('#7A8B99');
  const [editingId, setEditingId] = useState<number | null>(null);

  function beginEdit(category: Category) {
    setEditingId(category.id);
    setName(category.name);
    setColor(category.color);
  }

  function cancelEdit() {
    setEditingId(null);
    setName('');
    setColor('#7A8B99');
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const succeeded =
      editingId === null
        ? await onCreate(name, color)
        : await onUpdate(editingId, name, color);
    if (succeeded) {
      cancelEdit();
    }
  }

  async function handleArchive(category: Category) {
    if (!window.confirm(`Arquivar a categoria ${category.name}?`)) return;
    await onArchive(category.id);
    if (editingId === category.id) {
      cancelEdit();
    }
  }

  return (
    <section className="category-manager" aria-labelledby="category-title">
      <div className="category-manager-heading">
        <strong id="category-title">Categorias</strong>
        {editingId !== null && (
          <button type="button" onClick={cancelEdit}>
            Cancelar
          </button>
        )}
      </div>
      <form className="category-form" onSubmit={handleSubmit}>
        <label htmlFor="category-name" className="sr-only">
          Nome da categoria
        </label>
        <input
          id="category-name"
          value={name}
          onChange={(event) => setName(event.target.value)}
          placeholder="Nova categoria"
        />
        <label htmlFor="category-color" className="sr-only">
          Cor da categoria
        </label>
        <input
          id="category-color"
          type="color"
          value={color}
          onChange={(event) => setColor(event.target.value)}
        />
        <button className="category-submit" type="submit">
          {editingId === null ? 'Adicionar' : 'Salvar'}
        </button>
      </form>
      <ul className="category-list">
        {categories.map((category) => (
          <li key={category.id} className="category-row">
            <span className="category-row-name">
              <span
                className="category-swatch"
                style={{ backgroundColor: category.color }}
                aria-hidden="true"
              />
              {category.name}
            </span>
            <span className="category-actions">
              <button type="button" onClick={() => beginEdit(category)}>
                Editar
              </button>
              <button type="button" onClick={() => void handleArchive(category)}>
                Arquivar
              </button>
            </span>
          </li>
        ))}
      </ul>
      {categories.length === 0 && (
        <p className="category-empty">Nenhuma categoria ativa.</p>
      )}
    </section>
  );
}

createRoot(document.getElementById('root')!).render(<App />);
