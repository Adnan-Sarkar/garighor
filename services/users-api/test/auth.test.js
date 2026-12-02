const { test, before, after } = require('node:test');
const assert = require('node:assert');
const jwt = require('jsonwebtoken');
const { startTestServer, JWT_SECRET, OWNER } = require('./helpers');
const { ISSUER } = require('../src/tokens');

let api;

before(async () => {
  api = await startTestServer();
});

after(async () => {
  await api.close();
});

test('owner logs in and gets a 12 hour token with id and role', async () => {
  const res = await api.request('POST', '/api/v1/auth/login', {
    body: { username: OWNER.ownerUsername, password: OWNER.ownerPassword },
  });
  assert.strictEqual(res.status, 200);
  assert.strictEqual(res.body.user.role, 'owner');

  const claims = jwt.verify(res.body.token, JWT_SECRET, { issuer: ISSUER });
  assert.strictEqual(claims.role, 'owner');
  assert.strictEqual(claims.sub, String(res.body.user.id));
  assert.strictEqual(claims.exp - claims.iat, 12 * 60 * 60);
});

test('wrong password is rejected', async () => {
  const res = await api.request('POST', '/api/v1/auth/login', {
    body: { username: OWNER.ownerUsername, password: 'wrong-password' },
  });
  assert.strictEqual(res.status, 401);
  assert.strictEqual(res.body.token, undefined);
});

test('unknown user is rejected with the same message', async () => {
  const res = await api.request('POST', '/api/v1/auth/login', {
    body: { username: 'nobody', password: 'whatever-123' },
  });
  assert.strictEqual(res.status, 401);
  assert.strictEqual(res.body.error, 'invalid username or password');
});

test('login without fields returns 400', async () => {
  const res = await api.request('POST', '/api/v1/auth/login', { body: {} });
  assert.strictEqual(res.status, 400);
});

test('malformed JSON returns 400', async () => {
  const res = await fetch(`${api.baseUrl}/api/v1/auth/login`, {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: '{"username": ',
  });
  assert.strictEqual(res.status, 400);
});

test('missing token returns 401', async () => {
  const res = await api.request('GET', '/api/v1/users/me');
  assert.strictEqual(res.status, 401);
});

test('tampered token returns 401', async () => {
  const token = await api.login(OWNER.ownerUsername, OWNER.ownerPassword);
  const res = await api.request('GET', '/api/v1/users/me', { token: `${token}x` });
  assert.strictEqual(res.status, 401);
});

test('token signed with another secret returns 401', async () => {
  const forged = jwt.sign({ role: 'owner', username: 'owner' }, 'another-secret-another-secret-123', {
    subject: '1',
    issuer: ISSUER,
  });
  const res = await api.request('GET', '/api/v1/users/me', { token: forged });
  assert.strictEqual(res.status, 401);
});

test('expired token returns 401', async () => {
  const expired = jwt.sign({ role: 'owner', username: 'owner' }, JWT_SECRET, {
    subject: '1',
    issuer: ISSUER,
    expiresIn: -10,
  });
  const res = await api.request('GET', '/api/v1/users/me', { token: expired });
  assert.strictEqual(res.status, 401);
});

test('GET /api/v1/users/me returns the logged in user', async () => {
  const token = await api.login(OWNER.ownerUsername, OWNER.ownerPassword);
  const res = await api.request('GET', '/api/v1/users/me', { token });
  assert.strictEqual(res.status, 200);
  assert.strictEqual(res.body.username, OWNER.ownerUsername);
  assert.strictEqual(res.body.role, 'owner');
});