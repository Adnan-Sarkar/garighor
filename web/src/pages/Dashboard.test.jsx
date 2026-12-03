import { render, screen } from '@testing-library/react';
import { expect, test } from 'vitest';
import { fakeApi, signIn } from '../test/fakeApi.js';
import Dashboard from './Dashboard';

test('dashboard shows today, month and year with charts', async () => {
  signIn('owner');
  const fetchMock = fakeApi();
  render(<Dashboard />);
  expect(await screen.findByText('Revenue today')).toBeInTheDocument();
  expect(screen.getByText('This month')).toBeInTheDocument();
  expect(screen.getByText('This year')).toBeInTheDocument();
  expect(screen.getByRole('img', { name: 'Revenue for the last 7 days' })).toBeInTheDocument();
  expect(screen.getByRole('img', { name: 'Revenue by month this year' })).toBeInTheDocument();
  expect(screen.getByRole('img', { name: 'occupied: 4%' })).toBeInTheDocument();
  expect(screen.getByText('DHA 11-7010')).toBeInTheDocument();
  const daily = fetchMock.mock.calls.find(([url]) => url.startsWith('/api/v1/invoices/daily'));
  expect(daily[0]).toMatch(/from=\d{4}-\d{2}-\d{2}&to=\d{4}-\d{2}-\d{2}$/);
});
