import { useEffect, useMemo, useState } from 'react';
import { createRoot } from 'react-dom/client';
import brandLogo from '../../../BrandKit/taskmy.png';
import './styles.css';

type VariantKey = 'A' | 'B' | 'C';
type TaskStatus = 'pending' | 'in-progress' | 'done';

type Task = {
  id: number;
  title: string;
  category: string;
  categoryColor: string;
  day: string;
  status: TaskStatus;
  priority: 'high' | 'medium' | 'low';
  estimate: number;
  spent: number;
  subtasks: { title: string; done: boolean }[];
};

const initialTasks: Task[] = [
  {
    id: 1,
    title: 'Revisar material de Segurança',
    category: 'Universidade',
    categoryColor: '#aed9e0',
    day: 'Terça',
    status: 'in-progress',
    priority: 'high',
    estimate: 90,
    spent: 35,
    subtasks: [],
  },
  {
    id: 2,
    title: 'Escrever sobre o SmartCEO',
    category: 'Pesquisa',
    categoryColor: '#b8f2e6',
    day: 'Terça',
    status: 'pending',
    priority: 'medium',
    estimate: 60,
    spent: 0,
    subtasks: [
      { title: 'Separar referências', done: true },
      { title: 'Escrever primeiro rascunho', done: false },
    ],
  },
  {
    id: 3,
    title: 'Criar página do professor',
    category: 'Universidade',
    categoryColor: '#aed9e0',
    day: 'Quarta',
    status: 'pending',
    priority: 'low',
    estimate: 45,
    spent: 0,
    subtasks: [],
  },
  {
    id: 4,
    title: 'Exercícios de Probabilidade',
    category: 'Estudo',
    categoryColor: '#ffa69e',
    day: 'Quarta',
    status: 'done',
    priority: 'high',
    estimate: 120,
    spent: 105,
    subtasks: [],
  },
  {
    id: 5,
    title: 'Organizar referências do artigo',
    category: 'Pesquisa',
    categoryColor: '#b8f2e6',
    day: 'Backlog',
    status: 'pending',
    priority: 'medium',
    estimate: 30,
    spent: 0,
    subtasks: [],
  },
];

const variantNames: Record<VariantKey, string> = {
  A: 'Semana em colunas',
  B: 'Foco do dia',
  C: 'Lista com detalhes',
};

function getInitialVariant(): VariantKey {
  const value = new URLSearchParams(window.location.search).get('variant');
  return value === 'B' || value === 'C' ? value : 'A';
}

