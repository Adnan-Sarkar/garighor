const { test, before, after } = require('node:test');
const assert = require('node:assert');
const { startTestServer } = require('./helpers');

let api;

before(async () => {
  api = await startTestServer();
});

after(async () => {
  await api.close();
});

test('GET /health returns ok', async () => {
  const res = await api.request('GET', '/health');
  assert.strictEqual(res.status, 200);
  assert.strictEqual(res.body.status, 'ok');
});

test('GET /ready returns 200 when the database answers', async () => {
  const res = await api.request('GET', '/ready');
  assert.strictEqual(res.status, 200);
});

test('GET /ready returns 503 when the database is down', async () => {
  api.store.setHealthy(false);
  const res = await api.request('GET', '/ready');
  api.store.setHealthy(true);
  assert.strictEqual(res.status, 503);
});

test('GET /ready returns 503 while shutting down', async () => {
  api.state.shuttingDown = true;
  const res = await api.request('GET', '/ready');
  api.state.shuttingDown = false;
  assert.strictEqual(res.status, 503);
});

test('GET /metrics exposes request counters', async () => {
  await api.request('GET', '/health');
  const res = await api.request('GET', '/metrics');
  assert.strictEqual(res.status, 200);
  assert.match(res.text, /http_requests_total\{.*route="\/health".*\}/);
  assert.match(res.text, /process_cpu_user_seconds_total/);
});

test('unknown route returns JSON 404', async () => {
  const res = await api.request('GET', '/nope');
  assert.strictEqual(res.status, 404);
  assert.strictEqual(res.body.error, 'not found');
});