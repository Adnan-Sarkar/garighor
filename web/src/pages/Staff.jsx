import { useState } from 'react';
import Icon from '../components/Icon.jsx';
import { Alert, Card, Empty, Field } from '../components/ui.jsx';
import { api } from '../lib/api.js';
import { initials } from '../lib/format.js';
import { usePoll } from '../lib/usePoll.js';

const loadStaff = () => api.users();

function AddCaretaker({ onAdded }) {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [message, setMessage] = useState({ kind: 'success', text: '' });
  const [busy, setBusy] = useState(false);

  async function submit(event) {
    event.preventDefault();
    setBusy(true);
    try {
      const user = await api.addUser({ username: username.trim(), password });
      setMessage({ kind: 'success', text: `${user.username} can now sign in at the gate.` });
      setUsername('');
      setPassword('');
      onAdded();
    } catch (err) {
      setMessage({ kind: 'error', text: err.message });
    } finally {
      setBusy(false);
    }
  }

  return (
    <Card title="Add caretaker" subtitle="Gate staff sign in with this account">
      <form className="form" onSubmit={submit}>
        <Field label="Username" hint="3-32 characters: a-z, 0-9, dot, dash or underscore">
          <input
            name="new-username"
            value={username}
            onChange={(e) => setUsername(e.target.value.toLowerCase())}
            pattern="[a-z0-9._\-]{3,32}"
            minLength={3}
            maxLength={32}
            autoComplete="off"
            required
          />
        </Field>
        <Field label="Password" hint="8-128 characters">
          <input
            name="new-password"
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            minLength={8}
            maxLength={128}
            autoComplete="new-password"
            required
          />
        </Field>
        <button type="submit" className="button button-primary" disabled={busy}>
          <Icon name="plus" size={16} />
          {busy ? 'Adding…' : 'Add caretaker'}
        </button>
        <Alert kind={message.kind}>{message.text}</Alert>
      </form>
    </Card>
  );
}

export default function Staff() {
  const { data, error, loading, refresh } = usePoll(loadStaff);
  const [busyId, setBusyId] = useState(null);
  const [actionError, setActionError] = useState('');
  const caretakers = Array.isArray(data) ? data : [];
  const activeCount = caretakers.filter((u) => u.active !== false).length;

  async function deactivate(user) {
    setBusyId(user.id);
    setActionError('');
    try {
      await api.deactivateUser(user.id);
      refresh();
    } catch (err) {
      setActionError(err.message);
    } finally {
      setBusyId(null);
    }
  }

  return (
    <div className="grid narrow-wide">
      <AddCaretaker onAdded={refresh} />
      <Card title="Caretakers" subtitle={`${activeCount} active ${activeCount === 1 ? 'account' : 'accounts'}`}>
        <Alert>{error || actionError}</Alert>
        {loading && !data ? (
          <p className="muted">Loading…</p>
        ) : caretakers.length ? (
          <ul className="people">
            {caretakers.map((user) => {
              const active = user.active !== false;
              return (
                <li key={user.id}>
                  <span className="avatar">{initials(user.username)}</span>
                  <div>
                    <strong>{user.username}</strong>
                    <span className="muted">Caretaker</span>
                  </div>
                  <span className={active ? 'badge badge-green' : 'badge badge-gray'}>{active ? 'Active' : 'Disabled'}</span>
                  {active && (
                    <button
                      type="button"
                      className="button button-small button-danger"
                      onClick={() => deactivate(user)}
                      disabled={busyId === user.id}
                    >
                      Deactivate
                    </button>
                  )}
                </li>
              );
            })}
          </ul>
        ) : (
          <Empty>No caretakers yet. Add the first one on the left.</Empty>
        )}
      </Card>
    </div>
  );
}
