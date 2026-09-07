import { useState } from 'react';
import { callBridge, type WorkspaceBridge } from './bridge';

type ImportTask = { title: string; completed: boolean; plannedDate: string | null; subtasks: {title: string; completed: boolean}[] };

export function DataTransfer({ bridge, onChanged }: { bridge: WorkspaceBridge; onChanged: () => Promise<void> }) {
  const [message, setMessage] = useState('');
  const [preview, setPreview] = useState<ImportTask[] | null>(null);
  const [busy, setBusy] = useState(false);
  async function exportData(format: string) {
    setBusy(true);
    const response = await callBridge<{path?: string; cancelled?: boolean}>(bridge.export_data, format);
    setMessage(!response.ok ? response.error.message : response.cancelled ? 'Exportação cancelada.' : `Dados exportados para ${response.path}`);
    setBusy(false);
  }
  async function previewImport() {
    setBusy(true); setPreview(null);
    const response = await callBridge<{tasks?: ImportTask[]; cancelled?: boolean}>(bridge.preview_task_import);
    if (!response.ok) setMessage(response.error.message);
    else if (response.tasks) { setPreview(response.tasks); setMessage('Confira as tarefas antes de importar.'); }
    setBusy(false);
  }
  async function importTasks() {
    setBusy(true);
    const response = await callBridge<{count: number}>(bridge.import_tasks, true);
    if (!response.ok) setMessage(response.error.message);
    else { setMessage(`${response.count} tarefa(s) importada(s).`); setPreview(null); await onChanged(); }
    setBusy(false);
  }
  return <section className="settings-card data-transfer"><h2>Importação e exportação</h2>
    <p>Exporte todos os dados em JSON ou consulte tarefas e notas em Markdown. Para restaurar a base, use um backup.</p>
    <div className="action-row"><button disabled={busy} type="button" onClick={() => void exportData('json')}>Exportar todos os dados em JSON</button><button disabled={busy} type="button" onClick={() => void exportData('markdown')}>Exportar tarefas e notas em Markdown</button></div>
    <p>Importe checklists com <code>- [ ] Tarefa</code> e <code>- [x] Concluída</code>. Use dois espaços antes das subtarefas. Um título como <code>## 2026-09-08</code> define a data planejada.</p>
    <button disabled={busy} type="button" onClick={() => void previewImport()}>Selecionar Markdown de tarefas</button>
    {preview && <div className="import-preview"><h3>Prévia: {preview.length} tarefa(s)</h3><ul>{preview.map((task, index) => <li key={index}>{task.completed ? '✓' : '○'} {task.title} · {task.plannedDate ?? 'Backlog'} · {task.subtasks.length} subtarefa(s)</li>)}</ul><p>Serão criadas novas tarefas. Os dados existentes serão preservados.</p><button disabled={busy} type="button" onClick={() => void importTasks()}>Confirmar importação</button><button disabled={busy} type="button" onClick={() => setPreview(null)}>Cancelar</button></div>}
    {message && <p role="status">{message}</p>}
  </section>;
}
