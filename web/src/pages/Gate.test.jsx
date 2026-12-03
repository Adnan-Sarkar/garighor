import { fireEvent, render, screen, within } from '@testing-library/react';
import { describe, expect, test } from 'vitest';
import { fakeApi, sample, signIn } from '../test/fakeApi.js';
import Gate from './Gate';

describe('Gate', () => {
  test('shows free spaces and the cars inside', async () => {
    signIn('caretaker');
    fakeApi();
    render(<Gate />);
    expect(await screen.findByText('DHA 11-7010')).toBeInTheDocument();
    expect(screen.getByText('2 parked · 4% full')).toBeInTheDocument();
  });

  test('check-in sends plate and email', async () => {
    signIn('caretaker');
    const fetchMock = fakeApi({ 'POST /api/v1/sessions/check-in': [201, sample.visit] });
    render(<Gate />);
    const form = screen.getByRole('heading', { name: 'Check in' }).closest('section');
    fireEvent.change(within(form).getByLabelText('Number plate'), { target: { value: 'dha 11-7010' } });
    fireEvent.change(within(form).getByLabelText(/Driver email/), { target: { value: 'driver@example.com' } });
    fireEvent.click(within(form).getByRole('button', { name: 'Check in' }));
    expect(await within(form).findByRole('status')).toHaveTextContent('DHA 11-7010 checked in');
    const call = fetchMock.mock.calls.find(([url]) => url === '/api/v1/sessions/check-in');
    expect(JSON.parse(call[1].body)).toEqual({ plate: 'DHA 11-7010', email: 'driver@example.com' });
  });

  test('check-out shows the fee to collect', async () => {
    signIn('caretaker');
    fakeApi({
      'POST /api/v1/sessions/check-out': [200, { ...sample.visit, fee: 50, minutes: 75, currency: 'BDT' }],
    });
    render(<Gate />);
    await screen.findByText('DHA 11-7010');
    const form = screen.getByRole('heading', { name: 'Check out' }).closest('section');
    fireEvent.change(within(form).getByLabelText('Number plate'), { target: { value: 'DHA 11-7010' } });
    fireEvent.click(within(form).getByRole('button', { name: 'Check out' }));
    expect(await within(form).findByText('50 BDT')).toBeInTheDocument();
    expect(within(form).getByText(/1 h 15 min/)).toBeInTheDocument();
    expect(within(form).getByText(/emailed to driver@example.com/)).toBeInTheDocument();
  });

  test('shows the error from the server', async () => {
    signIn('caretaker');
    fakeApi({ 'POST /api/v1/sessions/check-in': [409, { error: 'Parking is full' }] });
    render(<Gate />);
    const form = screen.getByRole('heading', { name: 'Check in' }).closest('section');
    fireEvent.change(within(form).getByLabelText('Number plate'), { target: { value: 'DHA 1' } });
    fireEvent.click(within(form).getByRole('button', { name: 'Check in' }));
    expect(await within(form).findByRole('alert')).toHaveTextContent('Parking is full');
  });

  test('the row button fills the check-out plate', async () => {
    signIn('caretaker');
    fakeApi();
    render(<Gate />);
    const row = (await screen.findByText('DHA 11-7010')).closest('tr');
    fireEvent.click(within(row).getByRole('button', { name: 'Check out' }));
    const form = screen.getByRole('heading', { name: 'Check out' }).closest('section');
    expect(within(form).getByLabelText('Number plate')).toHaveValue('DHA 11-7010');
  });
});
