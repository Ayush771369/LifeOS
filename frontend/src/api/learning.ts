import { apiRequest, buildQuery, cleanNullableFields } from './client';
import type {
  LearningSession,
  LearningSessionCreate,
  LearningSessionUpdate,
  LearningSummary,
} from './types';

export interface ListLearningParams {
  topic?: string;
  project_id?: number;
  unassigned?: boolean;
  from_date?: string;
  to_date?: string;
}

export function listLearningSessions(
  params: ListLearningParams = {},
  signal?: AbortSignal,
): Promise<LearningSession[]> {
  const query = buildQuery({ ...params });
  return apiRequest<LearningSession[]>(`/learning-sessions${query}`, { signal });
}

export function getLearningSummary(
  params: ListLearningParams = {},
  signal?: AbortSignal,
): Promise<LearningSummary> {
  const query = buildQuery({ ...params });
  return apiRequest<LearningSummary>(`/learning-sessions/summary${query}`, { signal });
}

export function createLearningSession(
  payload: LearningSessionCreate,
  tz?: string,
): Promise<LearningSession> {
  const query = buildQuery({ tz });
  return apiRequest<LearningSession>(`/learning-sessions${query}`, {
    method: 'POST',
    body: JSON.stringify(cleanNullableFields(payload, ['notes', 'session_date'])),
  });
}

export function updateLearningSession(
  id: number,
  payload: LearningSessionUpdate,
): Promise<LearningSession> {
  return apiRequest<LearningSession>(`/learning-sessions/${id}`, {
    method: 'PATCH',
    body: JSON.stringify(cleanNullableFields(payload, ['notes'])),
  });
}

export function deleteLearningSession(id: number): Promise<void> {
  return apiRequest<void>(`/learning-sessions/${id}`, { method: 'DELETE' });
}
