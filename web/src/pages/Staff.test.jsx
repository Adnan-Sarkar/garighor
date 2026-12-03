import { fireEvent, render, screen, within } from '@testing-library/react';
import { describe, expect, test } from 'vitest';
import { fakeApi, signIn } from '../test/fakeApi.js';
import Staff from './Staff';

describe('Staff', () => {
  test('lists caretakers and adds a new one', async () => {
    signIn('owner');
    const fetchMock = fakeApi({
      'POST /api/v1/users': [201, { id: 3, username: 'gate2', role: 'caretaker', active: true }],
    });
    render(<Staff />);
    expect(await screen.findByText('gate1')).toBeInTheDocument();
    fireEvent.change(screen.getByLabelText(/^Username/), { target: { value: 'Gate2' } });
    fireEvent.change(screen.getByLabelText(/^Password/), { target: { value: 'long-password' } });
    fireEvent.click(screen.getByRole('button', { name: 'Add caretaker' }));
    expect(await screen.findByText('gate2 can now sign in at the gate.')).toBeInTheDocument();
    const call = fetchMock.mock.calls.find(([url, options]) => url === '/api/v1/users' && options.method === 'POST');
    expect(JSON.parse(call[1].body)).toEqual({ username: 'gate2', password: 'long-password' });
  });

  test('deactivates a caretaker', async () => {
    signIn('owner');
    const fetchMock = fakeApi({
      'POST /api/v1/users/2/deactivate': [200, { id: 2, username: 'gate1', role: 'caretaker', active: false }],
    });
    render(<Staff />);
    const row = (await screen.findByText('gate1')).closest('li');
    fireEvent.click(within(row).getByRole('button', { name: 'Deactivate' }));
    await screen.findByText('gate1');
    expect(fetchMock.mock.calls.some(([url]) => url === '/api/v1/users/2/deactivate')).toBe(true);
  });
});
