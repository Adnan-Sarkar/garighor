import { vi } from 'vitest';

const encode = (value) => btoa(JSON.stringify(value)).replace(/=+$/, '');

export function fakeToken(role, expiresIn = 3600) {
  return `${encode({ alg: 'HS256' })}.${encode({ role, exp: Math.floor(Date.now() / 1000) + expiresIn })}.sig`;
}

export function signIn(role) {
  const user = { id: 1, username: role === 'owner' ? 'owner' : 'gate1', role };
  sessionStorage.setItem('garighor.session', JSON.stringify({ token: fakeToken(role), user }));
}

const today = new Date().toISOString();

export const sample = {
  spaces: { capacity: 50, free: 48, occupied: 2 },
  tariff: { currency: 'BDT', grace_minutes: 10, first_hour_fee: 30, extra_hour_fee: 20 },
  visit: {
    id: 7,
    plate: 'DHA 11-7010',
    email: 'driver@example.com',
    entered_at: today,
    exited_at: null,
    fee: null,
    invoice_id: null,
  },
  invoice: { id: 5, minutes: 75, amount: 50, currency: 'BDT', created_at: today },
  summary: { currency: 'BDT', invoices: 1, revenue: 50, average_minutes: 75 },
};

export function fakeApi(routes = {}) {
  const defaults = {
    'POST /api/v1/auth/login': [200, { token: fakeToken('owner'), user: { id: 1, username: 'owner', role: 'owner' } }],
    'GET /api/v1/spaces': [200, sample.spaces],
    'GET /api/v1/sessions': [200, { items: [sample.visit] }],
    'GET /api/v1/invoices': [200, { items: [sample.invoice] }],
    'GET /api/v1/invoices/summary': [200, sample.summary],
    'GET /api/v1/invoices/daily': [200, { currency: 'BDT', items: [{ date: today.slice(0, 10), invoices: 1, revenue: 50 }] }],
    'GET /api/v1/tariff': [200, sample.tariff],
    'GET /api/v1/users': [200, [{ id: 2, username: 'gate1', role: 'caretaker', active: true }]],
  };
  const table = { ...defaults, ...routes };
  const fetchMock = vi.fn(async (url, options = {}) => {
    const key = `${options.method ?? 'GET'} ${url.split('?')[0]}`;
    const [status, body] = table[key] ?? [404, { error: 'Not found' }];
    return { ok: status < 400, status, json: async () => body };
  });
  vi.stubGlobal('fetch', fetchMock);
  return fetchMock;
}
