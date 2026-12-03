import { readSession } from './session.js';

export class ApiError extends Error {
  constructor(status, message) {
    super(message);
    this.status = status;
  }
}

let unauthorizedHandler = () => {};

export function onUnauthorized(handler) {
  unauthorizedHandler = handler;
}

export async function request(path, { method = 'GET', body } = {}) {
  const token = readSession()?.token;
  const headers = { Accept: 'application/json' };
  if (token) headers.Authorization = `Bearer ${token}`;
  if (body !== undefined) headers['Content-Type'] = 'application/json';

  let response;
  try {
    response = await fetch(path, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
      credentials: 'omit',
      cache: 'no-store',
    });
  } catch {
    throw new ApiError(0, 'Cannot reach the server. Check the connection and try again.');
  }

  const data = await response.json().catch(() => null);
  if (!response.ok) {
    if (response.status === 401 && token) unauthorizedHandler();
    throw new ApiError(response.status, data?.error || `Request failed (${response.status})`);
  }
  return data;
}

export const api = {
  login: (username, password) =>
    request('/api/v1/auth/login', { method: 'POST', body: { username, password } }),
  spaces: () => request('/api/v1/spaces'),
  setCapacity: (capacity) => request('/api/v1/spaces/capacity', { method: 'PUT', body: { capacity } }),
  sessions: (status = 'all', limit = 200) => request(`/api/v1/sessions?status=${status}&limit=${limit}`),
  checkIn: (plate, email) =>
    request('/api/v1/sessions/check-in', { method: 'POST', body: { plate, email: email || null } }),
  checkOut: (plate) => request('/api/v1/sessions/check-out', { method: 'POST', body: { plate } }),
  invoices: (date) => request(`/api/v1/invoices?date=${date}&limit=500`),
  summary: (date) => request(`/api/v1/invoices/summary?date=${date}`),
  daily: (from, to) => request(`/api/v1/invoices/daily?from=${from}&to=${to}`),
  tariff: () => request('/api/v1/tariff'),
  setTariff: (tariff) => request('/api/v1/tariff', { method: 'PUT', body: tariff }),
  users: () => request('/api/v1/users'),
  addUser: (user) => request('/api/v1/users', { method: 'POST', body: user }),
  deactivateUser: (id) => request(`/api/v1/users/${encodeURIComponent(id)}/deactivate`, { method: 'POST' }),
};
