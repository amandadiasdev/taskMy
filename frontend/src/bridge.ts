export type BridgeSuccess<T> = { ok: true } & T;

export type BridgeFailure = {
  ok: false;
  error: {
    code: string;
    message: string;
  };
};

export type BridgeResponse<T> = BridgeSuccess<T> | BridgeFailure;

export type Category = {
  id: number;
  name: string;
  color: string;
  emoji: string;
  archived: boolean;
};

export type Note = {
  id: number;
  title: string;
  contentMarkdown: string;
  categoryId: number | null;
  taskId: number | null;
  pinned: boolean;
  archived: boolean;
  createdAt: string;
  updatedAt: string;
};

export type SearchResult = {
  kind: 'task' | 'note';
  id: number;
  title: string;
};

export type DashboardTask = {
  id: number;
  title: string;
};

export type Dashboard = {
  pendingTasks: number;
  completedTasks: number;
  planningMissedTasks: DashboardTask[];
  overdueTasks: DashboardTask[];
  totalActualTimeSeconds: number;
  activeTask: DashboardTask | null;
};

export type TrashItem = {
  kind: 'task' | 'note';
  id: number;
  title: string;
  trashedAt: string;
};

export type BackupSettings = {
  automaticEnabled: boolean;
  directory: string;
  lastAutomaticBackupAt: string | null;
  intervalDays: number;
  retentionCount: number;
};

export type Theme = 'light' | 'dark';

export type AppearanceSettings = {
  theme: Theme;
};

export type BackupFile = {
  path: string;
  createdAt: string;
  kind: 'automatic' | 'manual' | 'recovery';
};

export type BackupManifest = {
  formatVersion: number;
  applicationVersion: string;
  schemaVersion: number;
  createdAt: string;
  kind: 'automatic' | 'manual' | 'recovery';
};

export type BackupRestoration = {
  manifest: BackupManifest;
  recoveryBackup: BackupFile;
};

type BridgeArgument = string | number | boolean;
type RemoteMethod = (
  ...argumentsWithCallback: [...BridgeArgument[], callback: (payload: string) => void]
) => void;

export type TaskBridge = {
  list_week_tasks: RemoteMethod;
  list_categories: RemoteMethod;
  create_task: RemoteMethod;
  update_task_details: RemoteMethod;
  create_category: RemoteMethod;
  update_category: RemoteMethod;
  archive_category: RemoteMethod;
  assign_task_category: RemoteMethod;
  plan_task: RemoteMethod;
  set_due_date: RemoteMethod;
  start_work_session: RemoteMethod;
  stop_work_session: RemoteMethod;
  add_subtask: RemoteMethod;
  toggle_subtask: RemoteMethod;
  toggle_task_completion: RemoteMethod;
};

export type NoteBridge = {
  list_notes: RemoteMethod;
  list_archived_notes: RemoteMethod;
  search_notes: RemoteMethod;
  import_markdown_note: RemoteMethod;
  export_markdown_note: RemoteMethod;
  create_note: RemoteMethod;
  update_note: RemoteMethod;
  toggle_note_pinned: RemoteMethod;
  archive_note: RemoteMethod;
  restore_note: RemoteMethod;
};

export type SearchBridge = {
  search: RemoteMethod;
};

export type DashboardBridge = {
  get_dashboard: RemoteMethod;
};

export type TrashBridge = {
  list_trash: RemoteMethod;
  move_task_to_trash: RemoteMethod;
  move_note_to_trash: RemoteMethod;
  restore_task_from_trash: RemoteMethod;
  restore_note_from_trash: RemoteMethod;
};

export type BackupBridge = {
  get_settings: RemoteMethod;
  update_settings: RemoteMethod;
  create_backup_now: RemoteMethod;
  validate_backup: RemoteMethod;
  restore_backup: RemoteMethod;
};

export type AppearanceBridge = {
  get_settings: RemoteMethod;
  update_theme: RemoteMethod;
};

