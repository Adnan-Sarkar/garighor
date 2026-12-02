const { test, before, after } = require('node:test');
const assert = require('node:assert');
const { startTestServer, tokenFor } = require('./helpers');

let api;

before(async () => {
  api = await startTestServer();
});

after(async () => {
  await api.close();
});

test('request without a token returns 401', async () => {
  const res = await api.request('GET', '/api/v1/spaces');
  assert.strictEqual(res.status, 401);
  assert.strictEqual(res.body.error, 'missing token');
});

test('token signed with another secret returns 401', async () => {
  const token = tokenFor('owner', { secret: 'some-other-secret-that-is-32-characters!' });
  const res = await api.request('GET', '/api/v1/spaces', { token });
  assert.strictEqual(res.status, 401);
  assert.strictEqual(res.body.error, 'invalid token');
});

test('expired token returns 401', async () => {
  const token = tokenFor('caretaker', { expiresIn: '-1s' });
  const res = await api.request('GET', '/api/v1/spaces', { token });
  assert.strictEqual(res.status, 401);
});

test('token from another issuer returns 401', async () => {
  const token = tokenFor('owner', { issuer: 'someone-else' });
  const res = await api.request('GET', '/api/v1/spaces', { token });
  assert.strictEqual(res.status, 401);
});

test('unknown role returns 403', async () => {
  const token = tokenFor('driver');
  const res = await api.request('GET', '/api/v1/spaces', { token });
  assert.strictEqual(res.status, 403);
});

test('caretaker cannot change the capacity', async () => {
  const token = tokenFor('caretaker');
  const res = await api.request('PUT', '/api/v1/spaces/capacity', { token, body: { capacity: 10 } });
  assert.strictEqual(res.status, 403);
});