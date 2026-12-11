import { apiRequest, buildQuery, cleanNullableFields } from './client';
import type {
  Task,
  TaskCreate,
  TaskDueFilter,
  TaskPriority,
  TaskStatus,
  TaskUpdate,
} from './types';

export interface ListTasksParams {
  status?: TaskStatus;
  priority?: TaskPriority;
  project_id?: number;
  unassigned?: boolean;
  due?: TaskDueFilter;
  local_date?: string;
  tz?: string;
}

export function listTasks(
  params: ListTasksParams = {},
  signal?: AbortSignal,
): Promise<Task[]> {
  const query = buildQuery({ ...params });
  return apiRequest<Task[]>(`/tasks${query}`, { signal });
}

export function createTask(payload: TaskCreate): Promise<Task> {
  return apiRequest<Task>('/tasks', {
    method: 'POST',
    body: JSON.stringify(cleanNullableFields(payload, ['description', 'due_date'])),
  });
}

export function updateTask(id: number, payload: TaskUpdate): Promise<Task> {
  return apiRequest<Task>(`/tasks/${id}`, {
    method: 'PATCH',
    body: JSON.stringify(cleanNullableFields(payload, ['description', 'due_date'])),
  });
}

export function deleteTask(id: number): Promise<void> {
  return apiRequest<void>(`/tasks/${id}`, { method: 'DELETE' });
}
