import { type DragEvent, type FormEvent, type KeyboardEvent, type MouseEvent, type ReactNode, useEffect, useMemo, useRef, useState } from 'react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { AlertTriangle, Check, CheckCircle2, Circle, CircleCheck, ClipboardList, Command, GripVertical, Inbox, Keyboard, ListFilter, ListTodo, Pencil, Plus, RotateCcw, Search, Sparkles, Trash2, X } from 'lucide-react';
import { ErrorBoundary } from '@/components/error-boundary';
import { Toaster } from '@/components/ui/toaster';
import { TooltipProvider } from '@/components/ui/tooltip';
import NotFound from '@/pages/not-found';
import { Route, Switch, useLocation, Router as WouterRouter } from 'wouter';

const queryClient = new QueryClient();
const STORAGE_KEY = 'task-tracker-homework';

type Filter = 'All' | 'Active' | 'Completed';

type Task = {
  id: string;
  name: string;
  'due date': number;
  subject: string;
  points: number;
  'completed?': boolean;
};

type Draft = Pick<Task, 'name' | 'due date' | 'subject' | 'points'>;
type ContextMenuState = { taskId: string; x: number; y: number };

const starterTasks: Omit<Task, 'id'>[] = [
  { name: 'Read chapter 7 and annotate the margins', 'due date': 1, subject: 'History', points: 15, 'completed?': false },
  { name: 'Problem set 4: limits and continuity', 'due date': 3, subject: 'Calculus', points: 25, 'completed?': false },
  { name: 'Lab report: pendulum motion', 'due date': 5, subject: 'Physics', points: 30, 'completed?': false },
  { name: 'Outline final presentation', 'due date': 8, subject: 'English', points: 20, 'completed?': true },
];

function createId() {
  return typeof crypto !== 'undefined' && 'randomUUID' in crypto ? crypto.randomUUID() : `${Date.now()}-${Math.random().toString(16).slice(2)}`;
}

function withIds(items: Array<Partial<Task>>): Task[] {
  return items
    .filter((item) => typeof item.name === 'string')
    .map((item) => ({
      id: typeof item.id === 'string' ? item.id : createId(),
      name: String(item.name ?? ''),
      'due date': Number(item['due date'] ?? 0),
      subject: String(item.subject ?? 'General'),
      points: Number(item.points ?? 0),
      'completed?': Boolean(item['completed?']),
    }));
}

function loadTasks(): Task[] {
  const raw = localStorage.getItem(STORAGE_KEY);
  if (raw === null) return withIds(starterTasks);
  try {
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? withIds(parsed) : [];
  } catch {
    return [];
  }
}

function serializableTasks(tasks: Task[]) {
  return tasks.map(({ name, 'due date': dueDate, subject, points, 'completed?': completed }) => ({
    name,
    'due date': dueDate,
    subject,
    points,
    'completed?': completed,
  }));
}

function dueLabel(days: number) {
  if (days < 0) return `${Math.abs(days)} ${Math.abs(days) === 1 ? 'day' : 'days'} overdue`;
  if (days === 0) return 'Due today';
  if (days === 1) return 'Due tomorrow';
  return `Due in ${days} days`;
}

