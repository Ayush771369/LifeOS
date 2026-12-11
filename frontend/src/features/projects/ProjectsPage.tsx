import { useCallback, useEffect, useState, type FormEvent } from 'react';

import { ApiError } from '../../api/client';
import {
  archiveProject,
  createProject,
  deleteProject,
  listProjects,
  unarchiveProject,
  updateProject,
} from '../../api/projects';
import { PROJECT_STATUSES, type Project, type ProjectStatus } from '../../api/types';
import { Badge, type BadgeTone } from '../../components/Badge';
import { ConfirmDialog } from '../../components/ConfirmDialog';
import { EmptyState } from '../../components/EmptyState';
import { ErrorBanner } from '../../components/ErrorBanner';
import { FormField } from '../../components/FormField';
import { Modal } from '../../components/Modal';
import { useDataSync } from '../../context/DataSyncContext';
import { formatLocalDate } from '../../utils/date';

const STATUS_TONE: Record<ProjectStatus, BadgeTone> = {
  planned: 'slate',
  active: 'blue',
  paused: 'amber',
  completed: 'emerald',
};

interface ProjectFormState {
  name: string;
  description: string;
  status: ProjectStatus;
  deadline: string;
}

const EMPTY_FORM: ProjectFormState = {
  name: '',
  description: '',
  status: 'active',
  deadline: '',
};

