import { useState } from 'react';
import { Alert, Card, Field } from '../components/ui.jsx';
import { api } from '../lib/api.js';
import { money } from '../lib/format.js';
import { usePoll } from '../lib/usePoll.js';

async function loadSettings() {
  const [tariff, spaces] = await Promise.all([api.tariff(), api.spaces()]);
  return { tariff, spaces };
}

function TariffForm({ tariff, onSaved }) {
  const [form, setForm] = useState({
    currency: tariff.currency,
    grace_minutes: String(tariff.grace_minutes),
    first_hour_fee: String(tariff.first_hour_fee),
    extra_hour_fee: String(tariff.extra_hour_fee),
  });
  const [message, setMessage] = useState({ kind: 'success', text: '' });
  const [busy, setBusy] = useState(false);
  const set = (key) => (e) => setForm({ ...form, [key]: e.target.value });

  async function submit(event) {
    event.preventDefault();
    setBusy(true);
    try {
      const saved = await api.setTariff({
        currency: form.currency.trim().toUpperCase(),
        grace_minutes: Number(form.grace_minutes),
        first_hour_fee: Number(form.first_hour_fee),
        extra_hour_fee: Number(form.extra_hour_fee),
      });
      setMessage({ kind: 'success', text: 'Tariff saved. New check-outs use it right away.' });
      onSaved(saved);
    } catch (err) {
      setMessage({ kind: 'error', text: err.message });
    } finally {
      setBusy(false);
    }
  }

  const example = Number(form.first_hour_fee) + Number(form.extra_hour_fee) * 2;

  return (
    <Card title="Tariff" subtitle="How the parking fee is calculated">
      <form className="form" onSubmit={submit}>
        <div className="form-row">
          <Field label="Currency">
            <input name="currency" value={form.currency} onChange={set('currency')} maxLength={3} pattern="[A-Za-z]{3}" required />
          </Field>
          <Field label="Free minutes" hint="Short visits under this are free">
            <input name="grace_minutes" type="number" min={0} max={120} value={form.grace_minutes} onChange={set('grace_minutes')} required />
          </Field>
        </div>
        <div className="form-row">
          <Field label="First hour fee">
            <input name="first_hour_fee" type="number" min={0} max={100000} value={form.first_hour_fee} onChange={set('first_hour_fee')} required />
          </Field>
          <Field label="Each extra hour">
            <input name="extra_hour_fee" type="number" min={0} max={100000} value={form.extra_hour_fee} onChange={set('extra_hour_fee')} required />
          </Field>
        </div>
        <p className="muted">
          Example: a 2 h 30 min stay costs {Number.isFinite(example) ? money(example, form.currency.toUpperCase()) : '–'}.
        </p>
        <button type="submit" className="button button-primary" disabled={busy}>
          {busy ? 'Saving…' : 'Save tariff'}
        </button>
        <Alert kind={message.kind}>{message.text}</Alert>
      </form>
    </Card>
  );
}

function CapacityForm({ spaces, onSaved }) {
  const [capacity, setCapacity] = useState(String(spaces.capacity));
  const [message, setMessage] = useState({ kind: 'success', text: '' });
  const [busy, setBusy] = useState(false);

  async function submit(event) {
    event.preventDefault();
    setBusy(true);
    try {
      await api.setCapacity(Number(capacity));
      setMessage({ kind: 'success', text: 'Number of spaces saved.' });
      onSaved();
    } catch (err) {
      setMessage({ kind: 'error', text: err.message });
    } finally {
      setBusy(false);
    }
  }

  return (
    <Card title="Parking spaces" subtitle="Total spaces at this site">
      <form className="form" onSubmit={submit}>
        <Field label="Total spaces" hint={`${spaces.occupied} cars are parked now, so it cannot go below that.`}>
          <input name="capacity" type="number" min={Math.max(1, spaces.occupied)} max={100000} value={capacity} onChange={(e) => setCapacity(e.target.value)} required />
        </Field>
        <button type="submit" className="button button-primary" disabled={busy}>
          {busy ? 'Saving…' : 'Save spaces'}
        </button>
        <Alert kind={message.kind}>{message.text}</Alert>
      </form>
    </Card>
  );
}

export default function Settings() {
  const { data, error, loading, refresh } = usePoll(loadSettings);

  if (!data) return loading ? <p className="muted">Loading settings…</p> : <Alert>{error}</Alert>;

  return (
    <div className="grid half">
      <TariffForm tariff={data.tariff} onSaved={refresh} />
      <CapacityForm key={data.spaces.capacity} spaces={data.spaces} onSaved={refresh} />
    </div>
  );
}
