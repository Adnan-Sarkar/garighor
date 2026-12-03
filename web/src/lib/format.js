export function money(amount, currency = 'BDT') {
  return `${Number(amount || 0).toLocaleString('en-US')} ${currency}`;
}

export function cars(count) {
  return `${count.toLocaleString('en-US')} ${count === 1 ? 'car' : 'cars'}`;
}

export function duration(minutes) {
  const total = Math.max(0, Math.round(Number(minutes) || 0));
  const hours = Math.floor(total / 60);
  const rest = total % 60;
  if (!hours) return `${rest} min`;
  return rest ? `${hours} h ${rest} min` : `${hours} h`;
}

export function clock(iso) {
  return new Date(iso).toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit' });
}

export function isoDate(date) {
  const month = String(date.getMonth() + 1).padStart(2, '0');
  const day = String(date.getDate()).padStart(2, '0');
  return `${date.getFullYear()}-${month}-${day}`;
}

export function lastDays(count, today = new Date()) {
  return Array.from({ length: count }, (_, index) => {
    const day = new Date(today);
    day.setDate(today.getDate() - (count - 1 - index));
    return day;
  });
}

export function minutesSince(iso, now = Date.now()) {
  return Math.max(0, Math.floor((now - new Date(iso).getTime()) / 60000));
}

export function hourLabel(hour) {
  return `${String(hour).padStart(2, '0')}:00`;
}

export function perHour(items, field, value = () => 1, day = new Date()) {
  const key = isoDate(day);
  const hours = Array.from({ length: 24 }, (_, hour) => ({ label: hourLabel(hour), value: 0 }));
  for (const item of items) {
    if (!item[field]) continue;
    const at = new Date(item[field]);
    if (isoDate(at) === key) hours[at.getHours()].value += value(item);
  }
  return hours;
}

const STAY_GROUPS = [
  { label: '< 30 min', max: 30 },
  { label: '30-60 min', max: 60 },
  { label: '1-2 h', max: 120 },
  { label: '2-4 h', max: 240 },
  { label: '4 h +', max: Infinity },
];

export function stayGroups(invoices) {
  const groups = STAY_GROUPS.map((group) => ({ label: group.label, value: 0 }));
  for (const invoice of invoices) {
    const index = STAY_GROUPS.findIndex((group) => invoice.minutes < group.max);
    groups[index].value += 1;
  }
  return groups;
}

export function initials(name = '') {
  return name.slice(0, 2).toUpperCase();
}

export function revenueByDay(items) {
  return new Map(items.map((item) => [item.date, item.revenue]));
}

export function monthsOfYear(items, year) {
  const months = Array.from({ length: 12 }, (_, month) => ({
    label: new Date(year, month, 1).toLocaleDateString('en-GB', { month: 'short' }),
    value: 0,
  }));
  for (const item of items) {
    const [itemYear, month] = item.date.split('-').map(Number);
    if (itemYear === year) months[month - 1].value += item.revenue;
  }
  return months;
}