export function ProjectsPage() {
  const { versions, invalidate } = useDataSync();

  const [projects, setProjects] = useState<Project[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [statusFilter, setStatusFilter] = useState<ProjectStatus | ''>('');
  const [includeArchived, setIncludeArchived] = useState(false);

  const [modalOpen, setModalOpen] = useState(false);
  const [editingProject, setEditingProject] = useState<Project | null>(null);
  const [form, setForm] = useState<ProjectFormState>(EMPTY_FORM);
  const [formError, setFormError] = useState<string | null>(null);
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});
  const [isSubmitting, setIsSubmitting] = useState(false);

  const [deleteTarget, setDeleteTarget] = useState<Project | null>(null);
  const [isDeleting, setIsDeleting] = useState(false);

  const loadProjects = useCallback(
    async (signal?: AbortSignal) => {
      try {
        setError(null);
        const items = await listProjects(
          {
            status: statusFilter || undefined,
            include_archived: includeArchived,
          },
          signal,
        );
        setProjects(items);
      } catch (err) {
        if ((err as Error).name !== 'AbortError') {
          setError((err as Error).message || 'Failed to load projects.');
        }
      } finally {
        if (!signal?.aborted) {
          setIsLoading(false);
        }
      }
    },
    [statusFilter, includeArchived],
  );

  useEffect(() => {
    const controller = new AbortController();
    loadProjects(controller.signal);
    return () => controller.abort();
  }, [loadProjects, versions.projects]);

  const openCreateModal = () => {
    setEditingProject(null);
    setForm(EMPTY_FORM);
    setFormError(null);
    setFieldErrors({});
    setModalOpen(true);
  };

  const openEditModal = (project: Project) => {
    setEditingProject(project);
    setForm({
      name: project.name,
      description: project.description ?? '',
      status: project.status,
      deadline: project.deadline ?? '',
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

    try {
      if (editingProject) {
        await updateProject(editingProject.id, {
          name: form.name,
          description: form.description || null,
          status: form.status,
          deadline: form.deadline || null,
        });
      } else {
        await createProject({
          name: form.name,
          description: form.description || null,
          status: form.status,
          deadline: form.deadline || null,
        });
      }
      setModalOpen(false);
      invalidate('projects');
    } catch (err) {
      if (err instanceof ApiError) {
        setFormError(err.message);
        setFieldErrors(err.fieldErrors);
      } else {
        setFormError('Unexpected error saving project.');
      }
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleToggleArchive = async (project: Project) => {
    setError(null);
    try {
      if (project.archived_at) {
        await unarchiveProject(project.id);
      } else {
        await archiveProject(project.id);
      }
      invalidate('projects');
    } catch (err) {
      setError((err as Error).message || 'Could not update archive state.');
    }
  };

  const handleDelete = async () => {
    if (!deleteTarget) return;
    setIsDeleting(true);
    setError(null);
    try {
      await deleteProject(deleteTarget.id);
      setDeleteTarget(null);
      invalidate('projects', 'tasks', 'learning');
    } catch (err) {
      setError((err as Error).message || 'Could not delete project.');
    } finally {
      setIsDeleting(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold text-slate-900">Projects</h1>
          <p className="text-xs text-slate-500">
            Track milestones, deadlines, workflow status, and archive state independently.
          </p>
        </div>
        <button
          type="button"
          onClick={openCreateModal}
          className="rounded-lg bg-slate-900 px-3.5 py-2 text-xs font-medium text-white hover:bg-slate-800"
        >
          + New Project
        </button>
      </div>

      {error ? <ErrorBanner message={error} onDismiss={() => setError(null)} /> : null}

      <section
        aria-label="Project filters"
        className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-slate-200 bg-white p-4 shadow-xs"
      >
        <div className="flex flex-wrap items-center gap-3">
          <label htmlFor="project-status-filter" className="text-xs font-medium text-slate-600">
            Status
          </label>
          <select
            id="project-status-filter"
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value as ProjectStatus | '')}
            className="rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-sm"
          >
            <option value="">All statuses</option>
            {PROJECT_STATUSES.map((st) => (
              <option key={st} value={st}>
                {st.charAt(0).toUpperCase() + st.slice(1)}
              </option>
            ))}
          </select>
        </div>

        <label className="inline-flex cursor-pointer items-center gap-2 text-sm text-slate-700">
          <input
            type="checkbox"
            checked={includeArchived}
            onChange={(e) => setIncludeArchived(e.target.checked)}
            className="h-4 w-4 rounded border-slate-300"
          />
          Show archived projects
        </label>
      </section>

      {isLoading ? (
        <div className="h-48 animate-pulse rounded-xl border border-slate-200 bg-white" />
      ) : projects.length === 0 ? (
        <EmptyState
          title={statusFilter ? 'No matching projects' : 'No projects yet'}
          description={
            statusFilter
              ? 'Try clearing the status filter or including archived projects.'
              : 'Create a project to organize related tasks and learning sessions.'
          }
          action={
            <button
              type="button"
              onClick={openCreateModal}
              className="rounded-lg bg-slate-900 px-3 py-1.5 text-xs font-medium text-white hover:bg-slate-800"
            >
              + New Project
            </button>
          }
        />
      ) : (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          {projects.map((project) => (
            <article
              key={project.id}
              className={`flex flex-col justify-between rounded-xl border bg-white p-5 shadow-xs ${
                project.archived_at ? 'border-slate-200 bg-slate-50/70' : 'border-slate-200'
              }`}
            >
              <div className="space-y-2">
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <h2 className="text-base font-semibold text-slate-900">{project.name}</h2>
                  <div className="flex items-center gap-1.5">
                    <Badge tone={STATUS_TONE[project.status]}>{project.status}</Badge>
                    {project.archived_at ? <Badge tone="slate">archived</Badge> : null}
                  </div>
                </div>
                {project.description ? (
                  <p className="text-sm text-slate-600">{project.description}</p>
                ) : (
                  <p className="text-xs italic text-slate-400">No description</p>
                )}
                {project.deadline ? (
                  <p className="text-xs text-slate-500">
                    Deadline: {formatLocalDate(project.deadline)}
                  </p>
                ) : null}
              </div>

              <div className="mt-4 flex flex-wrap justify-end gap-2 border-t border-slate-100 pt-3">
                <button
                  type="button"
                  onClick={() => openEditModal(project)}
                  className="rounded-md border border-slate-300 px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-50"
                >
                  Edit
                </button>
                <button
                  type="button"
                  onClick={() => handleToggleArchive(project)}
                  className="rounded-md border border-slate-300 px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-50"
                >
                  {project.archived_at ? 'Unarchive' : 'Archive'}
                </button>
                <button
                  type="button"
                  onClick={() => setDeleteTarget(project)}
                  className="rounded-md border border-rose-200 px-2.5 py-1 text-xs font-medium text-rose-700 hover:bg-rose-50"
                >
                  Delete
                </button>
              </div>
            </article>
          ))}
        </div>
      )}

      <Modal
        open={modalOpen}
        title={editingProject ? 'Edit Project' : 'New Project'}
        onClose={() => setModalOpen(false)}
      >
        <form onSubmit={handleSubmit} className="space-y-4">
          {formError ? <ErrorBanner message={formError} /> : null}

          <FormField id="project-name" label="Name" error={fieldErrors.name}>
            <input
              id="project-name"
              type="text"
              required
              maxLength={150}
              value={form.name}
              onChange={(e) => setForm((f) => ({ ...f, name: e.target.value }))}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              placeholder="e.g. Build LifeOS v1"
            />
          </FormField>

          <FormField id="project-description" label="Description" error={fieldErrors.description}>
            <textarea
              id="project-description"
              rows={3}
              value={form.description}
              onChange={(e) => setForm((f) => ({ ...f, description: e.target.value }))}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              placeholder="Project goals and scope"
            />
          </FormField>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            <FormField id="project-status" label="Status" error={fieldErrors.status}>
              <select
                id="project-status"
                value={form.status}
                onChange={(e) =>
                  setForm((f) => ({ ...f, status: e.target.value as ProjectStatus }))
                }
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
              >
                {PROJECT_STATUSES.map((st) => (
                  <option key={st} value={st}>
                    {st.charAt(0).toUpperCase() + st.slice(1)}
                  </option>
                ))}
              </select>
            </FormField>

            <FormField id="project-deadline" label="Deadline" error={fieldErrors.deadline}>
              <input
                id="project-deadline"
                type="date"
                value={form.deadline}
                onChange={(e) => setForm((f) => ({ ...f, deadline: e.target.value }))}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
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
              {isSubmitting ? 'Saving…' : editingProject ? 'Save Changes' : 'Create Project'}
            </button>
          </div>
        </form>
      </Modal>

      <ConfirmDialog
        open={deleteTarget !== null}
        title="Delete Project"
        message={`Delete "${deleteTarget?.name ?? ''}"? Linked tasks and learning sessions will be kept as unassigned.`}
        confirmLabel="Delete Project"
        isBusy={isDeleting}
        onConfirm={handleDelete}
        onCancel={() => setDeleteTarget(null)}
      />
    </div>
  );
}
