import { useCallback, useEffect, useState, type FormEvent } from 'react';

import { ApiError } from '../../api/client';
import {
  createLearningSession,
  deleteLearningSession,
  getLearningSummary,
  listLearningSessions,
  updateLearningSession,
} from '../../api/learning';
import type { LearningSession, LearningSummary } from '../../api/types';
import { Badge } from '../../components/Badge';
import { ConfirmDialog } from '../../components/ConfirmDialog';
import { EmptyState } from '../../components/EmptyState';
import { ErrorBanner } from '../../components/ErrorBanner';
import { FormField } from '../../components/FormField';
import { Modal } from '../../components/Modal';
import { useDataSync } from '../../context/DataSyncContext';
import { useProjectsLookup } from '../../context/ProjectsContext';
import {
  formatDurationMinutes,
  formatLocalDate,
  getLocalTodayISO,
  getUserTimeZone,
} from '../../utils/date';

interface LearningFormState {
  topic: string;
  duration_minutes: string;
  session_date: string;
  notes: string;
  project_id: string;
}

const EMPTY_FORM: LearningFormState = {
  topic: '',
  duration_minutes: '45',
  session_date: '',
  notes: '',
  project_id: '',
};

export function LearningPage() {
  const { versions, invalidate } = useDataSync();
  const { projects, projectsById } = useProjectsLookup();
  const linkableProjects = projects.filter((p) => p.archived_at === null);

  const [sessions, setSessions] = useState<LearningSession[]>([]);
  const [summary, setSummary] = useState<LearningSummary>({
    total_sessions: 0,
    total_minutes: 0,
    total_hours: 0,
  });
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Filters
  const [topicFilter, setTopicFilter] = useState('');
  const [projectFilter, setProjectFilter] = useState('');
  const [fromDate, setFromDate] = useState('');
  const [toDate, setToDate] = useState('');

  // Modal state
  const [modalOpen, setModalOpen] = useState(false);
  const [editingSession, setEditingSession] = useState<LearningSession | null>(null);
  const [form, setForm] = useState<LearningFormState>(EMPTY_FORM);
  const [formError, setFormError] = useState<string | null>(null);
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});
  const [isSubmitting, setIsSubmitting] = useState(false);

  const [deleteTarget, setDeleteTarget] = useState<LearningSession | null>(null);
  const [isDeleting, setIsDeleting] = useState(false);

  const hasActiveFilters = Boolean(topicFilter.trim() || projectFilter || fromDate || toDate);

  const loadLearning = useCallback(
    async (signal?: AbortSignal) => {
      try {
        setError(null);
        const queryParams = {
          topic: topicFilter.trim() || undefined,
          unassigned: projectFilter === 'unassigned' ? true : undefined,
          project_id:
            projectFilter && projectFilter !== 'unassigned' ? Number(projectFilter) : undefined,
          from_date: fromDate || undefined,
          to_date: toDate || undefined,
        };
        const [items, totals] = await Promise.all([
          listLearningSessions(queryParams, signal),
          getLearningSummary(queryParams, signal),
        ]);
        setSessions(items);
        setSummary(totals);
      } catch (err) {
        if ((err as Error).name !== 'AbortError') {
          setError((err as Error).message || 'Failed to load learning sessions.');
        }
      } finally {
        if (!signal?.aborted) {
          setIsLoading(false);
        }
      }
    },
    [topicFilter, projectFilter, fromDate, toDate],
  );

  useEffect(() => {
    const controller = new AbortController();
    loadLearning(controller.signal);
    return () => controller.abort();
  }, [loadLearning, versions.learning, versions.projects]);

  const openCreateModal = () => {
    setEditingSession(null);
    setForm({ ...EMPTY_FORM, session_date: getLocalTodayISO() });
    setFormError(null);
    setFieldErrors({});
    setModalOpen(true);
  };

  const openEditModal = (entry: LearningSession) => {
    setEditingSession(entry);
    setForm({
      topic: entry.topic,
      duration_minutes: String(entry.duration_minutes),
      session_date: entry.session_date,
      notes: entry.notes ?? '',
      project_id: entry.project_id !== null ? String(entry.project_id) : '',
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

    const duration = Number(form.duration_minutes);
    const parsedProjectId = form.project_id ? Number(form.project_id) : null;

    try {
      if (editingSession) {
        await updateLearningSession(editingSession.id, {
          topic: form.topic,
          duration_minutes: duration,
          session_date: form.session_date,
          notes: form.notes || null,
          project_id: parsedProjectId,
        });
      } else {
        await createLearningSession(
          {
            topic: form.topic,
            duration_minutes: duration,
            session_date: form.session_date || getLocalTodayISO(),
            notes: form.notes || null,
            project_id: parsedProjectId,
          },
          getUserTimeZone(),
        );
      }
      setModalOpen(false);
      invalidate('learning');
    } catch (err) {
      if (err instanceof ApiError) {
        setFormError(err.message);
        setFieldErrors(err.fieldErrors);
      } else {
        setFormError('Unexpected error saving learning session.');
      }
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleDelete = async () => {
    if (!deleteTarget) return;
    setIsDeleting(true);
    setError(null);
    try {
      await deleteLearningSession(deleteTarget.id);
      setDeleteTarget(null);
      invalidate('learning');
    } catch (err) {
      setError((err as Error).message || 'Could not delete learning session.');
    } finally {
      setIsDeleting(false);
    }
  };

  const clearFilters = () => {
    setTopicFilter('');
    setProjectFilter('');
    setFromDate('');
    setToDate('');
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold text-slate-900">Learning Tracker</h1>
          <p className="text-xs text-slate-500">
            Log study sessions, topics, notes, and total learning hours.
          </p>
        </div>
        <button
          type="button"
          onClick={openCreateModal}
          className="rounded-lg bg-slate-900 px-3.5 py-2 text-xs font-medium text-white hover:bg-slate-800"
        >
          + Log Session
        </button>
      </div>

      {error ? <ErrorBanner message={error} onDismiss={() => setError(null)} /> : null}

      <section className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
          <p className="text-xs font-medium text-slate-500">Total Learning Time</p>
          <p className="mt-1 text-2xl font-semibold text-slate-900">
            {formatDurationMinutes(summary.total_minutes)}
          </p>
          <p className="mt-1 text-xs text-slate-500">{summary.total_hours} hours</p>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
          <p className="text-xs font-medium text-slate-500">Sessions Logged</p>
          <p className="mt-1 text-2xl font-semibold text-slate-900">{summary.total_sessions}</p>
          <p className="mt-1 text-xs text-slate-500">
            {hasActiveFilters ? 'Matching current filters' : 'All time'}
          </p>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
          <p className="text-xs font-medium text-slate-500">Average Session</p>
          <p className="mt-1 text-2xl font-semibold text-slate-900">
            {summary.total_sessions > 0
              ? formatDurationMinutes(Math.round(summary.total_minutes / summary.total_sessions))
              : '0m'}
          </p>
          <p className="mt-1 text-xs text-slate-500">Per study block</p>
        </div>
      </section>

      <section
        aria-label="Learning filters"
        className="grid grid-cols-1 gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-xs sm:grid-cols-2 lg:grid-cols-5"
      >
        <div>
          <label htmlFor="learning-filter-topic" className="block text-xs font-medium text-slate-600">
            Topic
          </label>
          <input
            id="learning-filter-topic"
            type="text"
            value={topicFilter}
            onChange={(e) => setTopicFilter(e.target.value)}
            placeholder="Exact topic"
            className="mt-1 w-full rounded-lg border border-slate-300 px-2.5 py-1.5 text-sm"
          />
        </div>

        <div>
          <label
            htmlFor="learning-filter-project"
            className="block text-xs font-medium text-slate-600"
          >
            Project
          </label>
          <select
            id="learning-filter-project"
            value={projectFilter}
            onChange={(e) => setProjectFilter(e.target.value)}
            className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-sm"
          >
            <option value="">All projects</option>
            <option value="unassigned">Unassigned</option>
            {projects.map((p) => (
              <option key={p.id} value={String(p.id)}>
                {p.name}
                {p.archived_at ? ' (archived)' : ''}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label htmlFor="learning-from-date" className="block text-xs font-medium text-slate-600">
            From Date
          </label>
          <input
            id="learning-from-date"
            type="date"
            value={fromDate}
            onChange={(e) => setFromDate(e.target.value)}
            className="mt-1 w-full rounded-lg border border-slate-300 px-2.5 py-1.5 text-sm"
          />
        </div>

        <div>
          <label htmlFor="learning-to-date" className="block text-xs font-medium text-slate-600">
            To Date
          </label>
          <input
            id="learning-to-date"
            type="date"
            value={toDate}
            onChange={(e) => setToDate(e.target.value)}
            className="mt-1 w-full rounded-lg border border-slate-300 px-2.5 py-1.5 text-sm"
          />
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
      ) : sessions.length === 0 ? (
        hasActiveFilters ? (
          <EmptyState
            title="No learning sessions match these filters"
            description="Try clearing the topic, project, or date range filters."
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
            title="No learning sessions logged yet"
            description="Record what you studied, for how long, and any key takeaways."
            action={
              <button
                type="button"
                onClick={openCreateModal}
                className="rounded-lg bg-slate-900 px-3 py-1.5 text-xs font-medium text-white hover:bg-slate-800"
              >
                + Log Session
              </button>
            }
          />
        )
      ) : (
        <ul className="space-y-2.5">
          {sessions.map((entry) => {
            const linkedProject =
              entry.project_id !== null ? projectsById.get(entry.project_id) : undefined;
            return (
              <li
                key={entry.id}
                className="flex flex-wrap items-start justify-between gap-3 rounded-xl border border-slate-200 bg-white px-4 py-3 shadow-xs"
              >
                <div className="min-w-0 flex-1 space-y-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="text-sm font-semibold text-slate-900">{entry.topic}</span>
                    <Badge tone="blue">{formatDurationMinutes(entry.duration_minutes)}</Badge>
                    <span className="text-xs text-slate-500">
                      {formatLocalDate(entry.session_date)}
                    </span>
                    {linkedProject ? (
                      <Badge tone="slate">
                        {linkedProject.name}
                        {linkedProject.archived_at ? ' (archived)' : ''}
                      </Badge>
                    ) : null}
                  </div>
                  {entry.notes ? (
                    <p className="text-xs whitespace-pre-line text-slate-600">{entry.notes}</p>
                  ) : null}
                </div>

                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={() => openEditModal(entry)}
                    className="rounded-md border border-slate-300 px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-50"
                  >
                    Edit
                  </button>
                  <button
                    type="button"
                    onClick={() => setDeleteTarget(entry)}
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
        title={editingSession ? 'Edit Learning Session' : 'Log Learning Session'}
        onClose={() => setModalOpen(false)}
      >
        <form onSubmit={handleSubmit} className="space-y-4">
          {formError ? <ErrorBanner message={formError} /> : null}

          <FormField id="learning-topic" label="Topic" error={fieldErrors.topic}>
            <input
              id="learning-topic"
              type="text"
              required
              maxLength={150}
              value={form.topic}
              onChange={(e) => setForm((f) => ({ ...f, topic: e.target.value }))}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              placeholder="e.g. SQLAlchemy 2.0 or React Hooks"
            />
          </FormField>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <FormField
              id="learning-duration"
              label="Duration (minutes)"
              error={fieldErrors.duration_minutes}
            >
              <input
                id="learning-duration"
                type="number"
                required
                min={1}
                max={1440}
                value={form.duration_minutes}
                onChange={(e) => setForm((f) => ({ ...f, duration_minutes: e.target.value }))}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </FormField>

            <FormField id="learning-date" label="Session Date" error={fieldErrors.session_date}>
              <input
                id="learning-date"
                type="date"
                required
                value={form.session_date}
                onChange={(e) => setForm((f) => ({ ...f, session_date: e.target.value }))}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
            </FormField>
          </div>

          <FormField id="learning-project" label="Project (optional)" error={fieldErrors.project_id}>
            <select
              id="learning-project"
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
              {editingSession?.project_id &&
              projectsById.get(editingSession.project_id)?.archived_at ? (
                <option value={String(editingSession.project_id)}>
                  {projectsById.get(editingSession.project_id)?.name} (archived)
                </option>
              ) : null}
            </select>
          </FormField>

          <FormField id="learning-notes" label="Notes" error={fieldErrors.notes}>
            <textarea
              id="learning-notes"
              rows={3}
              value={form.notes}
              onChange={(e) => setForm((f) => ({ ...f, notes: e.target.value }))}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              placeholder="Key insights, resources, or next steps"
            />
          </FormField>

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
              {isSubmitting ? 'Saving…' : editingSession ? 'Save Changes' : 'Log Session'}
            </button>
          </div>
        </form>
      </Modal>

      <ConfirmDialog
        open={deleteTarget !== null}
        title="Delete Learning Session"
        message={`Delete the "${deleteTarget?.topic ?? ''}" session? This cannot be undone.`}
        confirmLabel="Delete"
        isBusy={isDeleting}
        onConfirm={handleDelete}
        onCancel={() => setDeleteTarget(null)}
      />
    </div>
  );
}
