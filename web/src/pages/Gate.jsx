import { useRef, useState } from 'react';
import Icon from '../components/Icon.jsx';
import { Alert, Card, Empty, Field } from '../components/ui.jsx';
import { api } from '../lib/api.js';
import { cars, clock, duration, minutesSince, money } from '../lib/format.js';
import { usePoll } from '../lib/usePoll.js';

async function loadGate() {
  const [spaces, open] = await Promise.all([api.spaces(), api.sessions('open', 500)]);
  return { spaces, inside: open.items };
}

const cleanPlate = (value) => value.toUpperCase().replace(/[^A-Z0-9 -]/g, '').slice(0, 20);

function CheckIn({ onDone }) {
  const [plate, setPlate] = useState('');
  const [email, setEmail] = useState('');
  const [message, setMessage] = useState({ kind: 'success', text: '' });
  const [busy, setBusy] = useState(false);

  async function submit(event) {
    event.preventDefault();
    setBusy(true);
    try {
      const visit = await api.checkIn(plate.trim(), email.trim());
      setMessage({ kind: 'success', text: `${visit.plate} checked in at ${clock(visit.entered_at)}.` });
      setPlate('');
      setEmail('');
      onDone();
    } catch (err) {
      setMessage({ kind: 'error', text: err.message });
    } finally {
      setBusy(false);
    }
  }

  return (
    <Card title="Check in" subtitle="Car arriving at the gate">
      <form className="form" onSubmit={submit}>
        <Field label="Number plate">
          <input
            name="checkin-plate"
            className="input-plate"
            value={plate}
            onChange={(e) => setPlate(cleanPlate(e.target.value))}
            placeholder="DHA 11-1234"
            autoComplete="off"
            minLength={2}
            required
          />
        </Field>
        <Field label="Driver email" hint="Optional. The receipt is emailed after check-out.">
          <input
            name="checkin-email"
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="driver@example.com"
            autoComplete="off"
            maxLength={254}
          />
        </Field>
        <button type="submit" className="button button-primary" disabled={busy}>
          <Icon name="login" size={16} />
          {busy ? 'Checking in…' : 'Check in'}
        </button>
        <Alert kind={message.kind}>{message.text}</Alert>
      </form>
    </Card>
  );
}

function CheckOut({ plate, setPlate, inputRef, onDone }) {
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  async function submit(event) {
    event.preventDefault();
    setBusy(true);
    setError('');
    try {
      const visit = await api.checkOut(plate.trim());
      setResult(visit);
      setPlate('');
      onDone();
    } catch (err) {
      setResult(null);
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <Card title="Check out" subtitle="Car leaving the gate">
      <form className="form" onSubmit={submit}>
        <Field label="Number plate">
          <input
            name="checkout-plate"
            ref={inputRef}
            className="input-plate"
            value={plate}
            onChange={(e) => setPlate(cleanPlate(e.target.value))}
            placeholder="DHA 11-1234"
            autoComplete="off"
            minLength={2}
            required
          />
        </Field>
        <button type="submit" className="button button-outline" disabled={busy}>
          <Icon name="exit" size={16} />
          {busy ? 'Checking out…' : 'Check out'}
        </button>
        <Alert>{error}</Alert>
      </form>
      {result && (
        <div className="receipt" role="status">
          <p className="muted">Collect in cash</p>
          <p className="receipt-amount">{money(result.fee, result.currency)}</p>
          <p>
            <strong>{result.plate}</strong> · parked {duration(result.minutes)}
          </p>
          {result.email && (
            <p className="muted receipt-mail">
              <Icon name="mail" size={14} /> Receipt will be emailed to {result.email}
            </p>
          )}
        </div>
      )}
    </Card>
  );
}

export default function Gate() {
  const { data, error, refresh } = usePoll(loadGate, 10000);
  const [checkoutPlate, setCheckoutPlate] = useState('');
  const [search, setSearch] = useState('');
  const checkoutInput = useRef(null);

  const spaces = data?.spaces;
  const percent = spaces?.capacity ? Math.round((spaces.occupied / spaces.capacity) * 100) : 0;
  const inside = (data?.inside ?? []).filter((visit) => visit.plate.includes(search.trim().toUpperCase()));

  function pick(plate) {
    setCheckoutPlate(plate);
    checkoutInput.current?.focus();
  }

  return (
    <div className="stack">
      <Alert>{error}</Alert>
      <div className="grid gate">
        <div className="stack">
          <section className="card occupancy">
            <div>
              <p className="stat-label">Free spaces</p>
              <p className="occupancy-value">
                {spaces ? spaces.free : '–'}
                <span> / {spaces ? spaces.capacity : '–'}</span>
              </p>
            </div>
            <div className="meter" role="meter" aria-label="Occupied" aria-valuemin={0} aria-valuemax={100} aria-valuenow={percent}>
              <span style={{ width: `${percent}%` }} />
            </div>
            <p className="muted">
              {spaces ? `${spaces.occupied} parked · ${percent}% full` : 'Loading…'}
            </p>
          </section>
          <CheckIn onDone={refresh} />
          <CheckOut plate={checkoutPlate} setPlate={setCheckoutPlate} inputRef={checkoutInput} onDone={refresh} />
        </div>

        <Card
          title="Cars inside"
          subtitle={`${cars(data?.inside.length ?? 0)} · updates every 10 seconds`}
          action={
            <div className="search">
              <Icon name="search" size={16} />
              <input
                name="search"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Find plate"
                aria-label="Find plate"
                maxLength={20}
              />
            </div>
          }
        >
          {inside.length ? (
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Plate</th>
                    <th>Since</th>
                    <th>Parked</th>
                    <th aria-label="Actions" />
                  </tr>
                </thead>
                <tbody>
                  {inside.map((visit) => (
                    <tr key={visit.id}>
                      <td className="plate">
                        {visit.plate}
                        {visit.email && (
                          <span className="mail-flag" title="Receipt by email">
                            <Icon name="mail" size={14} />
                          </span>
                        )}
                      </td>
                      <td>{clock(visit.entered_at)}</td>
                      <td>{duration(minutesSince(visit.entered_at))}</td>
                      <td className="num">
                        <button type="button" className="button button-small" onClick={() => pick(visit.plate)}>
                          Check out
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <Empty>{search ? 'No car matches this plate.' : 'No cars inside right now.'}</Empty>
          )}
        </Card>
      </div>
    </div>
  );
}
