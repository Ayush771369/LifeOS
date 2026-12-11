import { apiRequest, buildQuery, cleanNullableFields } from './client';
import type { Project, ProjectCreate, ProjectStatus, ProjectUpdate } from './types';

export function listProjects(
  params: { status?: ProjectStatus; include_archived?: boolean } = {},
  signal?: AbortSignal,
): Promise<Project[]> {
  const query = buildQuery(params);
  return apiRequest<Project[]>(`/projects${query}`, { signal });
}

export function createProject(payload: ProjectCreate): Promise<Project> {
  return apiRequest<Project>('/projects', {
    method: 'POST',
    body: JSON.stringify(cleanNullableFields(payload, ['description', 'deadline'])),
  });
}

export function updateProject(id: number, payload: ProjectUpdate): Promise<Project> {
  return apiRequest<Project>(`/projects/${id}`, {
    method: 'PATCH',
    body: JSON.stringify(cleanNullableFields(payload, ['description', 'deadline'])),
  });
}

export function archiveProject(id: number): Promise<Project> {
  return apiRequest<Project>(`/projects/${id}/archive`, { method: 'POST' });
}

export function unarchiveProject(id: number): Promise<Project> {
  return apiRequest<Project>(`/projects/${id}/unarchive`, { method: 'POST' });
}

export function deleteProject(id: number): Promise<void> {
  return apiRequest<void>(`/projects/${id}`, { method: 'DELETE' });
}
