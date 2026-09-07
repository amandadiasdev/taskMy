import { useCallback, useEffect, useState, type FormEvent } from 'react';
import { callBridge, type WorkspaceBridge, type WorkInterval } from './bridge';

function localDateTime(value: string): string {
  const date = new Date(value);
  const pad = (n: number) => String(n).padStart(2, '0');
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T${pad(date.getHours())}:${pad(date.getMinutes())}:${pad(date.getSeconds())}`;
}

export function WorkSessions({ bridge, taskId, active, revision, onChanged, onNotice }: {
  bridge: WorkspaceBridge; taskId: number; active: boolean; revision: number;
  onChanged: () => Promise<void>; onNotice: (message: string) => void;
}) {
  const [sessions, setSessions] = useState<WorkInterval[]>([]);
  const [editing, setEditing] = useState(0);
  const [start, setStart] = useState('');
  const [end, setEnd] = useState('');
  const [busy, setBusy] = useState(false);
  const [now, setNow] = useState(Date.now());
  const load = useCallback(async () => {
    const response = await callBridge<{ sessions: WorkInterval[] }>(bridge.list_sessions, taskId);
    if (response.ok) setSessions(response.sessions);
    else onNotice(response.error.message);
  }, [bridge, taskId, onNotice]);
  useEffect(() => { void load(); }, [load, active, revision]);
  useEffect(() => {
    const timer = window.setInterval(() => setNow(Date.now()), 1000);
    return () => window.clearInterval(timer);
  }, []);
  async function change(method: 'pause_session' | 'resume_session' | 'finish_paused_session') {
    setBusy(true);
    const response = await callBridge(bridge[method], taskId);
    if (response.ok) { await load(); await onChanged(); }
    else onNotice(response.error.message);
    setBusy(false);
  }
  async function save(event: FormEvent) {
    event.preventDefault();
    if (!start || !end) return;
    setBusy(true);
    const response = await callBridge(bridge.save_interval, taskId, editing, new Date(start).toISOString(), new Date(end).toISOString());
    if (response.ok) {
      setEditing(0); setStart(''); setEnd(''); await load(); await onChanged();
      onNotice('Intervalo de trabalho salvo.');
    } else onNotice(response.error.message);
    setBusy(false);
  }
  const total = sessions.reduce((seconds, session) => seconds + Math.max(0,
    Math.floor(((session.endedAt ? new Date(session.endedAt).getTime() : now) - new Date(session.startedAt).getTime()) / 1000)), 0);
  return <section className="session-history" aria-label="Histórico de sessões">
    <h3>Registros de tempo</h3>
    <p>Tempo realizado: {Math.floor(total / 3600)}h {Math.floor(total % 3600 / 60)}min {total % 60}s</p>
    <div className="action-row">
      {active && <button type="button" disabled={busy} onClick={() => void change('pause_session')}>Pausar sessão</button>}
      {sessions.some(s => s.paused) && <>
        <button type="button" disabled={busy || active} onClick={() => void change('resume_session')}>Retomar sessão</button>
        <button type="button" disabled={busy} onClick={() => void change('finish_paused_session')}>Encerrar sessão pausada</button>
      </>}
    </div>
    {sessions.length === 0 && <p>Nenhum intervalo registrado.</p>}
    <ul className="interval-list">{sessions.map(session => <li key={session.id}>
      <span>Sessão {session.groupId}: {new Date(session.startedAt).toLocaleString('pt-BR')} até {session.endedAt ? new Date(session.endedAt).toLocaleString('pt-BR') : 'agora'}{session.paused ? ' (pausada)' : ''}<small>Categoria histórica: {session.historicalCategory ?? 'Sem categoria'}</small></span>
      {session.endedAt && <button type="button" disabled={busy} onClick={() => {
        setEditing(session.id); setStart(localDateTime(session.startedAt)); setEnd(localDateTime(session.endedAt!));
      }}>Corrigir intervalo</button>}
    </li>)}</ul>
    <form onSubmit={save} className="interval-form">
      <strong>{editing ? 'Corrigir intervalo' : 'Adicionar tempo manualmente'}</strong>
      <label>Início<input aria-label="Início do intervalo" type="datetime-local" step="1" required value={start} onChange={e => setStart(e.target.value)} /></label>
      <label>Fim<input aria-label="Fim do intervalo" type="datetime-local" step="1" required value={end} onChange={e => setEnd(e.target.value)} /></label>
      <button type="submit" disabled={busy}>Salvar intervalo</button>
      {editing !== 0 && <button type="button" onClick={() => { setEditing(0); setStart(''); setEnd(''); }}>Cancelar correção</button>}
    </form>
  </section>;
}
