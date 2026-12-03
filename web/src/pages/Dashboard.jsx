import { AreaChart, BarChart, Donut } from '../components/charts.jsx';
import Icon from '../components/Icon.jsx';
import { Alert, Card, Empty, StatCard } from '../components/ui.jsx';
import { api } from '../lib/api.js';
import {
  cars,
  clock,
  duration,
  isoDate,
  lastDays,
  minutesSince,
  money,
  monthsOfYear,
  perHour,
  revenueByDay,
  stayGroups,
} from '../lib/format.js';
import { usePoll } from '../lib/usePoll.js';

async function loadDashboard() {
  const days = lastDays(7);
  const now = days.at(-1);
  const yearStart = new Date(now.getFullYear(), 0, 1);
  const from = days[0] < yearStart ? days[0] : yearStart;
  const [spaces, invoices, sessions, tariff, summary, daily] = await Promise.all([
    api.spaces(),
    api.invoices(isoDate(now)),
    api.sessions('all', 500),
    api.tariff(),
    api.summary(isoDate(now)),
    api.daily(isoDate(from), isoDate(now)),
  ]);
  return {
    now,
    days,
    spaces,
    tariff,
    summary,
    daily: daily.items,
    invoices: invoices.items,
    sessions: sessions.items,
    loadedAt: new Date(),
  };
}

const plain = (value) => value.toLocaleString('en-US');

function change(today, yesterday) {
  if (!yesterday) return 'No sales yesterday to compare';
  const percent = Math.round(((today - yesterday) / yesterday) * 100);
  return `${percent >= 0 ? '+' : ''}${percent}% vs yesterday`;
}

