const { test, before, after } = require('node:test');
const assert = require('node:assert');
const { startTestServer, OWNER } = require('./helpers');

let api;
let ownerToken;

before(async () => {
  api = await startTestServer();
  ownerToken = await api.login(OWNER.ownerUsername, OWNER.ownerPassword);
});

after(async () => {
  await api.close();
});

test('owner adds a caretaker', async () => {
  const res = await api.request('POST', '/api/v1/users', {
    token: ownerToken,
    body: { username: 'gate1', password: 'gate1-pass' },
  });
  assert.strictEqual(res.status, 201);
  assert.strictEqual(res.body.role, 'caretaker');
  assert.strictEqual(res.body.active, true);
  assert.strictEqual(res.body.password_hash, undefined);
});

test('caretaker password is stored as a scrypt hash, not plain text', async () => {
  const stored = await api.store.findByUsername('gate1');
  assert.match(stored.password_hash, /^scrypt\$[0-9a-f]{32}\$[0-9a-f]{128}$/);
  assert.ok(!stored.password_hash.includes('gate1-pass'));
});

test('duplicate username returns 409', async () => {
  const res = await api.request('POST', '/api/v1/users', {
    token: ownerToken,
    body: { username: 'gate1', password: 'another-pass' },
  });
  assert.strictEqual(res.status, 409);
});

test('invalid username or short password returns 400', async () => {
  const badName = await api.request('POST', '/api/v1/users', {
    token: ownerToken,
    body: { username: 'Gate 1!', password: 'gate1-pass' },
  });
  const shortPassword = await api.request('POST', '/api/v1/users', {
    token: ownerToken,
    body: { username: 'gate2', password: 'short' },
  });
  assert.strictEqual(badName.status, 400);
  assert.strictEqual(shortPassword.status, 400);
});

test('owner lists caretakers without password hashes', async () => {
  const res = await api.request('GET', '/api/v1/users', { token: ownerToken });
  assert.strictEqual(res.status, 200);
  assert.deepStrictEqual(
    res.body.map((u) => u.username),
    ['gate1'],
  );
  assert.ok(res.body.every((u) => u.password_hash === undefined));
});

test('caretaker logs in but cannot manage users', async () => {
  const token = await api.login('gate1', 'gate1-pass');
  assert.ok(token);

  const list = await api.request('GET', '/api/v1/users', { token });
  const create = await api.request('POST', '/api/v1/users', {
    token,
    body: { username: 'gate9', password: 'gate9-pass' },
  });
  assert.strictEqual(list.status, 403);
  assert.strictEqual(create.status, 403);
});

test('managing users without a token returns 401', async () => {
  const res = await api.request('GET', '/api/v1/users');
  assert.strictEqual(res.status, 401);
});

test('owner deactivates a caretaker who then cannot log in', async () => {
  const created = await api.request('POST', '/api/v1/users', {
    token: ownerToken,
    body: { username: 'gate3', password: 'gate3-pass' },
  });
  const res = await api.request('POST', `/api/v1/users/${created.body.id}/deactivate`, {
    token: ownerToken,
  });
  assert.strictEqual(res.status, 200);
  assert.strictEqual(res.body.active, false);

  const login = await api.request('POST', '/api/v1/auth/login', {
    body: { username: 'gate3', password: 'gate3-pass' },
  });
  assert.strictEqual(login.status, 401);
});

test('deactivating the owner or a missing user returns 404', async () => {
  const owner = await api.store.findByUsername(OWNER.ownerUsername);
  const ownerRes = await api.request('POST', `/api/v1/users/${owner.id}/deactivate`, {
    token: ownerToken,
  });
  const missing = await api.request('POST', '/api/v1/users/999/deactivate', {
    token: ownerToken,
  });
  assert.strictEqual(ownerRes.status, 404);
  assert.strictEqual(missing.status, 404);
});

test('non-numeric user id returns 400', async () => {
  const res = await api.request('POST', '/api/v1/users/abc/deactivate', { token: ownerToken });
  assert.strictEqual(res.status, 400);
});