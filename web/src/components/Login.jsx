import { useState } from 'react';
import { api } from '../lib/api.js';
import Icon from './Icon.jsx';
import { Alert, Field } from './ui.jsx';

export default function Login({ onLogin }) {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  async function submit(event) {
    event.preventDefault();
    setBusy(true);
    setError('');
    try {
      const result = await api.login(username.trim(), password);
      onLogin({ token: result.token, user: result.user });
    } catch (err) {
      setError(err.status === 401 ? 'Wrong username or password.' : err.message);
      setBusy(false);
    }
  }

  return (
    <main className="login">
      <section className="login-brand" aria-hidden="true">
        <div className="brand brand-large">
          <span className="brand-mark">G</span>
          <span>GariGhor</span>
        </div>
        <h1>Parking, without the paperwork.</h1>
        <p>Check cars in and out at the gate, collect the right fee and see the whole day at a glance.</p>
        <div className="lot-preview">
          {Array.from({ length: 12 }, (_, i) => (
            <span key={i} className={i % 3 === 0 ? 'slot slot-free' : 'slot'} />
          ))}
        </div>
      </section>

      <section className="login-panel">
        <form className="login-form" onSubmit={submit}>
          <h2>Sign in</h2>
          <p className="muted">Use your staff account to continue.</p>
          <Alert>{error}</Alert>
          <Field label="Username">
            <input
              name="username"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              autoComplete="username"
              maxLength={50}
              required
              autoFocus
            />
          </Field>
          <Field label="Password">
            <div className="input-group">
              <input
                name="password"
                type={showPassword ? 'text' : 'password'}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                autoComplete="current-password"
                maxLength={128}
                required
              />
              <button
                type="button"
                className="icon-button"
                onClick={() => setShowPassword((value) => !value)}
                aria-label={showPassword ? 'Hide password' : 'Show password'}
              >
                <Icon name={showPassword ? 'eyeOff' : 'eye'} />
              </button>
            </div>
          </Field>
          <button type="submit" className="button button-primary button-block" disabled={busy}>
            {busy ? 'Signing in…' : 'Sign in'}
          </button>
        </form>
      </section>
    </main>
  );
}
