import { describe, expect, test } from 'vitest';
import { fakeToken } from '../test/fakeApi.js';
import { cars, duration, isoDate, lastDays, money, monthsOfYear, perHour, stayGroups } from './format.js';
import { tokenExpired } from './session.js';

describe('format', () => {
  test('money and duration', () => {
    expect(money(1250, 'BDT')).toBe('1,250 BDT');
    expect(duration(45)).toBe('45 min');
    expect(duration(60)).toBe('1 h');
    expect(duration(135)).toBe('2 h 15 min');
    expect(cars(1)).toBe('1 car');
    expect(cars(1200)).toBe('1,200 cars');
  });

  test('last seven days end today', () => {
    const days = lastDays(7, new Date(2026, 11, 3));
    expect(days.map(isoDate)).toEqual([
      '2026-11-27', '2026-11-28', '2026-11-29', '2026-11-30', '2026-12-01', '2026-12-02', '2026-12-03',
    ]);
  });

  test('check-ins are counted per hour for today only', () => {
    const day = new Date(2026, 11, 3);
    const items = [
      { entered_at: new Date(2026, 11, 3, 9, 5).toISOString() },
      { entered_at: new Date(2026, 11, 3, 9, 50).toISOString() },
      { entered_at: new Date(2026, 11, 2, 9, 0).toISOString() },
    ];
    const hours = perHour(items, 'entered_at', () => 1, day);
    expect(hours[9]).toEqual({ label: '09:00', value: 2 });
    expect(hours.reduce((sum, h) => sum + h.value, 0)).toBe(2);
  });

  test('stays are grouped by length', () => {
    const groups = stayGroups([{ minutes: 10 }, { minutes: 45 }, { minutes: 90 }, { minutes: 300 }]);
    expect(groups.map((g) => g.value)).toEqual([1, 1, 1, 0, 1]);
  });
});

test('revenue is added up per month of the year', () => {
  const months = monthsOfYear(
    [
      { date: '2026-01-05', revenue: 100 },
      { date: '2026-01-20', revenue: 50 },
      { date: '2026-12-03', revenue: 80 },
      { date: '2025-12-31', revenue: 999 },
    ],
    2026,
  );
  expect(months[0]).toEqual({ label: 'Jan', value: 150 });
  expect(months[11].value).toBe(80);
});

describe('session', () => {
  test('token expiry is read from the token', () => {
    expect(tokenExpired(fakeToken('owner', 60))).toBe(false);
    expect(tokenExpired(fakeToken('owner', -60))).toBe(true);
    expect(tokenExpired('not-a-token')).toBe(true);
  });
});
