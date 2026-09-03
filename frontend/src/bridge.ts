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
  archived: boolean;
};

type BridgeArgument = string | number;
type RemoteMethod = (
  ...argumentsWithCallback: [...BridgeArgument[], callback: (payload: string) => void]
) => void;

export type TaskBridge = {
  list_week_tasks: RemoteMethod;
  list_categories: RemoteMethod;
  create_task: RemoteMethod;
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

export function connectBridge(): Promise<TaskBridge> {
  const transport = window.qt?.webChannelTransport;
  const WebChannel = window.QWebChannel;
  if (!transport || !WebChannel) {
    return Promise.reject(
      new Error('A ponte desktop só está disponível no aplicativo taskMy.'),
    );
  }

  return new Promise((resolve, reject) => {
    try {
      new WebChannel(
        transport,
        (channel: WebChannel) => {
          const bridge = channel.objects.taskMyBridge as TaskBridge | undefined;
          if (!bridge) {
            reject(new Error('A ponte do taskMy não foi registrada.'));
            return;
          }
          resolve(bridge);
        },
      );
    } catch (error) {
      reject(error instanceof Error ? error : new Error(String(error)));
    }
  });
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