type WebChannel = {
  objects: Record<string, unknown>;
};

type WebChannelConstructor = new (
  transport: unknown,
  callback: (channel: WebChannel) => void,
) => void;

declare global {
  interface Window {
    qt?: {
      webChannelTransport: unknown;
    };
    QWebChannel?: WebChannelConstructor;
  }
}

let channelPromise: Promise<WebChannel> | null = null;

function connectChannel(): Promise<WebChannel> {
  if (channelPromise) return channelPromise;

  const transport = window.qt?.webChannelTransport;
  const WebChannel = window.QWebChannel;
  if (!transport || !WebChannel) {
    return Promise.reject(
      new Error('A ponte desktop só está disponível no aplicativo taskMy.'),
    );
  }

  channelPromise = new Promise((resolve, reject) => {
    try {
      new WebChannel(
        transport,
        (channel: WebChannel) => resolve(channel),
      );
    } catch (error) {
      reject(error instanceof Error ? error : new Error(String(error)));
    }
  });
  return channelPromise;
}

export async function connectBridge(): Promise<TaskBridge> {
  const channel = await connectChannel();
  const bridge = channel.objects.taskMyBridge as TaskBridge | undefined;
  if (!bridge) {
    throw new Error('A ponte do taskMy não foi registrada.');
  }
  return bridge;
}

export async function connectNoteBridge(): Promise<NoteBridge> {
  const channel = await connectChannel();
  const bridge = channel.objects.taskMyNoteBridge as NoteBridge | undefined;
  if (!bridge) {
    throw new Error('A ponte de notas do taskMy não foi registrada.');
  }
  return bridge;
}

export async function connectSearchBridge(): Promise<SearchBridge> {
  const channel = await connectChannel();
  const bridge = channel.objects.taskMySearchBridge as SearchBridge | undefined;
  if (!bridge) {
    throw new Error('A ponte de busca do taskMy não foi registrada.');
  }
  return bridge;
}

export async function connectDashboardBridge(): Promise<DashboardBridge> {
  const channel = await connectChannel();
  const bridge = channel.objects.taskMyDashboardBridge as
    | DashboardBridge
    | undefined;
  if (!bridge) {
    throw new Error('A ponte da dashboard do taskMy não foi registrada.');
  }
  return bridge;
}

export async function connectTrashBridge(): Promise<TrashBridge> {
  const channel = await connectChannel();
  const bridge = channel.objects.taskMyTrashBridge as TrashBridge | undefined;
  if (!bridge) {
    throw new Error('A ponte da lixeira do taskMy não foi registrada.');
  }
  return bridge;
}

export async function connectBackupBridge(): Promise<BackupBridge> {
  const channel = await connectChannel();
  const bridge = channel.objects.taskMyBackupBridge as BackupBridge | undefined;
  if (!bridge) {
    throw new Error('A ponte de backups do taskMy não foi registrada.');
  }
  return bridge;
}

export async function connectAppearanceBridge(): Promise<AppearanceBridge> {
  const channel = await connectChannel();
  const bridge = channel.objects.taskMyAppearanceBridge as
    | AppearanceBridge
    | undefined;
  if (!bridge) {
    throw new Error('A ponte de aparência do taskMy não foi registrada.');
  }
  return bridge;
}

export function callBridge<T>(
  method: RemoteMethod,
  ...argumentsToSend: BridgeArgument[]
): Promise<BridgeResponse<T>> {
  return new Promise((resolve, reject) => {
    try {
      method(...argumentsToSend, (payload: string) => {
        try {
          resolve(JSON.parse(payload) as BridgeResponse<T>);
        } catch (error) {
          reject(
            error instanceof Error
              ? error
              : new Error('A ponte desktop retornou dados inválidos.'),
          );
        }
      });
    } catch (error) {
      reject(error instanceof Error ? error : new Error(String(error)));
    }
  });
}
