const pino = require('pino');
const { createApp, ensureOwner } = require('../src/app');

const JWT_SECRET = 'test-secret-that-is-at-least-32-characters';
const OWNER = { ownerUsername: 'owner', ownerPassword: 'owner-pass-123' };

function createMemoryStore() {
  const users = [];
  let healthy = true;

  const publicView = ({ password_hash: _hash, ...rest }) => rest;

  return {
    setHealthy(value) {
      healthy = value;
    },
    async ping() {
      if (!healthy) {
        throw new Error('database down');
      }
    },
    async findByUsername(username) {
      return users.find((u) => u.username === username) || null;
    },
    async create({ username, passwordHash, role }) {
      if (users.some((u) => u.username === username)) {
        return null;
      }
      const user = {
        id: users.length + 1,
        username,
        password_hash: passwordHash,
        role,
        active: true,
        created_at: new Date().toISOString(),
      };
      users.push(user);
      return publicView(user);
    },
    async listCaretakers() {
      return users.filter((u) => u.role === 'caretaker').map(publicView);
    },
    async deactivateCaretaker(id) {
      const user = users.find((u) => u.id === id && u.role === 'caretaker');
      if (!user) {
        return null;
      }
      user.active = false;
      return publicView(user);
    },
  };
}

async function startTestServer() {
  const store = createMemoryStore();
  await ensureOwner(store, OWNER);
  const state = { shuttingDown: false };
  const app = createApp({
    store,
    jwtSecret: JWT_SECRET,
    logger: pino({ level: 'silent' }),
    state,
  });
  const server = app.listen(0);
  const baseUrl = `http://127.0.0.1:${server.address().port}`;

  async function request(method, path, { body, token } = {}) {
    const headers = {};
    if (body !== undefined) {
      headers['content-type'] = 'application/json';
    }
    if (token) {
      headers.authorization = `Bearer ${token}`;
    }
    const res = await fetch(`${baseUrl}${path}`, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
    });
    const text = await res.text();
    let json = null;
    try {
      json = JSON.parse(text);
    } catch {
      json = null;
    }
    return { status: res.status, body: json, text };
  }

  async function login(username, password) {
    const res = await request('POST', '/api/v1/auth/login', { body: { username, password } });
    return res.body && res.body.token;
  }

  return {
    baseUrl,
    store,
    state,
    request,
    login,
    close: () => new Promise((resolve) => server.close(resolve)),
  };
}

module.exports = { JWT_SECRET, OWNER, startTestServer };