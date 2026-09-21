import {
  useCallback,
  useEffect,
  useMemo,
  useState,
  type DragEvent,
  type FormEvent,
  type KeyboardEvent,
} from 'react';
import ReactMarkdown from 'react-markdown';
import { createRoot } from 'react-dom/client';
import brandLogo from '../../BrandKit/taskmy.png';
import brandCat from '../../BrandKit/Logo.png';
import {
  callBridge,
  connectAppearanceBridge,
  connectBackupBridge,
  connectBridge,
  connectWorkspaceBridge,
  type WorkspaceBridge,
  type RemoteMethod,
  type BridgeArgument,
  type Note,
  connectDashboardBridge,
  connectNoteBridge,
  connectGiftBridge,
  type GiftBridge,
  connectSearchBridge,
  connectTrashBridge,
  type AppearanceBridge,
  type AppearanceSettings,
  type BackupBridge,
  type Category,
  type Dashboard,
  type DashboardBridge,
  type NoteBridge,
  type SearchBridge,
  type SearchResult,
  type TaskBridge,
  type Theme,
  type TrashBridge,
  type TrashItem,
} from './bridge';
import { DashboardPage } from './dashboard';
import { elapsedSeconds, formatElapsedTime, toIsoDate } from './dates';
import { GlobalSearchPage } from './global-search';
import { NotesPage } from './notes';
import { GiftsPage } from './gifts';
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
  planningMissed: boolean;
  overdue: boolean;
  archived?: boolean;
  sortOrder?: number;
  createdAt: string | null;
  completedAt: string | null;
};

type WeekColumn = {
  label: string;
  plannedDate: string | null;
};

type NewTaskDraft = {
  title: string;
  description: string;
  priority: TaskPriority | '';
  categoryId: string;
  plannedDate: string;
  dueDate: string;
};

const emptyTaskDraft: NewTaskDraft = {
  title: '', description: '', priority: '', categoryId: '', plannedDate: '', dueDate: '',
};

const planningDayNames = [
  'Segunda',
  'Terça',
  'Quarta',
  'Quinta',
  'Sexta',
  'Sábado',
];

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
    day: 'numeric',
    month: 'long',
  }).format(value);
}

function formatWeekRange(weekStart: Date): string {
  const weekEnd = new Date(weekStart);
  weekEnd.setDate(weekEnd.getDate() + 5);
  return `${formatDate(weekStart)} a ${formatDate(weekEnd)}`;
}

function formatShortDate(value: string): string {
  const [, month, day] = value.split('-');
  return `${day}/${month}`;
}

