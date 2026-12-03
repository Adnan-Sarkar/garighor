import { fireEvent, render, screen } from '@testing-library/react';
import { describe, expect, test } from 'vitest';
import App from './App';
import { fakeApi, fakeToken, signIn } from './test/fakeApi.js';

function login(username, password) {
  fireEvent.change(screen.getByLabelText('Username'), { target: { value: username } });
  fireEvent.change(screen.getByLabelText('Password'), { target: { value: password } });
  fireEvent.click(screen.getByRole('button', { name: 'Sign in' }));
}

describe('App', () => {
  test('shows the sign-in form when nobody is signed in', () => {
    fakeApi();
    render(<App />);
    expect(screen.getByRole('heading', { name: 'Sign in' })).toBeInTheDocument();
  });

  test('owner signs in and lands on the dashboard', async () => {
    const fetchMock = fakeApi();
    render(<App />);
    login('owner', 'secret');
    expect(await screen.findByText('Cars parked now')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Staff' })).toBeInTheDocument();
    const [, options] = fetchMock.mock.calls[0];
    expect(JSON.parse(options.body)).toEqual({ username: 'owner', password: 'secret' });
    expect(JSON.parse(sessionStorage.getItem('garighor.session')).user.role).toBe('owner');
  });

  test('caretaker only sees the gate', async () => {
    fakeApi({
      'POST /api/v1/auth/login': [200, { token: fakeToken('caretaker'), user: { id: 2, username: 'gate1', role: 'caretaker' } }],
    });
    render(<App />);
    login('gate1', 'secret');
    expect(await screen.findByText('Cars inside')).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Dashboard' })).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Settings' })).not.toBeInTheDocument();
  });

  test('wrong password shows a clear message', async () => {
    fakeApi({ 'POST /api/v1/auth/login': [401, { error: 'Invalid username or password' }] });
    render(<App />);
    login('owner', 'nope');
    expect(await screen.findByRole('alert')).toHaveTextContent('Wrong username or password.');
  });

  test('an expired token is not reused', () => {
    fakeApi();
    sessionStorage.setItem(
      'garighor.session',
      JSON.stringify({ token: fakeToken('owner', -60), user: { username: 'owner', role: 'owner' } }),
    );
    render(<App />);
    expect(screen.getByRole('heading', { name: 'Sign in' })).toBeInTheDocument();
    expect(sessionStorage.getItem('garighor.session')).toBeNull();
  });

  test('a rejected token sends the user back to sign in', async () => {
    signIn('caretaker');
    fakeApi({ 'GET /api/v1/spaces': [401, { error: 'Invalid or expired token' }] });
    render(<App />);
    expect(await screen.findByRole('heading', { name: 'Sign in' })).toBeInTheDocument();
  });

  test('sign out clears the session', async () => {
    signIn('caretaker');
    fakeApi();
    render(<App />);
    fireEvent.click(await screen.findByRole('button', { name: 'Sign out' }));
    expect(screen.getByRole('heading', { name: 'Sign in' })).toBeInTheDocument();
    expect(sessionStorage.getItem('garighor.session')).toBeNull();
  });
});
