import { useCallback, useEffect, useState, type FormEvent } from 'react';

import { ApiError } from '../../api/client';
import { createTask, deleteTask, listTasks, updateTask } from '../../api/tasks';
import {
  TASK_PRIORITIES,
  TASK_STATUSES,
  type Task,
  type TaskDueFilter,
  type TaskPriority,
  type TaskStatus,
} from '../../api/types';
import { Badge, type BadgeTone } from '../../components/Badge';
import { ConfirmDialog } from '../../components/ConfirmDialog';
import { EmptyState } from '../../components/EmptyState';
import { ErrorBanner } from '../../components/ErrorBanner';
import { FormField } from '../../components/FormField';
import { Modal } from '../../components/Modal';
import { useDataSync } from '../../context/DataSyncContext';
import { useProjectsLookup } from '../../context/ProjectsContext';
import { formatLocalDate, getLocalTodayISO, getUserTimeZone } from '../../utils/date';

const STATUS_TONE: Record<TaskStatus, BadgeTone> = {
  todo: 'slate',
  in_progress: 'blue',
  done: 'emerald',
};

const PRIORITY_TONE: Record<TaskPriority, BadgeTone> = {
  high: 'rose',
  medium: 'amber',
  low: 'slate',
};

const STATUS_LABEL: Record<TaskStatus, string> = {
  todo: 'To Do',
  in_progress: 'In Progress',
  done: 'Done',
};

interface TaskFormState {
  title: string;
  description: string;
  status: TaskStatus;
  priority: TaskPriority;
  due_date: string;
  project_id: string;
}

const EMPTY_FORM: TaskFormState = {
  title: '',
  description: '',
  status: 'todo',
  priority: 'medium',
  due_date: '',
  project_id: '',
};

