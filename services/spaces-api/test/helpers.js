const jwt = require('jsonwebtoken');
const pino = require('pino');
const { createApp } = require('../src/app');
const { ISSUER } = require('../src/tokens');

const JWT_SECRET = 'test-secret-that-is-at-least-32-characters';

function tokenFor(role, { id = 1, secret = JWT_SECRET, expiresIn = '1h', issuer = ISSUER } = {}) {
  return jwt.sign({ username: `${role}-${id}`, role }, secret, {
    algorithm: 'HS256',
    expiresIn,
    issuer,
    subject: String(id),
  });
}

function createMemoryStore(capacity = 3) {
  const site = { capacity, free: capacity };
  let healthy = true;

  const copy = () => ({ capacity: site.capacity, free: site.free });

  return {
    setHealthy(value) {
      healthy = value;
    },
    async ping() {
      if (!healthy) {
        throw new Error('database down');
      }
    },
    async getCounts() {
      return copy();
    },
    async take() {
      if (site.free <= 0) {
        return null;
      }
      site.free -= 1;
      return copy();
    },
    async release() {
      if (site.free >= site.capacity) {
        return null;
      }
      site.free += 1;
      return copy();
    },
    async setCapacity(value) {
      const occupied = site.capacity - site.free;
      if (occupied > value) {
        return null;
      }
      site.capacity = value;
      site.free = value - occupied;
      return copy();
    },
  };
}

async function startTestServer({ store = createMemoryStore() } = {}) {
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

  return {
    baseUrl,
    store,
    state,
    request,
    close: () => new Promise((resolve) => server.close(resolve)),
  };
}

module.exports = { JWT_SECRET, tokenFor, createMemoryStore, startTestServer };