function AppHome() {
  const [tasks, setTasks] = useState<Task[]>(loadTasks);
  const [filter, setFilter] = useState<Filter>('All');
  const [search, setSearch] = useState('');
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [draft, setDraft] = useState<Draft | null>(null);
  const [draggedId, setDraggedId] = useState<string | null>(null);
  const [contextMenu, setContextMenu] = useState<ContextMenuState | null>(null);
  const [deleteId, setDeleteId] = useState<string | null>(null);
  const [toast, setToast] = useState<{ message: string; error?: boolean } | null>(null);
  const [addForm, setAddForm] = useState({ name: '', due: '', subject: '', points: '' });
  const searchRef = useRef<HTMLInputElement>(null);
  const titleRef = useRef<HTMLInputElement>(null);

  const selectedTask = tasks.find((task) => task.id === selectedId) ?? null;
  const completedCount = tasks.filter((task) => task['completed?']).length;
  const activeCount = tasks.length - completedCount;
  const visibleTasks = useMemo(() => {
    const query = search.trim().toLowerCase();
    return tasks.filter((task) => {
      if (filter === 'Active' && task['completed?']) return false;
      if (filter === 'Completed' && !task['completed?']) return false;
      if (!query) return true;
      return [task.name, task.subject, task['due date'], task.points].join(' ').toLowerCase().includes(query);
    });
  }, [filter, search, tasks]);

  useEffect(() => {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(serializableTasks(tasks)));
  }, [tasks]);

  useEffect(() => {
    if (!selectedTask) {
      setDraft(null);
      return;
    }
    setDraft({
      name: selectedTask.name,
      'due date': selectedTask['due date'],
      subject: selectedTask.subject,
      points: selectedTask.points,
    });
  }, [selectedId]);

  useEffect(() => {
    if (!toast) return;
    const timer = window.setTimeout(() => setToast(null), 2500);
    return () => window.clearTimeout(timer);
  }, [toast]);

  useEffect(() => {
    const closeMenu = () => setContextMenu(null);
    window.addEventListener('click', closeMenu);
    return () => window.removeEventListener('click', closeMenu);
  }, []);

  useEffect(() => {
    const onKeyDown = (event: globalThis.KeyboardEvent) => {
      const target = event.target as HTMLElement | null;
      const typing = target?.tagName === 'INPUT' || target?.tagName === 'TEXTAREA';
      if (event.ctrlKey && event.key.toLowerCase() === 'f') {
        event.preventDefault();
        searchRef.current?.focus();
        searchRef.current?.select();
        return;
      }
      if (event.ctrlKey && event.shiftKey && event.key.toLowerCase() === 'd') {
        event.preventDefault();
        clearCompleted();
        return;
      }
      if (typing) return;
      if (event.key === 'F2') {
        event.preventDefault();
        if (selectedTask) {
          titleRef.current?.focus();
          titleRef.current?.select();
        } else {
          showToast('Select an assignment to edit.', true);
        }
      }
      if (event.key === 'Delete') {
        event.preventDefault();
        if (selectedTask) setDeleteId(selectedTask.id);
        else showToast('Select an assignment to delete.', true);
      }
      if (event.key === ' ') {
        event.preventDefault();
        if (selectedTask) toggleTask(selectedTask.id);
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  });

  function showToast(message: string, error = false) {
    setToast({ message, error });
  }

  function toggleTask(id: string) {
    setTasks((current) => current.map((task) => task.id === id ? { ...task, 'completed?': !task['completed?'] } : task));
    setSelectedId(id);
    showToast('Assignment status updated.');
  }

  function addTask(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const name = addForm.name.trim();
    const subject = addForm.subject.trim() || 'General';
    const due = Number(addForm.due);
    const points = Number(addForm.points);
    if (!name) {
      showToast('Give the assignment a name first.', true);
      return;
    }
    if (!Number.isInteger(due) || !Number.isInteger(points) || points < 0) {
      showToast('Due days and points must be whole numbers.', true);
      return;
    }
    const task: Task = { id: createId(), name, 'due date': due, subject, points, 'completed?': false };
    setTasks((current) => [...current, task]);
    setSelectedId(task.id);
    setAddForm({ name: '', due: '', subject: '', points: '' });
    showToast('Assignment added to your list.');
  }

  function saveDraft() {
    if (!selectedTask || !draft) return;
    const name = draft.name.trim();
    if (!name) {
      showToast('An assignment needs a name.', true);
      return;
    }
    if (!Number.isInteger(draft['due date']) || !Number.isInteger(draft.points) || draft.points < 0) {
      showToast('Due days and points must be whole numbers.', true);
      return;
    }
    setTasks((current) => current.map((task) => task.id === selectedTask.id ? {
      ...task,
      ...draft,
      name,
      subject: draft.subject.trim() || 'General',
    } : task));
    showToast('Assignment saved.');
  }

  function clearCompleted() {
    if (!completedCount) {
      showToast('There are no completed assignments to clear.', true);
      return;
    }
    setTasks((current) => current.filter((task) => !task['completed?']));
    setSelectedId(null);
    showToast(`${completedCount} completed ${completedCount === 1 ? 'assignment' : 'assignments'} cleared.`);
  }

  function confirmDelete() {
    if (!deleteId) return;
    const deleted = tasks.find((task) => task.id === deleteId);
    setTasks((current) => current.filter((task) => task.id !== deleteId));
    if (selectedId === deleteId) setSelectedId(null);
    setDeleteId(null);
    showToast(`Deleted “${deleted?.name ?? 'assignment'}”.`);
  }

  function reorder(targetId: string) {
    if (!draggedId || draggedId === targetId) return;
    setTasks((current) => {
      const next = [...current];
      const from = next.findIndex((task) => task.id === draggedId);
      const to = next.findIndex((task) => task.id === targetId);
      if (from < 0 || to < 0) return current;
      const [moved] = next.splice(from, 1);
      next.splice(next.findIndex((task) => task.id === targetId), 0, moved);
      return next;
    });
    setDraggedId(null);
    showToast('List order updated.');
  }

  function openContextMenu(event: MouseEvent, taskId: string) {
    event.preventDefault();
    setSelectedId(taskId);
    setContextMenu({ taskId, x: Math.min(event.clientX, window.innerWidth - 195), y: Math.min(event.clientY, window.innerHeight - 145) });
  }

  function onTaskDragStart(event: DragEvent<HTMLDivElement>, id: string) {
    setDraggedId(id);
    event.dataTransfer.effectAllowed = 'move';
    event.dataTransfer.setData('text/plain', id);
  }

  function setField<K extends keyof Draft>(key: K, value: Draft[K]) {
    setDraft((current) => current ? { ...current, [key]: value } : current);
  }

  return (
    <div className="app-shell">
      <aside className="side-rail" data-testid="sidebar-workspace">
        <div className="brand-lockup">
          <div className="brand-mark" aria-hidden="true"><Sparkles size={17} /></div>
          <span className="brand-name">Task tracker</span>
        </div>
        <div className="rail-kicker">Your workspace</div>
        <nav className="rail-nav" aria-label="Task filters">
          <button className={`rail-item ${filter === 'All' ? 'active' : ''}`} onClick={() => setFilter('All')} data-testid="button-filter-all">
            <span className="rail-item-main"><Inbox size={15} />All assignments</span><span className="rail-count">{tasks.length}</span>
          </button>
          <button className={`rail-item ${filter === 'Active' ? 'active' : ''}`} onClick={() => setFilter('Active')} data-testid="button-filter-active">
            <span className="rail-item-main"><ListTodo size={15} />In progress</span><span className="rail-count">{activeCount}</span>
          </button>
          <button className={`rail-item ${filter === 'Completed' ? 'active' : ''}`} onClick={() => setFilter('Completed')} data-testid="button-filter-completed">
            <span className="rail-item-main"><CircleCheck size={15} />Completed</span><span className="rail-count">{completedCount}</span>
          </button>
        </nav>
        <div className="rail-rule" />
        <div className="rail-note">
          <div className="rail-note-label">Small ritual</div>
          <p className="rail-note-copy">Choose one assignment. Give it your next twenty focused minutes.</p>
        </div>
        <div className="rail-footer"><span className="offline-dot" />Saved locally</div>
      </aside>

      <main className="workspace">
        <div className="workspace-inner">
          <header className="topbar">
            <div>
              <div className="eyebrow"><span className="eyebrow-line" />A quiet place to get things done</div>
              <h1 className="page-title">Good work starts<br />with a clear list.</h1>
              <p className="page-subtitle">Keep the next assignment visible, current, and easy to finish.</p>
            </div>
            <div className="top-actions">
              <button className="ghost-button" onClick={clearCompleted} data-testid="button-clear-completed-top">Clear completed</button>
              <button className="outline-button" onClick={() => searchRef.current?.focus()} data-testid="button-focus-search"><Search size={14} />Find assignment</button>
            </div>
          </header>

          <form className="add-card" onSubmit={addTask} data-testid="form-add-task">
            <div className="add-card-header">
              <div className="section-label"><Plus size={15} />Add an assignment</div>
              <span className="shortcut-hint">Press Enter to add</span>
            </div>
            <div className="add-grid">
              <label className="field"><span className="field-label">Task name</span><input autoFocus className="text-input" value={addForm.name} onChange={(event) => setAddForm({ ...addForm, name: event.target.value })} placeholder="What needs your attention?" data-testid="input-add-name" /></label>
              <label className="field"><span className="field-label">Due in days</span><input className="text-input" type="number" value={addForm.due} onChange={(event) => setAddForm({ ...addForm, due: event.target.value })} placeholder="3" data-testid="input-add-due" /></label>
              <label className="field"><span className="field-label">Subject</span><input className="text-input" value={addForm.subject} onChange={(event) => setAddForm({ ...addForm, subject: event.target.value })} placeholder="History" data-testid="input-add-subject" /></label>
              <label className="field"><span className="field-label">Points</span><input className="text-input" type="number" min="0" value={addForm.points} onChange={(event) => setAddForm({ ...addForm, points: event.target.value })} placeholder="20" data-testid="input-add-points" /></label>
              <button className="primary-button add-submit" type="submit" data-testid="button-add-task"><Plus size={15} />Add task</button>
            </div>
          </form>

          <div className="toolbar">
            <div className="filter-tabs" role="tablist" aria-label="Assignment status">
              {(['All', 'Active', 'Completed'] as Filter[]).map((item) => (
                <button key={item} className={`filter-tab ${filter === item ? 'active' : ''}`} onClick={() => setFilter(item)} role="tab" aria-selected={filter === item} data-testid={`tab-filter-${item.toLowerCase()}`}>
                  {item}<span className="filter-num">{item === 'All' ? tasks.length : item === 'Active' ? activeCount : completedCount}</span>
                </button>
              ))}
            </div>
            <label className="search-wrap">
              <Search size={15} />
              <input ref={searchRef} className="text-input search-input" type="search" value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search assignments..." aria-label="Search assignments" data-testid="input-search" />
              <span className="search-shortcut">⌘ F</span>
            </label>
          </div>

          <div className="content-grid">
            <section className="task-panel" aria-label="Assignments">
              <div className="panel-heading">
                <div className="panel-heading-title"><ClipboardList size={17} />Assignments</div>
                <span className="panel-meta">{visibleTasks.length} showing</span>
              </div>
              <div className="task-list">
                {visibleTasks.length === 0 ? (
                  <div className="empty-state" data-testid="empty-state">
                    <div className="empty-mark">{tasks.length === 0 ? <Plus size={21} /> : <Search size={21} />}</div>
                    <div className="empty-title">{tasks.length === 0 ? 'Your list is open.' : 'Nothing matches that view.'}</div>
                    <p className="empty-copy">{tasks.length === 0 ? 'Add the next thing you need to do above. It will stay here, even when you close the browser.' : 'Try a different search or switch back to all assignments.'}</p>
                  </div>
                ) : visibleTasks.map((task, index) => (
                  <div
                    className={`task-row ${selectedId === task.id ? 'selected' : ''} ${task['completed?'] ? 'completed' : ''} ${draggedId === task.id ? 'dragging' : ''}`}
                    key={task.id}
                    draggable
                    onClick={() => setSelectedId(task.id)}
                    onContextMenu={(event) => openContextMenu(event, task.id)}
                    onDragStart={(event) => onTaskDragStart(event, task.id)}
                    onDragOver={(event) => event.preventDefault()}
                    onDrop={() => reorder(task.id)}
                    onDragEnd={() => setDraggedId(null)}
                    style={{ animationDelay: `${Math.min(index * 35, 210)}ms` }}
                    data-testid={`row-task-${task.id}`}
                  >
                    <div className="drag-grip" aria-hidden="true"><GripVertical size={15} /></div>
                    <button className={`check-button ${task['completed?'] ? 'done' : ''}`} onClick={(event) => { event.stopPropagation(); toggleTask(task.id); }} aria-label={task['completed?'] ? `Mark ${task.name} active` : `Complete ${task.name}`} data-testid={`button-toggle-task-${task.id}`}>
                      {task['completed?'] && <Check size={12} strokeWidth={3} />}
                    </button>
                    <div className="task-main">
                      <div className="task-title" data-testid={`text-task-name-${task.id}`}>{task.name}</div>
                      <div className="task-details">
                        <span className={`task-due ${task['due date'] < 0 ? 'late' : ''}`}>{dueLabel(task['due date'])}</span>
                        <span aria-hidden="true">·</span><span className="subject-pill">{task.subject}</span>
                        <span aria-hidden="true">·</span><span>{task.points} pts</span>
                      </div>
                    </div>
                    <div className="task-actions">
                      <button className="icon-button edit-action" onClick={(event) => { event.stopPropagation(); setSelectedId(task.id); window.setTimeout(() => { titleRef.current?.focus(); titleRef.current?.select(); }, 0); }} aria-label={`Edit ${task.name}`} data-testid={`button-edit-task-${task.id}`}><Pencil size={14} /></button>
                      <button className="icon-button danger" onClick={(event) => { event.stopPropagation(); setDeleteId(task.id); }} aria-label={`Delete ${task.name}`} data-testid={`button-delete-task-${task.id}`}><Trash2 size={14} /></button>
                    </div>
                  </div>
                ))}
              </div>
            </section>

            <aside className="detail-panel" aria-label="Selected assignment">
              {selectedTask && draft ? (
                <>
                  <div className="panel-heading">
                    <div className="panel-heading-title"><Pencil size={16} />Assignment details</div>
                    <button className="icon-button" onClick={() => setSelectedId(null)} aria-label="Close details" data-testid="button-close-details"><X size={15} /></button>
                  </div>
                  <div className="detail-body">
                    <div className="detail-overline"><span>Selected assignment</span><span>F2 to edit</span></div>
                    <input ref={titleRef} className="detail-title-input" value={draft.name} onChange={(event) => setField('name', event.target.value)} onKeyDown={(event) => { if (event.key === 'Enter') { event.preventDefault(); saveDraft(); } }} aria-label="Assignment title" data-testid="input-edit-title" />
                    <button className={`detail-status ${selectedTask['completed?'] ? 'done' : ''}`} onClick={() => toggleTask(selectedTask.id)} data-testid="button-toggle-selected">
                      {selectedTask['completed?'] ? <CheckCircle2 size={15} /> : <Circle size={15} />}
                      {selectedTask['completed?'] ? 'Completed — nice work' : 'Mark as completed'}
                    </button>
                    <div className="detail-fields">
                      <label className="detail-field"><span className="field-label">Due in days</span><input className="text-input" type="number" value={draft['due date']} onChange={(event) => setField('due date', Number(event.target.value))} data-testid="input-edit-due" /></label>
                      <label className="detail-field"><span className="field-label">Points</span><input className="text-input" type="number" min="0" value={draft.points} onChange={(event) => setField('points', Number(event.target.value))} data-testid="input-edit-points" /></label>
                      <label className="detail-field" style={{ gridColumn: '1 / -1' }}><span className="field-label">Subject</span><input className="text-input" value={draft.subject} onChange={(event) => setField('subject', event.target.value)} data-testid="input-edit-subject" /></label>
                    </div>
                    <div className="detail-footer">
                      <button className="danger-button" onClick={() => setDeleteId(selectedTask.id)} data-testid="button-delete-selected"><Trash2 size={14} />Delete assignment</button>
                      <div className="detail-buttons">
                        <span className="save-note">Saved locally</span>
                        <button className="primary-button" onClick={saveDraft} data-testid="button-save-task"><Check size={14} />Save changes</button>
                      </div>
                    </div>
                  </div>
                </>
              ) : (
                <div className="detail-empty" data-testid="detail-empty">
                  <div><Keyboard size={27} /><div className="empty-title">Pick an assignment</div><p className="empty-copy">Select a row to edit details, or use F2 to jump into the title.</p></div>
                </div>
              )}
            </aside>
          </div>

          <footer className="bottom-bar">
            <div className="status-copy"><span className="status-dot" />{activeCount} active <span aria-hidden="true">/</span> {tasks.length} total <span aria-hidden="true">·</span> {tasks.reduce((total, task) => total + task.points, 0)} points in view</div>
            <div className="bottom-hints"><span><kbd>Space</kbd> complete</span><span><kbd>F2</kbd> edit</span><span><kbd>Delete</kbd> remove</span></div>
          </footer>
        </div>
      </main>

      {toast && <div className={`toast ${toast.error ? 'error' : ''}`} role="status" data-testid="status-toast">{toast.error ? <AlertTriangle size={15} /> : <CheckCircle2 size={15} />}{toast.message}</div>}

      {contextMenu && (
        <div className="context-menu" style={{ left: contextMenu.x, top: contextMenu.y }} onClick={(event) => event.stopPropagation()} data-testid="context-menu">
          <button className="context-item" onClick={() => { setSelectedId(contextMenu.taskId); setContextMenu(null); window.setTimeout(() => { titleRef.current?.focus(); titleRef.current?.select(); }, 0); }} data-testid="context-edit"><Pencil size={14} />Edit assignment <span style={{ marginLeft: 'auto', opacity: .55 }}>F2</span></button>
          <button className="context-item" onClick={() => { toggleTask(contextMenu.taskId); setContextMenu(null); }} data-testid="context-toggle"><CheckCircle2 size={14} />Toggle completion <span style={{ marginLeft: 'auto', opacity: .55 }}>Space</span></button>
          <div className="context-divider" />
          <button className="context-item danger" onClick={() => { setDeleteId(contextMenu.taskId); setContextMenu(null); }} data-testid="context-delete"><Trash2 size={14} />Delete assignment <span style={{ marginLeft: 'auto', opacity: .55 }}>Del</span></button>
        </div>
      )}

      {deleteId && (
        <div className="modal-backdrop" role="presentation" onMouseDown={(event) => { if (event.target === event.currentTarget) setDeleteId(null); }}>
          <div className="confirm-modal" role="dialog" aria-modal="true" aria-labelledby="delete-title" data-testid="delete-dialog">
            <div className="confirm-icon"><Trash2 size={18} /></div>
            <h2 id="delete-title">Remove this assignment?</h2>
            <p>This will take “{tasks.find((task) => task.id === deleteId)?.name}” out of your list. This cannot be undone.</p>
            <div className="confirm-actions">
              <button className="outline-button" onClick={() => setDeleteId(null)} data-testid="button-cancel-delete">Keep it</button>
              <button className="danger-solid" onClick={confirmDelete} data-testid="button-confirm-delete">Delete assignment</button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

function Router() {
  return (
    <RoutedErrorBoundary>
      <Switch>
        <Route path="/" component={AppHome} />
        <Route component={NotFound} />
      </Switch>
    </RoutedErrorBoundary>
  );
}

function RoutedErrorBoundary({ children }: { children: ReactNode }) {
  const [location] = useLocation();
  return <ErrorBoundary resetKey={location}>{children}</ErrorBoundary>;
}

function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <TooltipProvider>
        <WouterRouter base={import.meta.env.BASE_URL.replace(/\/$/, '')}>
          <Router />
        </WouterRouter>
        <Toaster />
      </TooltipProvider>
    </QueryClientProvider>
  );
}

export default App;