export function TasksPage() {
  const { versions, invalidate } = useDataSync();
  const { projects, projectsById } = useProjectsLookup();
  const linkableProjects = projects.filter((p) => p.archived_at === null);

  const [tasks, setTasks] = useState<Task[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Filters
  const [statusFilter, setStatusFilter] = useState<TaskStatus | ''>('');
  const [priorityFilter, setPriorityFilter] = useState<TaskPriority | ''>('');
  const [dueFilter, setDueFilter] = useState<TaskDueFilter | ''>('');
  const [projectFilter, setProjectFilter] = useState<string>('');

  // Modal state
  const [modalOpen, setModalOpen] = useState(false);
  const [editingTask, setEditingTask] = useState<Task | null>(null);
  const [form, setForm] = useState<TaskFormState>(EMPTY_FORM);
  const [formError, setFormError] = useState<string | null>(null);
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});
  const [isSubmitting, setIsSubmitting] = useState(false);

  // Delete dialog state
  const [deleteTarget, setDeleteTarget] = useState<Task | null>(null);
  const [isDeleting, setIsDeleting] = useState(false);

  const hasActiveFilters = Boolean(statusFilter || priorityFilter || dueFilter || projectFilter);

  const loadTasks = useCallback(
    async (signal?: AbortSignal) => {
      try {
        setError(null);
        const items = await listTasks(
          {
            status: statusFilter || undefined,
            priority: priorityFilter || undefined,
            due: dueFilter || undefined,
            local_date: dueFilter ? getLocalTodayISO() : undefined,
            tz: dueFilter ? getUserTimeZone() : undefined,
            unassigned: projectFilter === 'unassigned' ? true : undefined,
            project_id:
              projectFilter && projectFilter !== 'unassigned'
                ? Number(projectFilter)
                : undefined,
          },
          signal,
        );
        setTasks(items);
      } catch (err) {
        if ((err as Error).name !== 'AbortError') {
          setError((err as Error).message || 'Failed to load tasks.');
        }
      } finally {
        if (!signal?.aborted) {
          setIsLoading(false);
        }
      }
    },
    [statusFilter, priorityFilter, dueFilter, projectFilter],
  );

  useEffect(() => {
    const controller = new AbortController();
    loadTasks(controller.signal);
    return () => controller.abort();
  }, [loadTasks, versions.tasks, versions.projects]);

  const openCreateModal = () => {
    setEditingTask(null);
    setForm({ ...EMPTY_FORM, due_date: getLocalTodayISO() });
    setFormError(null);
    setFieldErrors({});
    setModalOpen(true);
  };

  const openEditModal = (task: Task) => {
    setEditingTask(task);
    setForm({
      title: task.title,
      description: task.description ?? '',
      status: task.status,
      priority: task.priority,
      due_date: task.due_date ?? '',
      project_id: task.project_id !== null ? String(task.project_id) : '',
    });
    setFormError(null);
    setFieldErrors({});
    setModalOpen(true);
  };

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setIsSubmitting(true);
    setFormError(null);
    setFieldErrors({});

    const parsedProjectId = form.project_id ? Number(form.project_id) : null;
    try {
      if (editingTask) {
        await updateTask(editingTask.id, {
          title: form.title,
          description: form.description || null,
          status: form.status,
          priority: form.priority,
          due_date: form.due_date || null,
          project_id: parsedProjectId,
        });
      } else {
        await createTask({
          title: form.title,
          description: form.description || null,
          status: form.status,
          priority: form.priority,
          due_date: form.due_date || null,
          project_id: parsedProjectId,
        });
      }
      setModalOpen(false);
      invalidate('tasks');
    } catch (err) {
      if (err instanceof ApiError) {
        setFormError(err.message);
        setFieldErrors(err.fieldErrors);
      } else {
        setFormError('Unexpected error saving task.');
      }
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleStatusChange = async (task: Task, nextStatus: TaskStatus) => {
    if (task.status === nextStatus) return;
    const previous = tasks;
    setError(null);
    setTasks((prev) => prev.map((t) => (t.id === task.id ? { ...t, status: nextStatus } : t)));
    try {
      await updateTask(task.id, { status: nextStatus });
      invalidate('tasks');
    } catch (err) {
      setTasks(previous);
      setError((err as Error).message || 'Could not update task status.');
    }
  };

  const handleDelete = async () => {
    if (!deleteTarget) return;
    setIsDeleting(true);
    setError(null);
    try {
      await deleteTask(deleteTarget.id);
      setDeleteTarget(null);
      invalidate('tasks');
    } catch (err) {
      setError((err as Error).message || 'Could not delete task.');
    } finally {
      setIsDeleting(false);
    }
  };

  const clearFilters = () => {
    setStatusFilter('');
    setPriorityFilter('');
    setDueFilter('');
    setProjectFilter('');
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold text-slate-900">Daily Tasks</h1>
          <p className="text-xs text-slate-500">
            Create, prioritize, schedule, and filter your tasks.
          </p>
        </div>
        <button
          type="button"
          onClick={openCreateModal}
          className="rounded-lg bg-slate-900 px-3.5 py-2 text-xs font-medium text-white hover:bg-slate-800"
        >
          + New Task
        </button>
      </div>

      {error ? <ErrorBanner message={error} onDismiss={() => setError(null)} /> : null}

      <section
        aria-label="Task filters"
        className="grid grid-cols-1 gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-xs sm:grid-cols-2 lg:grid-cols-5"
      >
        <div>
          <label htmlFor="filter-status" className="block text-xs font-medium text-slate-600">
            Status
          </label>
          <select
            id="filter-status"
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value as TaskStatus | '')}
            className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-sm"
          >
            <option value="">All statuses</option>
            {TASK_STATUSES.map((st) => (
              <option key={st} value={st}>
                {STATUS_LABEL[st]}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label htmlFor="filter-priority" className="block text-xs font-medium text-slate-600">
            Priority
          </label>
          <select
            id="filter-priority"
            value={priorityFilter}
            onChange={(e) => setPriorityFilter(e.target.value as TaskPriority | '')}
            className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-sm"
          >
            <option value="">All priorities</option>
            {TASK_PRIORITIES.map((p) => (
              <option key={p} value={p}>
                {p.charAt(0).toUpperCase() + p.slice(1)}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label htmlFor="filter-due" className="block text-xs font-medium text-slate-600">
            Due Scope
          </label>
          <select
            id="filter-due"
            value={dueFilter}
            onChange={(e) => setDueFilter(e.target.value as TaskDueFilter | '')}
            className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-sm"
          >
            <option value="">Any due date</option>
            <option value="today">Due today</option>
            <option value="overdue">Overdue</option>
          </select>
        </div>

        <div>
          <label htmlFor="filter-project" className="block text-xs font-medium text-slate-600">
            Project
          </label>
          <select
            id="filter-project"
            value={projectFilter}
            onChange={(e) => setProjectFilter(e.target.value)}
            className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-sm"
          >
            <option value="">All projects</option>
            <option value="unassigned">Unassigned</option>
            {projects.map((project) => (
              <option key={project.id} value={String(project.id)}>
                {project.name}
                {project.archived_at ? ' (archived)' : ''}
              </option>
            ))}
          </select>
        </div>

        <div className="flex items-end">
          <button
            type="button"
            disabled={!hasActiveFilters}
            onClick={clearFilters}
            className="w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm font-medium text-slate-700 hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-40"
          >
            Clear filters
          </button>
        </div>
      </section>

      {isLoading ? (
        <div className="h-48 animate-pulse rounded-xl border border-slate-200 bg-white" />
      ) : tasks.length === 0 ? (
        hasActiveFilters ? (
          <EmptyState
            title="No tasks match these filters"
            description="Try adjusting or clearing your status, priority, due, or project filters."
            action={
              <button
                type="button"
                onClick={clearFilters}
                className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
              >
                Clear filters
              </button>
            }
          />
        ) : (
          <EmptyState
            title="No tasks yet"
            description="Add your first daily task to start tracking priorities and due dates."
            action={
              <button
                type="button"
                onClick={openCreateModal}
                className="rounded-lg bg-slate-900 px-3 py-1.5 text-xs font-medium text-white hover:bg-slate-800"
              >
                + New Task
              </button>
            }
          />
        )
      ) : (
        <ul className="space-y-2.5">
          {tasks.map((task) => {
            const linkedProject =
              task.project_id !== null ? projectsById.get(task.project_id) : undefined;
            return (
              <li
                key={task.id}
                className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-200 bg-white px-4 py-3 shadow-xs"
              >
                <div className="min-w-0 flex-1 space-y-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <button
                      type="button"
                      onClick={() =>
                        handleStatusChange(task, task.status === 'done' ? 'todo' : 'done')
                      }
                      aria-label={
                        task.status === 'done'
                          ? `Reopen "${task.title}"`
                          : `Complete "${task.title}"`
                      }
                      className={`flex h-5 w-5 items-center justify-center rounded border text-xs transition-colors ${
                        task.status === 'done'
                          ? 'border-emerald-600 bg-emerald-600 text-white'
                          : 'border-slate-300 bg-white text-transparent hover:border-slate-500'
                      }`}
                    >
                      ✓
                    </button>
                    <span
                      className={`text-sm font-medium ${
                        task.status === 'done' ? 'text-slate-400 line-through' : 'text-slate-900'
                      }`}
                    >
                      {task.title}
                    </span>
                    <Badge tone={STATUS_TONE[task.status]}>{STATUS_LABEL[task.status]}</Badge>
                    <Badge tone={PRIORITY_TONE[task.priority]}>{task.priority}</Badge>
                    {linkedProject ? (
                      <Badge tone="slate">
                        {linkedProject.name}
                        {linkedProject.archived_at ? ' (archived)' : ''}
                      </Badge>
                    ) : null}
                  </div>
                  {task.description ? (
                    <p className="pl-7 text-xs text-slate-600">{task.description}</p>
                  ) : null}
                  {task.due_date ? (
                    <p className="pl-7 text-xs text-slate-500">
                      Due {formatLocalDate(task.due_date)}
                    </p>
                  ) : null}
                </div>

                <div className="flex items-center gap-2">
                  <select
                    aria-label={`Status for ${task.title}`}
                    value={task.status}
                    onChange={(e) => handleStatusChange(task, e.target.value as TaskStatus)}
                    className="rounded-md border border-slate-300 bg-white px-2 py-1 text-xs text-slate-700"
                  >
                    {TASK_STATUSES.map((st) => (
                      <option key={st} value={st}>
                        {STATUS_LABEL[st]}
                      </option>
                    ))}
                  </select>
                  <button
                    type="button"
                    onClick={() => openEditModal(task)}
                    className="rounded-md border border-slate-300 px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-50"
                  >
                    Edit
                  </button>
                  <button
                    type="button"
                    onClick={() => setDeleteTarget(task)}
                    className="rounded-md border border-rose-200 px-2.5 py-1 text-xs font-medium text-rose-700 hover:bg-rose-50"
                  >
                    Delete
                  </button>
                </div>
              </li>
            );
          })}
        </ul>
      )}

      <Modal
        open={modalOpen}
        title={editingTask ? 'Edit Task' : 'New Task'}
        onClose={() => setModalOpen(false)}
      >
        <form onSubmit={handleSubmit} className="space-y-4">
          {formError ? <ErrorBanner message={formError} /> : null}

          <FormField id="task-title" label="Title" error={fieldErrors.title}>
            <input
              id="task-title"
              type="text"
              required
              maxLength={200}
              value={form.title}
              onChange={(e) => setForm((f) => ({ ...f, title: e.target.value }))}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              placeholder="What needs to get done?"
            />
          </FormField>

          <FormField id="task-description" label="Description" error={fieldErrors.description}>
            <textarea
              id="task-description"
              rows={3}
              value={form.description}
              onChange={(e) => setForm((f) => ({ ...f, description: e.target.value }))}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              placeholder="Optional notes or context"
            />
          </FormField>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <FormField id="task-status" label="Status" error={fieldErrors.status}>
              <select
                id="task-status"
                value={form.status}
                onChange={(e) => setForm((f) => ({ ...f, status: e.target.value as TaskStatus }))}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
              >
                {TASK_STATUSES.map((st) => (
                  <option key={st} value={st}>
                    {STATUS_LABEL[st]}
                  </option>
                ))}
              </select>
            </FormField>

            <FormField id="task-priority" label="Priority" error={fieldErrors.priority}>
              <select
                id="task-priority"
                value={form.priority}
                onChange={(e) =>
                  setForm((f) => ({ ...f, priority: e.target.value as TaskPriority }))
                }
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
              >
                {TASK_PRIORITIES.map((p) => (
                  <option key={p} value={p}>
                    {p.charAt(0).toUpperCase() + p.slice(1)}
                  </option>
                ))}
              </select>
            </FormField>
          </div>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <FormField id="task-due-date" label="Due Date" error={fieldErrors.due_date}>
              <input
                id="task-due-date"
                type="date"
                value={form.due_date}
                onChange={(e) => setForm((f) => ({ ...f, due_date: e.target.value }))}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </FormField>

            <FormField id="task-project" label="Project" error={fieldErrors.project_id}>
              <select
                id="task-project"
                value={form.project_id}
                onChange={(e) => setForm((f) => ({ ...f, project_id: e.target.value }))}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
              >
                <option value="">None</option>
                {linkableProjects.map((project) => (
                  <option key={project.id} value={String(project.id)}>
                    {project.name}
                  </option>
                ))}
                {editingTask?.project_id &&
                projectsById.get(editingTask.project_id)?.archived_at ? (
                  <option value={String(editingTask.project_id)}>
                    {projectsById.get(editingTask.project_id)?.name} (archived)
                  </option>
                ) : null}
              </select>
            </FormField>
          </div>

          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={() => setModalOpen(false)}
              disabled={isSubmitting}
              className="rounded-lg border border-slate-300 px-3.5 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={isSubmitting}
              className="rounded-lg bg-slate-900 px-4 py-2 text-sm font-medium text-white hover:bg-slate-800 disabled:opacity-50"
            >
              {isSubmitting ? 'Saving…' : editingTask ? 'Save Changes' : 'Create Task'}
            </button>
          </div>
        </form>
      </Modal>

      <ConfirmDialog
        open={deleteTarget !== null}
        title="Delete Task"
        message={`Delete "${deleteTarget?.title ?? ''}"? This cannot be undone.`}
        confirmLabel="Delete"
        isBusy={isDeleting}
        onConfirm={handleDelete}
        onCancel={() => setDeleteTarget(null)}
      />
    </div>
  );
}
