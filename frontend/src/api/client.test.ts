import { afterEach, describe, expect, it, vi } from 'vitest';

import { ApiError, apiRequest, buildQuery, cleanNullableFields } from './client';

describe('API client utilities', () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('builds query strings skipping empty, null, and undefined values', () => {
    expect(
      buildQuery({
        status: 'todo',
        priority: '',
        project_id: null,
        due: undefined,
        include_archived: false,
      }),
    ).toBe('?status=todo&include_archived=false');
  });

  it('normalizes empty strings to null for nullable fields', () => {
    expect(
      cleanNullableFields(
        { title: 'Task', description: '', due_date: '' },
        ['description', 'due_date'],
      ),
    ).toEqual({
      title: 'Task',
      description: null,
      due_date: null,
    });
  });

  it('returns undefined on 204 No Content', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(new Response(null, { status: 204 })),
    );

    const result = await apiRequest<void>('/tasks/1', { method: 'DELETE' });
    expect(result).toBeUndefined();
  });

  it('maps FastAPI 422 validation errors into ApiError.fieldErrors', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(
        new Response(
          JSON.stringify({
            detail: [{ loc: ['body', 'duration_minutes'], msg: 'Input should be greater than 0' }],
          }),
          { status: 422, headers: { 'Content-Type': 'application/json' } },
        ),
      ),
    );

    await expect(apiRequest('/learning-sessions', { method: 'POST' })).rejects.toMatchObject({
      name: 'ApiError',
      status: 422,
      code: 'validation_error',
      fieldErrors: { duration_minutes: 'Input should be greater than 0' },
    });
  });

  it('maps FastAPI string detail errors into ApiError', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(
        new Response(
          JSON.stringify({ detail: 'Project 99 not found.', code: 'not_found' }),
          { status: 404, headers: { 'Content-Type': 'application/json' } },
        ),
      ),
    );

    try {
      await apiRequest('/projects/99');
      expect.unreachable('Expected ApiError');
    } catch (err) {
      expect(err).toBeInstanceOf(ApiError);
      const apiErr = err as ApiError;
      expect(apiErr.status).toBe(404);
      expect(apiErr.code).toBe('not_found');
      expect(apiErr.message).toBe('Project 99 not found.');
    }
  });
});
