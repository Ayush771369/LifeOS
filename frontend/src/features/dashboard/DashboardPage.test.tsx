import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';

import { DataSyncProvider } from '../../context/DataSyncContext';
import { ProjectsProvider } from '../../context/ProjectsContext';
import { DashboardPage } from './DashboardPage';

const MOCK_DASHBOARD = {
  local_date: '2026-12-08',
  tz: 'Asia/Kolkata',
  todays_tasks: [
    {
      id: 10,
      title: 'Review LifeOS PR',
      description: null,
      status: 'todo',
      priority: 'high',
      due_date: '2026-12-08',
      completed_at: null,
      project_id: 1,
      created_at: '2026-12-08T05:00:00Z',
      updated_at: '2026-12-08T05:00:00Z',
    },
  ],
  overdue_tasks: [],
  completed_today_tasks: [],
  completed_today_count: 0,
  total_completed_count: 2,
  active_projects: [
    {
      id: 1,
      name: 'LifeOS',
      description: null,
      status: 'active',
      deadline: '2026-12-31',
      archived_at: null,
      created_at: '2026-12-01T00:00:00Z',
      updated_at: '2026-12-01T00:00:00Z',
    },
  ],
  active_projects_count: 1,
  total_learning_minutes: 90,
  total_learning_hours: 1.5,
  today_learning_minutes: 45,
};

describe('DashboardPage', () => {
  afterEach(() => {
    cleanup();
    vi.restoreAllMocks();
  });

  it('renders dashboard metrics and rolls back optimistic task completion on API failure', async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = String(input);
      if (url.includes('/projects')) {
        return new Response(JSON.stringify(MOCK_DASHBOARD.active_projects), {
          status: 200,
          headers: { 'Content-Type': 'application/json' },
        });
      }
      if (url.includes('/dashboard')) {
        return new Response(JSON.stringify(MOCK_DASHBOARD), {
          status: 200,
          headers: { 'Content-Type': 'application/json' },
        });
      }
      if (url.includes('/tasks/10') && init?.method === 'PATCH') {
        return new Response(JSON.stringify({ detail: 'Server error' }), {
          status: 500,
          headers: { 'Content-Type': 'application/json' },
        });
      }
      return new Response('{}', { status: 404 });
    });

    vi.stubGlobal('fetch', fetchMock);

    render(
      <DataSyncProvider>
        <ProjectsProvider>
          <DashboardPage onNavigate={() => {}} />
        </ProjectsProvider>
      </DataSyncProvider>,
    );

    await waitFor(() => {
      expect(screen.getByText('Review LifeOS PR')).toBeTruthy();
    });
    expect(screen.getByText('1.5h')).toBeTruthy();

    fireEvent.click(screen.getByRole('button', { name: 'Mark done' }));

    await waitFor(() => {
      expect(screen.getByRole('alert').textContent).toContain('Server error');
    });
    // Optimistic removal should roll back after PATCH 500
    expect(screen.getByText('Review LifeOS PR')).toBeTruthy();
  });
});