export default function Dashboard() {
  const { data, error, loading, refresh } = usePoll(loadDashboard, 30000);

  if (!data) {
    return loading ? <p className="muted">Loading dashboard…</p> : <Alert>{error}</Alert>;
  }

  const { now, days, spaces, tariff, summary, daily, invoices, sessions, loadedAt } = data;
  const currency = tariff.currency;
  const byDay = revenueByDay(daily);
  const monthKey = isoDate(now).slice(0, 7);
  const yearKey = String(now.getFullYear());
  const thisMonth = daily.filter((d) => d.date.startsWith(monthKey));
  const thisYear = daily.filter((d) => d.date.startsWith(yearKey));
  const sum = (items, key) => items.reduce((total, item) => total + item[key], 0);
  const monthRevenue = sum(thisMonth, 'revenue');
  const yearRevenue = sum(thisYear, 'revenue');
  const yesterday = byDay.get(isoDate(days.at(-2))) ?? 0;
  const occupancy = spaces.capacity ? Math.round((spaces.occupied / spaces.capacity) * 100) : 0;
  const weekTrend = days.map((day) => ({
    label: day.toLocaleDateString('en-GB', { weekday: 'short', day: 'numeric' }),
    value: byDay.get(isoDate(day)) ?? 0,
  }));
  const months = monthsOfYear(thisYear, now.getFullYear()).slice(0, now.getMonth() + 1);
  const entries = perHour(sessions, 'entered_at');
  const stays = stayGroups(invoices);
  const recent = [...sessions]
    .sort((a, b) => new Date(b.exited_at ?? b.entered_at) - new Date(a.exited_at ?? a.entered_at))
    .slice(0, 8);

  return (
    <div className="stack">
      <div className="toolbar">
        <Alert>{error}</Alert>
        <span className="muted">Updated {clock(loadedAt)} · refreshes every 30 seconds</span>
        <button type="button" className="button button-ghost" onClick={refresh}>
          <Icon name="refresh" size={16} />
          Refresh
        </button>
      </div>

      <div className="grid stats">
        <StatCard icon="money" tone="amber" label="Revenue today" value={money(summary.revenue, currency)} hint={change(summary.revenue, yesterday)} />
        <StatCard icon="money" tone="blue" label="This month" value={money(monthRevenue, currency)} hint={`${cars(sum(thisMonth, 'invoices'))} so far`} />
        <StatCard icon="money" tone="violet" label="This year" value={money(yearRevenue, currency)} hint={`${cars(sum(thisYear, 'invoices'))} so far`} />
        <StatCard icon="car" tone="blue" label="Cars parked now" value={spaces.occupied} hint={`${occupancy}% of ${spaces.capacity} spaces`} />
        <StatCard icon="parking" tone="teal" label="Free spaces" value={spaces.free} hint={spaces.free ? 'Gate is open' : 'Parking is full'} />
        <StatCard icon="clock" tone="violet" label="Cars left today" value={summary.invoices} hint={`Average stay ${duration(summary.average_minutes)}`} />
      </div>

      <div className="grid wide-narrow">
        <Card title="Revenue" subtitle={`Last 7 days, in ${currency}`}>
          <AreaChart data={weekTrend} label="Revenue for the last 7 days" format={(v) => money(v, currency)} axis={plain} />
        </Card>
        <Card title="Occupancy" subtitle="Live">
          <Donut
            centerValue={`${occupancy}%`}
            centerLabel="occupied"
            segments={[
              { label: 'Occupied', value: spaces.occupied, color: '#2563eb' },
              { label: 'Free', value: spaces.free, color: '#14b8a6' },
            ]}
          />
        </Card>
      </div>

      <div className="grid wide-narrow">
        <Card title="Revenue by month" subtitle={`${now.getFullYear()}, in ${currency}`}>
          <BarChart data={months} label="Revenue by month this year" format={(v) => money(v, currency)} axis={plain} color="#2563eb" />
        </Card>
        <Card title="Length of stay" subtitle="Cars that left today">
          {invoices.length ? (
            <BarChart data={stays} label="Length of stay for cars that left today" format={cars} axis={plain} color="#f59e0b" />
          ) : (
            <Empty>No cars have left yet today.</Empty>
          )}
        </Card>
      </div>

      <div className="grid wide-narrow">
        <Card title="Check-ins by hour" subtitle="Today, by hour of arrival">
          <BarChart data={entries} label="Cars checked in per hour today" format={cars} axis={plain} color="#14b8a6" />
        </Card>
        <Card title="Tariff" subtitle="Applied at check-out">
          <dl className="facts">
            <div>
              <dt>Free grace period</dt>
              <dd>{duration(tariff.grace_minutes)}</dd>
            </div>
            <div>
              <dt>First hour</dt>
              <dd>{money(tariff.first_hour_fee, currency)}</dd>
            </div>
            <div>
              <dt>Each extra hour</dt>
              <dd>{money(tariff.extra_hour_fee, currency)}</dd>
            </div>
            <div>
              <dt>Cash collected today</dt>
              <dd>{money(summary.revenue, currency)}</dd>
            </div>
          </dl>
        </Card>
      </div>

      <Card title="Recent activity" subtitle="Latest check-ins and check-outs">
        {recent.length ? (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Plate</th>
                  <th>Status</th>
                  <th>Entry</th>
                  <th>Exit</th>
                  <th>Stay</th>
                  <th className="num">Fee</th>
                </tr>
              </thead>
              <tbody>
                {recent.map((visit) => (
                  <tr key={visit.id}>
                    <td className="plate">{visit.plate}</td>
                    <td>
                      <span className={visit.exited_at ? 'badge badge-gray' : 'badge badge-green'}>
                        {visit.exited_at ? 'Left' : 'Inside'}
                      </span>
                    </td>
                    <td>{clock(visit.entered_at)}</td>
                    <td>{visit.exited_at ? clock(visit.exited_at) : '—'}</td>
                    <td>
                      {duration(
                        visit.exited_at
                          ? Math.ceil((new Date(visit.exited_at) - new Date(visit.entered_at)) / 60000)
                          : minutesSince(visit.entered_at, loadedAt),
                      )}
                    </td>
                    <td className="num">{visit.fee === null ? '—' : money(visit.fee, currency)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <Empty>No visits yet.</Empty>
        )}
      </Card>
    </div>
  );
}
