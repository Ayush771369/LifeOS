import { apiRequest, buildQuery } from './client';
import type { DashboardSummary } from './types';

export function fetchDashboard(
  params: { local_date?: string; tz?: string },
  signal?: AbortSignal,
): Promise<DashboardSummary> {
  const query = buildQuery(params);
  return apiRequest<DashboardSummary>(`/dashboard${query}`, { signal });
}
