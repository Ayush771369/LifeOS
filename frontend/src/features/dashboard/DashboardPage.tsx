import { useCallback, useEffect, useState } from 'react';

import { fetchDashboard } from '../../api/dashboard';
import { updateTask } from '../../api/tasks';
import type { DashboardSummary, Task, TaskPriority } from '../../api/types';
import { Badge, type BadgeTone } from '../../components/Badge';
import { EmptyState } from '../../components/EmptyState';
import { ErrorBanner } from '../../components/ErrorBanner';
import { useDataSync } from '../../context/DataSyncContext';
import { useProjectsLookup } from '../../context/ProjectsContext';
import { formatDurationMinutes, formatLocalDate, getLocalTodayISO, getUserTimeZone } from '../../utils/date';
import type { AppRoute } from '../../utils/hashRoute';

const PRIORITY_TONE: Record<TaskPriority, BadgeTone> = {
  high: 'rose',
  medium: 'amber',
  low: 'slate',
};

export function DashboardPage({ onNavigate }: { onNavigate: (route: AppRoute) => void }) {
  const { versions, invalidate } = useDataSync();
  const { projectsById } = useProjectsLookup();
  const [localDate, setLocalDate] = useState<string>(() => getLocalTodayISO());
  const [tz] = useState<string>(() => getUserTimeZone());
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [pendingTaskId, setPendingTaskId] = useState<number | null>(null);

  const loadDashboard = useCallback(
    async (signal?: AbortSignal) => {
      try {
        setError(null);
        const data = await fetchDashboard({ local_date: localDate, tz }, signal);
        setSummary(data);
      } catch (err) {
        if ((err as Error).name !== 'AbortError') {
          setError((err as Error).message || 'Failed to load dashboard.');
        }
      } finally {
        if (!signal?.aborted) {
          setIsLoading(false);
        }
      }
    },
    [localDate, tz],
  );

  useEffect(() => {
    const controller = new AbortController();
    loadDashboard(controller.signal);
    return () => controller.abort();
  }, [loadDashboard, versions.tasks, versions.projects, versions.learning]);

  // Refresh automatically if calendar day rolls over while the tab stays open
  useEffect(() => {
    const syncToday = () => {
      const current = getLocalTodayISO();
      setLocalDate((prev) => (prev === current ? prev : current));
    };
    window.addEventListener('focus', syncToday);
    document.addEventListener('visibilitychange', syncToday);
    return () => {
      window.removeEventListener('focus', syncToday);
      document.removeEventListener('visibilitychange', syncToday);
    };
  }, []);

  const handleMarkDone = async (task: Task) => {
    if (!summary || pendingTaskId !== null) return;
    const previous = summary;
    setPendingTaskId(task.id);
    setError(null);

    // Optimistic move from open lists to completed today
    setSummary({
      ...summary,
      todays_tasks: summary.todays_tasks.filter((t) => t.id !== task.id),
      overdue_tasks: summary.overdue_tasks.filter((t) => t.id !== task.id),
      completed_today_tasks: [{ ...task, status: 'done' }, ...summary.completed_today_tasks],
      completed_today_count: summary.completed_today_count + 1,
      total_completed_count: summary.total_completed_count + 1,
    });

    try {
      await updateTask(task.id, { status: 'done' });
      invalidate('tasks');
    } catch (err) {
      setSummary(previous);
      setError((err as Error).message || 'Could not update task.');
    } finally {
      setPendingTaskId(null);
    }
  };

  if (isLoading && !summary) {
    return (
      <div className="space-y-4">
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {[0, 1, 2, 3].map((idx) => (
            <div key={idx} className="h-24 animate-pulse rounded-xl border border-slate-200 bg-white" />
          ))}
        </div>
        <div className="h-64 animate-pulse rounded-xl border border-slate-200 bg-white" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold text-slate-900">Dashboard</h1>
          <p className="text-xs text-slate-500">
            {formatLocalDate(summary?.local_date ?? localDate)} · Timezone: {summary?.tz ?? tz}
          </p>
        </div>
        <button
          type="button"
          onClick={() => onNavigate('tasks')}
          className="rounded-lg bg-slate-900 px-3.5 py-2 text-xs font-medium text-white hover:bg-slate-800"
        >
          Manage Tasks
        </button>
      </div>

      {error ? <ErrorBanner message={error} onDismiss={() => setError(null)} /> : null}

      <section aria-label="Key metrics" className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <MetricCard
          label="Today's Tasks"
          value={String(summary?.todays_tasks.length ?? 0)}
          hint={
            summary && summary.overdue_tasks.length > 0
              ? `${summary.overdue_tasks.length} overdue`
              : 'On schedule'
          }
        />
        <MetricCard
          label="Completed Tasks"
          value={String(summary?.completed_today_count ?? 0)}
          hint={`${summary?.total_completed_count ?? 0} total completed`}
        />
        <MetricCard
          label="Active Projects"
          value={String(summary?.active_projects_count ?? 0)}
          hint="In progress"
        />
        <MetricCard
          label="Total Learning Hours"
          value={`${summary?.total_learning_hours ?? 0}h`}
          hint={`${formatDurationMinutes(summary?.today_learning_minutes ?? 0)} today`}
        />
      </section>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <section className="space-y-4 rounded-xl border border-slate-200 bg-white p-5 shadow-xs lg:col-span-2">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-slate-900">Today&apos;s Tasks</h2>
            <button
              type="button"
              onClick={() => onNavigate('tasks')}
              className="text-xs font-medium text-sky-700 hover:underline"
            >
              View all
            </button>
          </div>

          {summary && summary.overdue_tasks.length > 0 ? (
            <div className="space-y-2 rounded-lg border border-rose-200 bg-rose-50/70 p-3">
              <p className="text-xs font-semibold text-rose-800">
                Overdue ({summary.overdue_tasks.length})
              </p>
              <ul className="space-y-2">
                {summary.overdue_tasks.map((task) => (
                  <TaskRow
                    key={task.id}
                    task={task}
                    projectName={task.project_id ? projectsById.get(task.project_id)?.name : undefined}
                    isPending={pendingTaskId === task.id}
                    onMarkDone={() => handleMarkDone(task)}
                  />
                ))}
              </ul>
            </div>
          ) : null}

          {summary && summary.todays_tasks.length > 0 ? (
            <ul className="space-y-2">
              {summary.todays_tasks.map((task) => (
                <TaskRow
                  key={task.id}
                  task={task}
                  projectName={task.project_id ? projectsById.get(task.project_id)?.name : undefined}
                  isPending={pendingTaskId === task.id}
                  onMarkDone={() => handleMarkDone(task)}
                />
              ))}
            </ul>
          ) : (
            <EmptyState
              title="No open tasks due today"
              description="Tasks scheduled for today will appear here."
            />
          )}

          {summary && summary.completed_today_tasks.length > 0 ? (
            <div className="border-t border-slate-100 pt-4">
              <h3 className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-500">
                Completed Today ({summary.completed_today_count})
              </h3>
              <ul className="space-y-1.5">
                {summary.completed_today_tasks.map((task) => (
                  <li
                    key={task.id}
                    className="flex items-center justify-between rounded-lg bg-slate-50 px-3 py-2 text-sm text-slate-500"
                  >
                    <span className="line-through">{task.title}</span>
                    <Badge tone="emerald">done</Badge>
                  </li>
                ))}
              </ul>
            </div>
          ) : null}
        </section>

        <section className="space-y-4 rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-slate-900">Active Projects</h2>
            <button
              type="button"
              onClick={() => onNavigate('projects')}
              className="text-xs font-medium text-sky-700 hover:underline"
            >
              View all
            </button>
          </div>

          {summary && summary.active_projects.length > 0 ? (
            <ul className="space-y-2.5">
              {summary.active_projects.map((project) => (
                <li
                  key={project.id}
                  className="rounded-lg border border-slate-200 px-3.5 py-2.5"
                >
                  <div className="flex items-start justify-between gap-2">
                    <p className="text-sm font-medium text-slate-900">{project.name}</p>
                    <Badge tone="blue">{project.status}</Badge>
                  </div>
                  {project.deadline ? (
                    <p className="mt-1 text-xs text-slate-500">
                      Deadline: {formatLocalDate(project.deadline)}
                    </p>
                  ) : null}
                </li>
              ))}
            </ul>
          ) : (
            <EmptyState
              title="No active projects"
              description="Create or activate a project to track deadlines here."
            />
          )}
        </section>
      </div>
    </div>
  );
}

function MetricCard({ label, value, hint }: { label: string; value: string; hint: string }) {
  return (
    <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
      <p className="text-xs font-medium text-slate-500">{label}</p>
      <p className="mt-1 text-2xl font-semibold text-slate-900">{value}</p>
      <p className="mt-1 text-xs text-slate-500">{hint}</p>
    </div>
  );
}

function TaskRow({
  task,
  projectName,
  isPending,
  onMarkDone,
}: {
  task: Task;
  projectName?: string;
  isPending: boolean;
  onMarkDone: () => void;
}) {
  return (
    <li className="flex items-center justify-between gap-3 rounded-lg border border-slate-200 bg-white px-3.5 py-2.5">
      <div className="min-w-0 flex-1">
        <div className="flex flex-wrap items-center gap-2">
          <p className="truncate text-sm font-medium text-slate-900">{task.title}</p>
          <Badge tone={PRIORITY_TONE[task.priority]}>{task.priority}</Badge>
          {task.status === 'in_progress' ? <Badge tone="blue">in progress</Badge> : null}
          {projectName ? <Badge tone="slate">{projectName}</Badge> : null}
        </div>
        {task.due_date ? (
          <p className="mt-0.5 text-xs text-slate-500">Due {formatLocalDate(task.due_date)}</p>
        ) : null}
      </div>
      <button
        type="button"
        disabled={isPending}
        onClick={onMarkDone}
        className="shrink-0 rounded-md border border-slate-300 px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-100 disabled:opacity-50"
      >
        {isPending ? 'Saving…' : 'Mark done'}
      </button>
    </li>
  );
}