function App() {
  const [workspace, setWorkspace] = useState<WorkspaceBridge | null>(null);
  const [requestedNote, setRequestedNote] = useState<Note | null>(null);
  const [statusFilter, setStatusFilter] = useState('');
  const [taskSort, setTaskSort] = useState('manual');
  const [info, setInfo] = useState<{version: string; welcomeDismissed: boolean} | null>(null);
  const [now, setNow] = useState(Date.now());

  useEffect(() => {
    const interval = window.setInterval(() => setNow(Date.now()), 60_000);
    return () => window.clearInterval(interval);
  }, []);
  const [taskHasUnsavedChanges, setTaskHasUnsavedChanges] = useState(false);
  const [bridge, setBridge] = useState<TaskBridge | null>(null);
  const [dashboardBridge, setDashboardBridge] =
    useState<DashboardBridge | null>(null);
  const [noteBridge, setNoteBridge] = useState<NoteBridge | null>(null);
  const [giftBridge, setGiftBridge] = useState<GiftBridge | null>(null);
  const [requestedGiftPersonId, setRequestedGiftPersonId] = useState<number | null>(null);
  const [giftHasUnsavedChanges, setGiftHasUnsavedChanges] = useState(false);
  const [searchBridge, setSearchBridge] = useState<SearchBridge | null>(null);
  const [trashBridge, setTrashBridge] = useState<TrashBridge | null>(null);
  const [backupBridge, setBackupBridge] = useState<BackupBridge | null>(null);
  const [appearanceBridge, setAppearanceBridge] =
    useState<AppearanceBridge | null>(null);
  const [theme, setTheme] = useState<Theme>('light');
  const [activeView, setActiveView] = useState<
    'dashboard' | 'week' | 'backlog' | 'archive' | 'notes' | 'gifts' | 'trash' | 'settings' | 'search'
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
  const [creatingTask, setCreatingTask] = useState(false);
  const [subtaskTitle, setSubtaskTitle] = useState('');
  const [categories, setCategories] = useState<Category[]>([]);
  const [categoryFilter, setCategoryFilter] = useState<number | null>(null);
  const [notice, setNotice] = useState('');
  const [noteHasUnsavedChanges, setNoteHasUnsavedChanges] = useState(false);
  const [bridgeError, setBridgeError] = useState('');
  const [loading, setLoading] = useState(false);
  const [weekStart, setWeekStart] = useState(getWeekStart);

  function closeSelectedTask() {
    if (taskHasUnsavedChanges && !window.confirm('Descartar as alterações não salvas desta tarefa?')) return;
    setSelectedTaskId(null);
  }

  function navigateToView(nextView: typeof activeView): boolean {
    if (nextView === activeView) return true;
    if (activeView === 'notes' && noteHasUnsavedChanges &&
        !window.confirm('Descartar as alterações não salvas desta nota?')) {
      return false;
    }
    if (activeView === 'gifts' && giftHasUnsavedChanges &&
        !window.confirm('Descartar as alterações não salvas em Presentes?')) return false;
    setActiveView(nextView);
    return true;
  }

  const columns = useMemo<WeekColumn[]>(
    () => [
      { label: 'Backlog', plannedDate: null },
      ...planningDayNames.map((label, dayOffset) => ({
        label,
        plannedDate: addDays(weekStart, dayOffset),
      })),
    ],
    [weekStart],
  );

  const selectedTask = tasks.find((task) => task.id === selectedTaskId);

  const loadTasks = useCallback(async () => {
    if (!bridge) return;

    setLoading(true);
    try {
      const response = workspace
        ? await callBridge<{ tasks: Task[] }>(workspace.list_tasks)
        : await callBridge<{ tasks: Task[] }>(bridge.list_week_tasks, toIsoDate(weekStart));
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
  }, [bridge, workspace, weekStart]);

  const loadCategories = useCallback(async () => {
    if (!bridge) return;

    try {
      const response = await callBridge<{ categories: Category[] }>(
        workspace ? workspace.list_categories : bridge.list_categories,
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
  }, [bridge, workspace]);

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
        const giftResponse = giftBridge
          ? await callBridge<{ items: TrashItem[] }>(giftBridge.list_trash) : null;
        if (giftResponse && !giftResponse.ok) {
          setNotice(giftResponse.error.message);
          return;
        }
        setTrashItems([...response.items, ...(giftResponse?.items ?? [])]
          .sort((a, b) => b.trashedAt.localeCompare(a.trashedAt)));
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
  }, [trashBridge, giftBridge]);

  useEffect(() => {
    void connectGiftBridge().then(setGiftBridge).catch(() => setGiftBridge(null));
  }, []);

  useEffect(() => {
    void connectWorkspaceBridge().then(async value => {
      setWorkspace(value);
      if (value) {
        const response = await callBridge<{info: {version: string; welcomeDismissed: boolean}}>(value.get_info);
        if (response.ok) setInfo(response.info);
      }
    }).catch(() => {});
  }, []);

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
    let active = true;

    void connectAppearanceBridge()
      .then(async (connectedBridge) => {
        if (!active) return;
        setAppearanceBridge(connectedBridge);
        const response = await callBridge<{ settings: AppearanceSettings }>(
          connectedBridge.get_settings,
        );
        if (!active) return;
        if (response.ok) {
          setTheme(response.settings.theme);
          return;
        }
        setNotice(response.error.message);
      })
      .catch((error: unknown) => {
        if (!active) return;
        setNotice(
          error instanceof Error
            ? error.message
            : 'A ponte de aparência não está disponível.',
        );
      });

    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
  }, [theme]);

  useEffect(() => {
    void loadTasks();
  }, [loadTasks]);

  useEffect(() => {
    void loadCategories();
  }, [loadCategories]);

  useEffect(() => {
    if (activeView === 'dashboard') {
      void loadDashboard();
      const interval = window.setInterval(() => void loadDashboard(), 60_000);
      return () => window.clearInterval(interval);
    }
  }, [activeView, loadDashboard]);

  useEffect(() => {
    if (activeView === 'trash') {
      void loadTrash();
    }
  }, [activeView, loadTrash]);

  async function handleThemeChange(nextTheme: Theme) {
    if (nextTheme === theme) return;
    if (!appearanceBridge) {
      setNotice('As preferências de aparência ainda não estão disponíveis.');
      return;
    }

    const previousTheme = theme;
    setTheme(nextTheme);
    try {
      const response = await callBridge<{ settings: AppearanceSettings }>(
        appearanceBridge.update_theme,
        nextTheme,
      );
      if (!response.ok) {
        setTheme(previousTheme);
        setNotice(response.error.message);
        return;
      }
      setTheme(response.settings.theme);
    } catch (error) {
      setTheme(previousTheme);
      setNotice(
        error instanceof Error
          ? error.message
          : 'Não foi possível salvar o tema escolhido.',
      );
    }
  }

  async function handleBackupRestored() {
    setSelectedTaskId(null);
    setSubtaskTitle('');
    setCreatingTask(false);
    setCategoryFilter(null);
    setSearchQuery('');
    setSubmittedSearch('');
    setSearchResults([]);
    setTasks([]);
    setCategories([]);
    setDashboard(null);
    setTrashItems([]);
    await Promise.all([loadTasks(), loadCategories(), loadDashboard(), loadTrash()]);
    if (appearanceBridge) {
      const response = await callBridge<{ settings: AppearanceSettings }>(
        appearanceBridge.get_settings,
      );
      if (response.ok) setTheme(response.settings.theme);
      else setNotice(response.error.message);
    }
  }

  function replaceTask(updatedTask: Task) {
    setTasks((current) =>
      current.map((task) =>
        task.id === updatedTask.id ? { ...task, ...updatedTask } : task,
      ),
    );
  }

  async function handleCreateTask(draft: NewTaskDraft): Promise<boolean> {
    if (!bridge || !draft.title.trim()) {
      setNotice('Informe um título para criar a tarefa.');
      return false;
    }

    const created = await callBridge<{ task: Task }>(bridge.create_task, draft.title.trim());
    if (!created.ok) {
      setNotice(created.error.message);
      return false;
    }
    let task = created.task;
    const followUps: Array<[RemoteMethod, BridgeArgument[]] | null> = [
      draft.description || draft.priority
        ? [bridge.update_task_details, [task.id, task.title, draft.description, draft.priority, '']]
        : null,
      draft.categoryId ? [bridge.assign_task_category, [task.id, draft.categoryId]] : null,
      draft.plannedDate ? [bridge.plan_task, [task.id, draft.plannedDate]] : null,
      draft.dueDate ? [bridge.set_due_date, [task.id, draft.dueDate]] : null,
    ];
    for (const step of followUps) {
      if (!step) continue;
      const response = await callBridge<{ task: Task }>(step[0], ...step[1]);
      if (response.ok) task = response.task; else setNotice(response.error.message);
    }

    setTasks((current) => [...current.filter((t) => t.id !== task.id), task]);
    setCreatingTask(false);
    setNotice(task.plannedDate ? 'Tarefa criada e planejada.' : 'Tarefa criada no backlog.');
    void loadDashboard();
    return true;
  }

  async function handleCreateCategory(
    name: string,
    color: string,
    emoji: string,
  ): Promise<boolean> {
    if (!bridge) return false;

    const response = await callBridge<{ category: Category }>(
      bridge.create_category,
      name,
      color,
      emoji,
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
    emoji: string,
  ): Promise<boolean> {
    if (!bridge) return false;

    const response = await callBridge<{ category: Category }>(
      bridge.update_category,
      categoryId,
      name,
      color,
      emoji,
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

    await loadCategories();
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
    if (item.kind === 'gift' || item.kind === 'gift_person') {
      if (!giftBridge) return;
      const response = await callBridge(giftBridge.restore_item, item.kind, item.id);
      if (!response.ok) { setNotice(response.error.message); return; }
      await loadTrash();
      setNotice(item.kind === 'gift' ? 'Presente restaurado.' : 'Lista de presentes restaurada.');
      return;
    }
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

  async function handleGlobalSearch(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const normalizedQuery = searchQuery.trim();
    if (!searchBridge || !normalizedQuery) {
      setNotice('Informe um termo para buscar tarefas e notas.');
      return;
    }

    if (!navigateToView('search')) return;
    setSearchLoading(true);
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
    if (!Number.isInteger(taskId) || taskId <= 0 || activeView === 'archive') return;
    if (workspace) await workspaceAction(workspace.move_task, taskId, plannedDate ?? '', tasks.filter(t => t.plannedDate === plannedDate && !t.archived).length);
    else await handlePlanTask(taskId, plannedDate);
  }

  const completedCount = tasks.filter(
    (task) => task.status === 'completed',
  ).length;
  const sidebarCompletedCount = dashboard?.completedTasks ?? completedCount;
  const sidebarPendingCount =
    dashboard?.pendingTasks ?? tasks.length - completedCount;
  const visibleTasks = tasks.filter(task =>
    Boolean(task.archived) === (activeView === 'archive') &&
    (categoryFilter === null || task.categoryId === categoryFilter) &&
    (!statusFilter || task.status === statusFilter)
  ).sort((a, b) => {
    if (taskSort === 'title') return a.title.localeCompare(b.title, 'pt-BR');
    if (taskSort === 'due') return (a.dueDate ?? '9999').localeCompare(b.dueDate ?? '9999');
    if (taskSort === 'priority') {
      const ranks = { high: 3, medium: 2, low: 1 };
      return (b.priority ? ranks[b.priority] : 0) - (a.priority ? ranks[a.priority] : 0);
    }
    return (a.sortOrder ?? 0) - (b.sortOrder ?? 0) || a.id - b.id;
  });
  const displayedColumns = activeView === 'backlog' ? [columns[0]]
    : activeView === 'archive' ? [{ label: 'Arquivadas', plannedDate: null }] : columns;

  async function refreshWorkspace() {
    await loadTasks(); await loadDashboard();
  }
  async function workspaceAction(method: RemoteMethod, ...args: BridgeArgument[]): Promise<boolean> {
    const response = await callBridge(method, ...args);
    if (!response.ok) { setNotice(response.error.message); return false; }
    await refreshWorkspace();
    return true;
  }
  async function openTask(taskId: number) {
    if (!workspace) { navigateToView('week'); setSelectedTaskId(taskId); return; }
    const response = await callBridge<{task: Task}>(workspace.get_task, taskId);
    if (!response.ok) { setNotice(response.error.message); return; }
    if (!navigateToView(response.task.archived ? 'archive' : 'week')) return;
    if (response.task.plannedDate) {
      const day = new Date(`${response.task.plannedDate}T12:00:00`);
      day.setDate(day.getDate() - (day.getDay() + 6) % 7); setWeekStart(day);
    }
    setTasks(current => [...current.filter(t => t.id !== taskId), response.task]);
    setSelectedTaskId(taskId);
  }
  async function openSearchResult(result: SearchResult) {
    if (result.kind === 'task') { await openTask(result.id); return; }
    if (!noteBridge) return;
    const response = await callBridge<{note: Note}>(noteBridge.get_note, result.id);
    if (!response.ok) { setNotice(response.error.message); return; }
    if (navigateToView('notes')) setRequestedNote(response.note);
  }
  function shiftWeek(amount: number) {
    setWeekStart(current => { const next = new Date(current); next.setDate(next.getDate() + amount * 7); return next; });
  }
  useEffect(() => {
    function shortcut(event: globalThis.KeyboardEvent) {
      if (!(event.ctrlKey || event.metaKey)) return;
      if (event.key.toLowerCase() === 'k') { event.preventDefault(); document.getElementById('global-search')?.focus(); }
      if (event.shiftKey && event.key.toLowerCase() === 'n') {
        event.preventDefault();
        if (navigateToView('backlog')) setCreatingTask(true);
      }
      if (event.shiftKey && event.key.toLowerCase() === 'm') { event.preventDefault(); if (navigateToView('notes')) window.setTimeout(() => document.querySelector<HTMLButtonElement>('[data-new-note]')?.click(), 0); }
      if (event.altKey && event.key === 'ArrowLeft') { event.preventDefault(); shiftWeek(-1); }
      if (event.altKey && event.key === 'ArrowRight') { event.preventDefault(); shiftWeek(1); }
      if (event.shiftKey && selectedTask && event.key === 'Enter') { event.preventDefault(); void handleToggleTask(selectedTask.id); }
    }
    window.addEventListener('keydown', shortcut);
    return () => window.removeEventListener('keydown', shortcut);
  });

  return (
    <main className="app-shell">
      <aside className="sidebar">
        {theme === 'dark' ? (
          <div className="brand-dark" role="img" aria-label="taskMy">
            <img src={brandCat} alt="" />
            <span aria-hidden="true">task<span>my</span></span>
          </div>
        ) : (
          <img className="brand-logo" src={brandLogo} alt="taskMy" />
        )}
        <p className="eyebrow">ORGANIZAÇÃO PESSOAL</p>
        <nav aria-label="Navegação principal">
          <button
            className={`nav-item ${activeView === 'dashboard' ? 'active' : ''}`}
            type="button"
            onClick={() => navigateToView('dashboard')}
          >
            <span className="ui-emoji" aria-hidden="true">🏠</span>
            Visão geral
          </button>
          <button
            className={`nav-item ${activeView === 'backlog' ? 'active' : ''}`}
            type="button"
            onClick={() => navigateToView('backlog')}
          >
            <span className="ui-emoji" aria-hidden="true">📥</span>
            Backlog
          </button>
          <button
            className={`nav-item ${activeView === 'week' ? 'active' : ''}`}
            type="button"
            onClick={() => navigateToView('week')}
          >
            <span className="ui-emoji" aria-hidden="true">🗓️</span>
            Semana
          </button>
          <button
            className={`nav-item ${activeView === 'notes' ? 'active' : ''}`}
            type="button"
            onClick={() => navigateToView('notes')}
          >
            <span className="ui-emoji" aria-hidden="true">📝</span>
            Notas
          </button>
          <button className={`nav-item ${activeView === 'gifts' ? 'active' : ''}`}
            type="button" onClick={() => navigateToView('gifts')}>
            <span className="ui-emoji" aria-hidden="true">🎁</span>
            Presentes
          </button>
          <button
            className={`nav-item ${activeView === 'archive' ? 'active' : ''}`}
            type="button"
            onClick={() => navigateToView('archive')}
          >
            <span className="ui-emoji" aria-hidden="true">🗃️</span>
            Arquivadas
          </button>
          <button
            className={`nav-item ${activeView === 'trash' ? 'active' : ''}`}
            type="button"
            onClick={() => navigateToView('trash')}
          >
            <span className="ui-emoji" aria-hidden="true">🗑️</span>
            Lixeira
          </button>
          <button
            className={`nav-item ${activeView === 'settings' ? 'active' : ''}`}
            type="button"
            onClick={() => navigateToView('settings')}
          >
            <span className="ui-emoji" aria-hidden="true">⚙️</span>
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
          onOpenWeek={() => navigateToView('week')}
          onOpenTask={id => void openTask(id)}
          onOpenGifts={id => {
            if (navigateToView('gifts')) setRequestedGiftPersonId(id ?? null);
          }}
        />
      ) : ['week', 'backlog', 'archive'].includes(activeView) ? (
      <section className="page-content" id="week">
        <header className="page-header">
          <div>
            <p className="eyebrow week-range-label">
              {activeView === 'backlog'
                ? 'TAREFAS SEM DIA DEFINIDO'
                : `SEMANA DE ${formatWeekRange(weekStart).toUpperCase()}`}
            </p>
            <h1>{activeView === 'backlog' ? 'Backlog' : activeView === 'archive' ? 'Tarefas arquivadas' : 'Minha semana'}</h1>
          </div>
          <button
            id="new-task-button"
            className="primary-button"
            type="button"
            disabled={!bridge}
            onClick={() => setCreatingTask(true)}
          >
            + Nova tarefa
          </button>
        </header>

        <div className="week-toolbar">
          {activeView === 'week' && <div className="action-row">
            <button type="button" aria-label="Semana anterior" onClick={() => shiftWeek(-1)}>← Anterior</button>
            <button type="button" onClick={() => setWeekStart(getWeekStart())}>Esta semana</button>
            <button type="button" aria-label="Próxima semana" onClick={() => shiftWeek(1)}>Próxima →</button>
          </div>}
          <label className="filter-control">Situação<select aria-label="Filtrar situação" value={statusFilter} onChange={e => setStatusFilter(e.target.value)}>
            <option value="">Todas</option><option value="not_started">Não iniciadas</option><option value="in_progress">Em andamento</option><option value="completed">Concluídas</option>
          </select></label>
          <label className="filter-control">Ordenar<select aria-label="Ordenar tarefas" value={taskSort} onChange={e => setTaskSort(e.target.value)}>
            <option value="manual">Ordem manual</option><option value="title">Título</option><option value="priority">Prioridade</option><option value="due">Prazo final</option>
          </select></label>
          <label className="filter-control" htmlFor="category-filter">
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
                  {category.emoji} {category.name}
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

        {activeView !== 'backlog' && <p className="planning-hint">
          Arraste uma tarefa entre as colunas ou selecione o dia no painel da tarefa.
        </p>}

        {activeView === 'backlog' ? (
          <BacklogList
            tasks={visibleTasks.filter((task) => task.plannedDate === null)}
            selectedTaskId={selectedTaskId}
            onSelect={setSelectedTaskId}
            onToggle={handleToggleTask}
          />
        ) : (
        <div className={`column-board ${activeView !== 'week' ? 'single-column' : ''}`}>
          {displayedColumns.map((column) => {
            const columnTasks = visibleTasks.filter(
              (task) => activeView === 'archive' || task.plannedDate === column.plannedDate,
            );
            return (
              <section
                className="day-column"
                key={column.label}
                onDragOver={(event) => event.preventDefault()}
                onDrop={(event) => void handleDrop(event, column.plannedDate)}
              >
                <div className="column-title">
                  <div className="column-day">
                    <span className="day-dot" aria-hidden="true" />
                    <div className="column-day-label">
                      <strong>{column.label}</strong>
                      {column.plannedDate && (
                        <span>{formatShortDate(column.plannedDate)}</span>
                      )}
                    </div>
                  </div>
                  <span>{columnTasks.length}</span>
                </div>
                <div className="task-stack">
                  {columnTasks.map((task, taskIndex) => (
                    <div key={task.id} onDragOver={event => event.preventDefault()} onDrop={event => {
                      if (!workspace || activeView === 'archive') return;
                      event.preventDefault(); event.stopPropagation();
                      const dragged = Number(event.dataTransfer.getData('text/taskmy-id'));
                      if (dragged > 0 && dragged !== task.id) void workspaceAction(workspace.move_task, dragged, column.plannedDate ?? '', taskIndex);
                    }}>
                    <TaskCard
                      key={task.id}
                      task={task}
                      now={now}
                      categories={categories}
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
                    {workspace && activeView !== 'archive' && taskSort === 'manual' && <div className="task-order-actions">
                      <button type="button" aria-label={`Subir tarefa ${task.title}`} disabled={taskIndex === 0} onClick={() => void workspaceAction(workspace.move_task, task.id, column.plannedDate ?? '', taskIndex - 1)}>↑</button>
                      <button type="button" aria-label={`Descer tarefa ${task.title}`} disabled={taskIndex === columnTasks.length - 1} onClick={() => void workspaceAction(workspace.move_task, task.id, column.plannedDate ?? '', taskIndex + 1)}>↓</button>
                    </div>}
                    </div>
                  ))}
                  {columnTasks.length === 0 && (
                    <p className="empty-state">Nenhuma tarefa aqui ainda.</p>
                  )}
                </div>
              </section>
            );
          })}
        </div>
        )}

      </section>
      ) : activeView === 'notes' ? (
        <section className="page-content">
          <NotesPage
            bridge={noteBridge}
            requestedNote={requestedNote}
            trashBridge={trashBridge}
            categories={categories}
            tasks={tasks.map((task) => ({ id: task.id, title: task.title }))}
            onNotice={setNotice}
            onError={setBridgeError}
            onDirtyChange={setNoteHasUnsavedChanges}
          />
          {bridgeError && (
            <div className="bridge-error notes-bridge-error" role="alert">
              <strong>Não foi possível acessar as notas.</strong>
              <span>{bridgeError}</span>
            </div>
          )}
        </section>
      ) : activeView === 'gifts' ? (
        <GiftsPage bridge={giftBridge} onDirtyChange={setGiftHasUnsavedChanges} initialPersonId={requestedGiftPersonId} />
      ) : activeView === 'trash' ? (
        <TrashPage
          items={trashItems}
          loading={trashLoading}
          onRestore={(item) => void handleRestoreTrashItem(item)}
          onDelete={async item => {
            if (item.kind === 'gift' || item.kind === 'gift_person') {
              if (!giftBridge) return false;
              const response = await callBridge(giftBridge.delete_item, item.kind, item.id, true);
              if (!response.ok) { setNotice(response.error.message); return false; }
              await loadTrash();
              setNotice('Item excluído permanentemente.');
              return true;
            }
            if (!workspace) return false;
            if (!await workspaceAction(workspace.delete_item, item.kind, item.id, true)) return false;
            await loadTrash();
            setNotice('Item excluído permanentemente.');
            return true;
          }}
        />
      ) : activeView === 'settings' ? (
        <SettingsPage
          bridge={backupBridge}
          workspace={workspace}
          applicationVersion={info?.version ?? ''}
          onDataChanged={refreshWorkspace}
          onRestoreCategory={async id => {
            if (workspace && await workspaceAction(workspace.restore_category, id)) { await loadCategories(); return true; }
            return false;
          }}
          theme={theme}
          appearanceAvailable={appearanceBridge !== null}
          onThemeChange={handleThemeChange}
          categories={categories}
          onCreateCategory={handleCreateCategory}
          onUpdateCategory={handleUpdateCategory}
          onArchiveCategory={handleArchiveCategory}
          onRestored={handleBackupRestored}
        />
      ) : (
        <section className="page-content">
          <GlobalSearchPage
            query={submittedSearch || searchQuery.trim()}
            results={searchResults}
            loading={searchLoading}
            onOpen={result => void openSearchResult(result)}
          />
          {bridgeError && (
            <div className="bridge-error search-bridge-error" role="alert">
              <strong>Não foi possível realizar a busca.</strong>
              <span>{bridgeError}</span>
            </div>
          )}
        </section>
      )}

        {selectedTask && (
          <div
            className="task-detail-backdrop"
            onMouseDown={(event) => {
              if (event.target === event.currentTarget) {
                closeSelectedTask();
              }
            }}
          >
            <TaskDetails
              workspace={workspace}
              workspaceAction={workspaceAction}
              onToggleTask={handleToggleTask}
              onDirtyChange={setTaskHasUnsavedChanges}
              task={selectedTask}
              now={now}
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
              onMoveToTrash={handleMoveTaskToTrash}
              onClose={closeSelectedTask}
            />
          </div>
        )}

        {creatingTask && (
          <NewTaskDialog
            categories={categories}
            columns={columns}
            onSubmit={handleCreateTask}
            onClose={() => setCreatingTask(false)}
          />
        )}

      {info && !info.welcomeDismissed && workspace && <div className="welcome-banner" role="status">
        <strong>Bem-vinda ao taskMy</strong><p>Suas tarefas e notas ficam neste computador e funcionam sem internet. Use os backups para proteger e transferir seus dados.</p>
        <button type="button" onClick={async () => {
          const response = await callBridge(workspace.dismiss_welcome);
          if (response.ok) setInfo({ ...info, welcomeDismissed: true }); else setNotice(response.error.message);
        }}>Começar</button>
      </div>}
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
  now,
  categories,
  selected,
  onSelect,
  onToggle,
  onDragStart,
}: {
  task: Task;
  now: number;
  categories: Category[];
  selected: boolean;
  onSelect: (id: number) => void;
  onToggle: (id: number) => void;
  onDragStart: (event: DragEvent<HTMLElement>, taskId: number) => void;
}) {
  const categoryEmoji = categories.find(
    (category) => category.id === task.categoryId,
  )?.emoji;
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
    if (event.target === event.currentTarget && (event.key === 'Enter' || event.key === ' ')) {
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
        {task.status !== 'not_started' && (
          <span
            className="status-label"
            data-status={task.status}
            title={statusLabel}
          >
            {task.status === 'completed' ? '✓' : '▶'}{' '}
            {statusLabel}
          </span>
        )}
      </div>
      <h2>{task.title}</h2>
      {task.category && (
        <span className="category-label">
          <span
            className="category-swatch"
            style={{ backgroundColor: task.categoryColor ?? '#7A8B99' }}
            aria-hidden="true"
          />
          <span aria-hidden="true">{categoryEmoji ?? '📁'}</span>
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
        <span>Tempo decorrido: {formatElapsedTime(elapsedSeconds(task.createdAt, task.completedAt, task.status === 'completed', now))}</span>
      </div>
      {(task.planningMissed || task.overdue) && (
        <div className="task-alerts" aria-label="Alertas da tarefa">
          {task.planningMissed && (
            <span className="planning-missed-label">
              <span className="ui-emoji" aria-hidden="true">⚠️</span> Planejamento perdido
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

function BacklogList({
  tasks,
  selectedTaskId,
  onSelect,
  onToggle,
}: {
  tasks: Task[];
  selectedTaskId: number | null;
  onSelect: (taskId: number) => void;
  onToggle: (taskId: number) => void;
}) {
  if (tasks.length === 0) {
    return <p className="empty-state">Nenhuma tarefa no backlog. Crie uma com "Nova tarefa".</p>;
  }
  return (
    <ul className="backlog-list">
      {tasks.map((task) => (
        <li
          key={task.id}
          className={`backlog-item ${task.status === 'completed' ? 'is-done' : ''} ${selectedTaskId === task.id ? 'is-selected' : ''}`}
        >
          <button
            className={`completion-button ${task.status === 'completed' ? 'checked' : ''}`}
            type="button"
            aria-label={task.status === 'completed' ? `Reabrir ${task.title}` : `Concluir ${task.title}`}
            onClick={() => onToggle(task.id)}
          >
            {task.status === 'completed' ? '✓' : ''}
          </button>
          <button className="backlog-item-title" type="button" onClick={() => onSelect(task.id)}>
            <span>{task.title}</span>
            {task.category && <small>{task.category}</small>}
          </button>
          {task.dueDate && <span className="backlog-item-due">até {formatShortDate(task.dueDate)}</span>}
        </li>
      ))}
    </ul>
  );
}

function NewTaskDialog({
  categories,
  columns,
  onSubmit,
  onClose,
}: {
  categories: Category[];
  columns: WeekColumn[];
  onSubmit: (draft: NewTaskDraft) => Promise<boolean>;
  onClose: () => void;
}) {
  const [draft, setDraft] = useState<NewTaskDraft>(emptyTaskDraft);
  const [busy, setBusy] = useState(false);
  const update = (patch: Partial<NewTaskDraft>) => setDraft((current) => ({ ...current, ...patch }));

  useEffect(() => {
    document.getElementById('new-task-title')?.focus();
    function onKeyDown(event: globalThis.KeyboardEvent) {
      if (event.key === 'Escape') onClose();
    }
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [onClose]);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    const ok = await onSubmit(draft);
    setBusy(false);
    if (ok) setDraft(emptyTaskDraft);
  }

  return (
    <div
      className="task-detail-backdrop is-centered"
      onMouseDown={(event) => { if (event.target === event.currentTarget) onClose(); }}
    >
      <form className="new-task-dialog" role="dialog" aria-labelledby="new-task-heading" onSubmit={submit}>
        <div className="detail-title-row">
          <h2 id="new-task-heading">Nova tarefa</h2>
          <button className="text-button" type="button" aria-label="Fechar" onClick={onClose}>×</button>
        </div>
        <label className="detail-field" htmlFor="new-task-title">
          <span>Título</span>
          <input id="new-task-title" value={draft.title} required placeholder="O que precisa ser feito?"
            onChange={(event) => update({ title: event.target.value })} />
        </label>
        <label className="detail-field" htmlFor="new-task-description">
          <span>Descrição</span>
          <textarea id="new-task-description" rows={4} value={draft.description}
            onChange={(event) => update({ description: event.target.value })} />
        </label>
        <div className="detail-field-row new-task-grid">
          <label className="detail-field" htmlFor="new-task-priority">
            <span>Prioridade</span>
            <select id="new-task-priority" value={draft.priority}
              onChange={(event) => update({ priority: event.target.value as TaskPriority | '' })}>
              <option value="">Sem prioridade</option>
              <option value="low">Baixa</option>
              <option value="medium">Média</option>
              <option value="high">Alta</option>
            </select>
          </label>
          <label className="detail-field" htmlFor="new-task-category">
            <span>Categoria</span>
            <select id="new-task-category" value={draft.categoryId}
              onChange={(event) => update({ categoryId: event.target.value })}>
              <option value="">Sem categoria</option>
              {categories.map((category) => (
                <option key={category.id} value={category.id}>{category.emoji} {category.name}</option>
              ))}
            </select>
          </label>
          <label className="detail-field" htmlFor="new-task-planned">
            <span>Planejar em</span>
            <select id="new-task-planned" value={draft.plannedDate}
              onChange={(event) => update({ plannedDate: event.target.value })}>
              {columns.map((column) => (
                <option key={column.label} value={column.plannedDate ?? ''}>{column.label}</option>
              ))}
            </select>
          </label>
          <label className="detail-field" htmlFor="new-task-due">
            <span>Prazo final</span>
            <input id="new-task-due" type="date" value={draft.dueDate}
              onChange={(event) => update({ dueDate: event.target.value })} />
          </label>
        </div>
        <div className="new-task-actions">
          <button className="secondary-button" type="button" onClick={onClose}>Cancelar</button>
          <button className="primary-button" type="submit" disabled={busy || !draft.title.trim()}>
            {busy ? 'Criando...' : 'Criar tarefa'}
          </button>
        </div>
      </form>
    </div>
  );
}

function TaskDetails({
  workspace, workspaceAction, onToggleTask, onDirtyChange,
  task,
  now,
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
  onMoveToTrash,
  onClose,
}: {
  workspace: WorkspaceBridge | null;
  workspaceAction: (method: RemoteMethod, ...args: BridgeArgument[]) => Promise<boolean>;
  onToggleTask: (taskId: number) => void;
  onDirtyChange: (dirty: boolean) => void;
  task: Task;
  now: number;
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
  onMoveToTrash: (taskId: number) => void;
  onClose: () => void;
}) {
  const [editingSubtask, setEditingSubtask] = useState<number | null>(null);
  const [editedSubtaskTitle, setEditedSubtaskTitle] = useState('');
  const [previewDescription, setPreviewDescription] = useState(false);
  const [detailTitle, setDetailTitle] = useState(task.title);
  const [description, setDescription] = useState(task.description ?? '');
  const [priority, setPriority] = useState<TaskPriority | ''>(
    task.priority ?? '',
  );

  useEffect(() => {
    setDetailTitle(task.title);
    setDescription(task.description ?? '');
    setPriority(task.priority ?? '');
  }, [
    task.id,
    task.title,
    task.description,
    task.priority,
  ]);

  useEffect(() => {
    onDirtyChange(detailTitle !== task.title || description !== (task.description ?? '') ||
      priority !== (task.priority ?? ''));
    return () => onDirtyChange(false);
  }, [detailTitle, description, priority, task, onDirtyChange]);

  useEffect(() => {
    function closeOnEscape(event: globalThis.KeyboardEvent) {
      if (event.key === 'Escape') { event.preventDefault(); onClose(); }
      if (event.key === 'Tab') {
        const controls = Array.from(document.querySelectorAll<HTMLElement>('.task-details button:not(:disabled), .task-details input:not(:disabled), .task-details select:not(:disabled), .task-details textarea:not(:disabled), .task-details a[href]'));
        const first = controls[0]; const last = controls[controls.length - 1];
        if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last?.focus(); }
        else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first?.focus(); }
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
      task.plannedTimeMinutes,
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
        {task.createdAt && <small>Criada em {new Date(task.createdAt).toLocaleDateString('pt-BR')}{task.completedAt ? ` · Concluída em ${new Date(task.completedAt).toLocaleDateString('pt-BR')}` : ''}</small>}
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
            <button type="button" onClick={() => setPreviewDescription(value => !value)}>{previewDescription ? 'Fechar visualização' : 'Visualizar descrição'}</button>
            {previewDescription && <div className="markdown-preview"><ReactMarkdown>{description}</ReactMarkdown></div>}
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
            {task.plannedDate && !columns.some(c => c.plannedDate === task.plannedDate) && <option value={task.plannedDate}>{formatShortDate(task.plannedDate)}</option>}
            {columns.map((column) => (
              <option key={column.label} value={column.plannedDate ?? ''}>
                {column.label}
              </option>
            ))}
          </select>
        </label>
        <label className="planning-control">Outra data planejada<input type="date" aria-label="Data planejada" value={task.plannedDate ?? ''} onChange={event => onPlan(task.id, event.target.value || null)} /></label>
        {task.plannedDate && task.dueDate && task.plannedDate > task.dueDate && <p role="status">⚠ A data planejada é posterior ao prazo final.</p>}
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
            {categories.filter(category => !category.archived || category.id === task.categoryId).map((category) => (
              <option key={category.id} value={category.id} disabled={category.archived}>
                {category.emoji} {category.name}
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
        <div className="time-tracking-panel" aria-label="Tempo decorrido" aria-live="polite">
          <div className="time-summary">
            <span>Tempo decorrido</span>
            <strong>{formatElapsedTime(elapsedSeconds(task.createdAt, task.completedAt, task.status === 'completed', now))}</strong>
          </div>
          <small>{task.status === 'completed' ? 'Da criação até a conclusão.' : 'Desde a criação. A contagem termina ao concluir.'}</small>
        </div>
        <button
          className="danger-button"
          type="button"
          onClick={() => onMoveToTrash(task.id)}
        >
          Mover para a lixeira
        </button>
      </div>

      {(task.planningMissed || task.overdue) && (
        <div className="detail-alerts" role="status">
          {task.planningMissed && (
            <span>
              <span className="ui-emoji" aria-hidden="true">⚠️</span> Planejamento perdido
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
            {task.subtasks.map((subtask, index) => (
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
                {workspace && <div className="action-row">
                  <button type="button" aria-label={`Editar subtarefa ${subtask.title}`} onClick={() => { setEditingSubtask(subtask.id); setEditedSubtaskTitle(subtask.title); }}>Editar</button>
                  <button type="button" aria-label={`Remover subtarefa ${subtask.title}`} onClick={() => void workspaceAction(workspace.remove_subtask, task.id, subtask.id)}>Remover</button>
                  <button type="button" aria-label={`Subir subtarefa ${subtask.title}`} disabled={index === 0} onClick={() => void workspaceAction(workspace.move_subtask, task.id, subtask.id, -1)}>↑</button>
                  <button type="button" aria-label={`Descer subtarefa ${subtask.title}`} disabled={index === task.subtasks.length - 1} onClick={() => void workspaceAction(workspace.move_subtask, task.id, subtask.id, 1)}>↓</button>
                </div>}
                {workspace && editingSubtask === subtask.id && <form onSubmit={async event => {
                  event.preventDefault();
                  if (await workspaceAction(workspace.edit_subtask, task.id, subtask.id, editedSubtaskTitle)) setEditingSubtask(null);
                }}><input aria-label="Editar título da subtarefa" required value={editedSubtaskTitle} onChange={e => setEditedSubtaskTitle(e.target.value)} /><button type="submit">Salvar subtarefa</button><button type="button" onClick={() => setEditingSubtask(null)}>Cancelar</button></form>}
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

      <div className="detail-footer action-row">
        <button className="primary-button" type="button" onClick={() => onToggleTask(task.id)}>{task.status === 'completed' ? 'Reabrir tarefa' : 'Concluir tarefa'}</button>
        {workspace && task.status === 'not_started' && <button type="button" onClick={() => void workspaceAction(workspace.mark_in_progress, task.id)}>Marcar em andamento</button>}
        {workspace && <button type="button" onClick={async () => {
          if (await workspaceAction(workspace.archive_task, task.id, !task.archived)) onClose();
        }}>{task.archived ? 'Restaurar do arquivo' : 'Arquivar tarefa'}</button>}
      </div>
    </section>
  );
}

createRoot(document.getElementById('root')!).render(<App />);
