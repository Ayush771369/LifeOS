import { describe, expect, it } from 'vitest';

import {
  formatDurationMinutes,
  getLocalTodayISO,
  parseLocalDate,
} from './date';

describe('date utilities', () => {
  it('formats local calendar date without shifting across UTC midnight', () => {
    // 2026-12-08 00:30 IST (+05:30) is 2026-12-07 19:00 UTC.
    // Constructing local components directly guarantees 2026-12-08 regardless of host TZ.
    const localMorning = new Date(2026, 11, 8, 0, 30, 0);
    expect(getLocalTodayISO(localMorning)).toBe('2026-12-08');
  });

  it('parses YYYY-MM-DD as local calendar date', () => {
    const parsed = parseLocalDate('2026-12-08');
    expect(parsed.getFullYear()).toBe(2026);
    expect(parsed.getMonth()).toBe(11);
    expect(parsed.getDate()).toBe(8);
  });

  it('formats learning duration minutes cleanly', () => {
    expect(formatDurationMinutes(0)).toBe('0m');
    expect(formatDurationMinutes(45)).toBe('45m');
    expect(formatDurationMinutes(120)).toBe('2h');
    expect(formatDurationMinutes(135)).toBe('2h 15m');
  });
});