function App() {
  const [variant, setVariant] = useState<VariantKey>(getInitialVariant);
  const [tasks, setTasks] = useState(initialTasks);
  const [notice, setNotice] = useState('');
  const [selectedTaskId, setSelectedTaskId] = useState(1);

  const completed = tasks.filter((task) => task.status === 'done').length;
  const selectedTask = tasks.find((task) => task.id === selectedTaskId) ?? tasks[0];

  function changeVariant(nextVariant: VariantKey) {
    setVariant(nextVariant);
    window.history.replaceState({}, '', `?variant=${nextVariant}`);
  }

  function toggleTask(taskId: number) {
    const task = tasks.find((item) => item.id === taskId);
    if (!task) return;

    const hasOpenSubtask = task.subtasks.some((subtask) => !subtask.done);
    if (task.status !== 'done' && hasOpenSubtask) {
      setNotice(`"${task.title}" ainda possui subtarefas abertas.`);
      return;
    }

    const nextStatus: TaskStatus = task.status === 'done' ? 'pending' : 'done';
    setTasks((current) =>
      current.map((item) => (item.id === taskId ? { ...item, status: nextStatus } : item)),
    );
    setNotice(nextStatus === 'done' ? 'Tarefa concluída.' : 'Tarefa reaberta.');
  }

  useEffect(() => {
    function handleKeyDown(event: KeyboardEvent) {
      const target = event.target as HTMLElement;
      if (target.matches('input, textarea, [contenteditable="true"]')) return;

      if (event.key === 'ArrowLeft' || event.key === 'ArrowRight') {
        const keys: VariantKey[] = ['A', 'B', 'C'];
        const currentIndex = keys.indexOf(variant);
        const offset = event.key === 'ArrowRight' ? 1 : -1;
        const nextIndex = (currentIndex + offset + keys.length) % keys.length;
        changeVariant(keys[nextIndex]);
      }
    }

    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [variant]);

  const sharedProps = {
    tasks,
    selectedTaskId,
    onSelectTask: setSelectedTaskId,
    onToggleTask: toggleTask,
  };

  return (
    <main className="prototype-shell">
      <div className="prototype-warning">PROTÓTIPO DESCARTÁVEL, sem persistência</div>
      {variant === 'A' && <VariantA {...sharedProps} completed={completed} />}
      {variant === 'B' && <VariantB {...sharedProps} completed={completed} />}
      {variant === 'C' && <VariantC {...sharedProps} selectedTask={selectedTask} />}
      {notice && (
        <button className="notice" onClick={() => setNotice('')}>
          {notice} <span>×</span>
        </button>
      )}
      <PrototypeSwitcher variant={variant} onChange={changeVariant} />
    </main>
  );
}

type LayoutProps = {
  tasks: Task[];
  selectedTaskId: number;
  onSelectTask: (id: number) => void;
  onToggleTask: (id: number) => void;
};

function VariantA({ tasks, onSelectTask, onToggleTask, completed }: LayoutProps & { completed: number }) {
  const days = ['Backlog', 'Terça', 'Quarta'];

  return (
    <section className="variant variant-a">
      <aside className="sidebar">
        <img className="brand-logo" src={brandLogo} alt="taskMy" />
        <p className="eyebrow">// esta semana</p>
        <nav>
          <a className="nav-item active" href="#backlog">▦ <span>Semana</span></a>
          <a className="nav-item" href="#notes">✎ <span>Notas</span></a>
          <a className="nav-item" href="#reports">◔ <span>Relatórios</span></a>
        </nav>
        <div className="sidebar-footer">
          <div className="mini-stat"><strong>{completed}</strong><span>concluídas</span></div>
          <div className="mini-stat"><strong>{tasks.length - completed}</strong><span>pendentes</span></div>
        </div>
      </aside>
      <div className="page-content">
        <header className="page-header">
          <div><p className="eyebrow">// 02 a 08 de setembro</p><h1>Minha semana</h1></div>
          <button className="primary-button">+ Adicionar</button>
        </header>
        <div className="week-toolbar"><button>‹</button><strong>Semana 36</strong><button>›</button><span className="spacer" /><span className="timer-pill">◷ 00:35 em andamento</span></div>
        <div className="activity-strip" aria-label="Atividade recente"><span className="activity-prompt">›</span><span className="activity-ok">●</span><span>última sessão registrada</span><strong>Segurança · 35 min</strong></div>
        <div className="column-board">
          {days.map((day) => (
            <div className="day-column" key={day}>
              <div className="column-title"><div><span className="day-dot" /> <strong>{day}</strong></div><span>{tasks.filter((task) => task.day === day).length}</span></div>
              <div className="task-stack">
                {tasks.filter((task) => task.day === day).map((task) => <TaskCard key={task.id} task={task} onToggle={onToggleTask} onSelect={onSelectTask} />)}
                {day === 'Backlog' && <button className="add-ghost">+ Nova tarefa</button>}
              </div>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}

function VariantB({ tasks, onSelectTask, onToggleTask, completed }: LayoutProps & { completed: number }) {
  const todayTasks = tasks.filter((task) => task.day === 'Terça');
  const progress = Math.round((completed / tasks.length) * 100);

  return (
    <section className="variant variant-b">
      <header className="focus-header">
        <div className="brand-mark"><span>task</span>My</div>
        <div className="focus-date"><p className="eyebrow">// terça-feira, 02 de setembro</p><h1>Um passo de cada vez.</h1></div>
        <button className="icon-button">⌕</button>
      </header>
      <div className="focus-metrics"><div><strong>{todayTasks.length}</strong><span>para hoje</span></div><div><strong>{progress}%</strong><span>da semana</span></div><div className="focus-note">◷ <span>35 min registrados hoje</span></div></div>
      <div className="date-strip"><button>‹</button>{['01 Seg', '02 Ter', '03 Qua', '04 Qui', '05 Sex'].map((day, index) => <button className={index === 1 ? 'date-card selected' : 'date-card'} key={day}><small>{day.split(' ')[1]}</small><strong>{day.split(' ')[0]}</strong><span>{tasks.filter((task) => task.day === ['Segunda', 'Terça', 'Quarta', 'Quinta', 'Sexta'][index]).length}</span></button>)}<button>›</button></div>
      <div className="focus-grid">
        <div className="focus-tasks"><div className="section-heading"><h2>Foco de hoje</h2><span>{todayTasks.length} tarefas</span></div>{todayTasks.map((task) => <FocusTask key={task.id} task={task} onToggle={onToggleTask} onSelect={onSelectTask} />)}<button className="wide-ghost">+ Adicionar ao foco</button></div>
        <aside className="focus-side"><p className="eyebrow">// nota rápida</p><h3>O que é importante agora?</h3><p>Terminar o primeiro rascunho antes de abrir uma nova frente.</p><div className="quote-line" /><span className="small-muted">Nota geral, sem tarefa vinculada</span></aside>
      </div>
    </section>
  );
}

function VariantC({ tasks, onSelectTask, onToggleTask, selectedTask }: LayoutProps & { selectedTask: Task }) {
  const estimated = useMemo(() => tasks.reduce((total, task) => total + task.estimate, 0), [tasks]);
  const spent = useMemo(() => tasks.reduce((total, task) => total + task.spent, 0), [tasks]);

  return (
    <section className="variant variant-c">
      <header className="list-header"><div><p className="eyebrow">// visão geral</p><h1>Todas as tarefas</h1></div><div className="list-actions"><button className="secondary-button">Filtrar</button><button className="primary-button">+ Nova tarefa</button></div></header>
      <div className="list-summary"><span><strong>{tasks.length}</strong> tarefas</span><span><strong>{estimated / 60}h</strong> estimadas</span><span><strong>{spent} min</strong> realizados</span><span className="search-box">⌕ Pesquisar tarefas</span></div>
      <div className="list-layout"><div className="task-table"><div className="table-head"><span>TAREFA</span><span>CATEGORIA</span><span>PLANEJAMENTO</span><span>PRIORIDADE</span></div>{tasks.map((task) => <ListRow key={task.id} task={task} active={selectedTask.id === task.id} onSelect={onSelectTask} onToggle={onToggleTask} />)}</div><aside className="detail-panel"><p className="eyebrow">// detalhes</p><h2>{selectedTask.title}</h2><span className="category-chip" style={{ background: selectedTask.categoryColor }}>{selectedTask.category}</span><div className="detail-block"><span className="small-muted">Progresso</span><strong>{selectedTask.subtasks.length ? `${selectedTask.subtasks.filter((item) => item.done).length}/${selectedTask.subtasks.length} subtarefas` : 'Sem subtarefas'}</strong></div><div className="detail-block"><span className="small-muted">Tempo</span><strong>{selectedTask.spent} de {selectedTask.estimate} min</strong></div><button className="detail-complete" onClick={() => onToggleTask(selectedTask.id)}>{selectedTask.status === 'done' ? '↶ Reabrir tarefa' : '✓ Concluir tarefa'}</button></aside></div>
    </section>
  );
}

function TaskCard({ task, onToggle, onSelect }: { task: Task; onToggle: (id: number) => void; onSelect: (id: number) => void }) {
  return <article className={`task-card ${task.status === 'done' ? 'is-done' : ''}`} onClick={() => onSelect(task.id)}><div className="task-card-top"><CompletionButton task={task} onToggle={onToggle} /><span className="category-chip" style={{ background: task.categoryColor }}>{task.category}</span><span className={`priority priority-${task.priority}`}>{task.priority === 'high' ? 'Alta' : task.priority === 'medium' ? 'Média' : 'Baixa'}</span></div><h3>{task.title}</h3><div className="task-meta"><span>{task.day}</span>{task.spent > 0 && <span>◷ {task.spent} min</span>}</div></article>;
}

function FocusTask({ task, onToggle, onSelect }: { task: Task; onToggle: (id: number) => void; onSelect: (id: number) => void }) {
  return <article className={`focus-task ${task.status === 'done' ? 'is-done' : ''}`} onClick={() => onSelect(task.id)}><CompletionButton task={task} onToggle={onToggle} /><div className="focus-task-main"><h3>{task.title}</h3><span className="category-text">{task.category} · {task.estimate} min</span></div><span className={`status-label status-${task.status}`}>{task.status === 'in-progress' ? 'Em andamento' : task.status === 'done' ? 'Concluída' : 'Pendente'}</span></article>;
}

function ListRow({ task, active, onSelect, onToggle }: { task: Task; active: boolean; onSelect: (id: number) => void; onToggle: (id: number) => void }) {
  return <div className={`table-row ${active ? 'active' : ''} ${task.status === 'done' ? 'is-done' : ''}`} onClick={() => onSelect(task.id)}><CompletionButton task={task} onToggle={onToggle} /><strong>{task.title}</strong><span className="category-text">{task.category}</span><span>{task.day}</span><span className={`priority priority-${task.priority}`}>{task.priority}</span></div>;
}

function CompletionButton({ task, onToggle }: { task: Task; onToggle: (id: number) => void }) {
  return <button className={`completion-button ${task.status === 'done' ? 'checked' : ''}`} aria-label={task.status === 'done' ? 'Reabrir tarefa' : 'Concluir tarefa'} onClick={(event) => { event.stopPropagation(); onToggle(task.id); }}>{task.status === 'done' ? '✓' : ''}</button>;
}

function PrototypeSwitcher({ variant, onChange }: { variant: VariantKey; onChange: (variant: VariantKey) => void }) {
  const keys: VariantKey[] = ['A', 'B', 'C'];
  const currentIndex = keys.indexOf(variant);
  const move = (offset: number) => onChange(keys[(currentIndex + offset + keys.length) % keys.length]);

  return import.meta.env.DEV ? <div className="prototype-switcher"><button onClick={() => move(-1)} aria-label="Variação anterior">←</button><span><strong>{variant}</strong> {variantNames[variant]}</span><button onClick={() => move(1)} aria-label="Próxima variação">→</button></div> : null;
}

createRoot(document.getElementById('root')!).render(<App />);
