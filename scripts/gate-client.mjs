import { existsSync, readFileSync } from 'node:fs';

function readEnvFile() {
  const file = new URL('../.env', import.meta.url);
  if (!existsSync(file)) return {};
  const values = {};
  for (const line of readFileSync(file, 'utf8').split(/\r?\n/)) {
    const match = line.match(/^([A-Za-z_][A-Za-z0-9_]*)=(.*)$/);
    if (match) values[match[1]] = match[2];
  }
  return values;
}

export const env = { ...readEnvFile(), ...process.env };

export const urls = {
  users: env.USERS_URL ?? 'http://127.0.0.1:3001',
  spaces: env.SPACES_URL ?? 'http://127.0.0.1:3002',
  sessions: env.SESSIONS_URL ?? 'http://127.0.0.1:3003',
  billing: env.BILLING_URL ?? 'http://127.0.0.1:3004',
  mailpit: env.MAILPIT_URL ?? 'http://127.0.0.1:8025',
};

export async function call(base, path, { method = 'GET', token, body } = {}) {
  const started = performance.now();
  const response = await fetch(base + path, {
    method,
    headers: {
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...(body ? { 'Content-Type': 'application/json' } : {}),
    },
    body: body ? JSON.stringify(body) : undefined,
    signal: AbortSignal.timeout(10000),
  });
  const text = await response.text();
  let data = null;
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    data = text;
  }
  return { status: response.status, data, ms: performance.now() - started };
}

export async function ownerToken() {
  const username = env.OWNER_USERNAME;
  const password = env.OWNER_PASSWORD;
  if (!username || !password) throw new Error('OWNER_USERNAME and OWNER_PASSWORD must be set in .env');
  const { status, data } = await call(urls.users, '/api/v1/auth/login', {
    method: 'POST',
    body: { username, password },
  });
  if (status !== 200 || !data?.token) throw new Error(`owner login failed with HTTP ${status}`);
  return data.token;
}

export function expect(condition, message) {
  if (!condition) throw new Error(message);
}

export const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
