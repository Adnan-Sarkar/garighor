const { test, before, after } = require('node:test');
const assert = require('node:assert');
const { startTestServer, tokenFor } = require('./helpers');

let api;
const owner = tokenFor('owner', { id: 1 });
const caretaker = tokenFor('caretaker', { id: 2 });

before(async () => {
  api = await startTestServer();
});

after(async () => {
  await api.close();
});

test('caretaker reads the live count', async () => {
  const res = await api.request('GET', '/api/v1/spaces', { token: caretaker });
  assert.strictEqual(res.status, 200);
  assert.deepStrictEqual(res.body, { capacity: 3, free: 3, occupied: 0 });
});

test('taking a space lowers the free count by one', async () => {
  const res = await api.request('POST', '/api/v1/spaces/take', { token: caretaker });
  assert.strictEqual(res.status, 200);
  assert.deepStrictEqual(res.body, { capacity: 3, free: 2, occupied: 1 });
});

test('taking when the site is full returns 409', async () => {
  await api.request('POST', '/api/v1/spaces/take', { token: caretaker });
  await api.request('POST', '/api/v1/spaces/take', { token: caretaker });
  const res = await api.request('POST', '/api/v1/spaces/take', { token: caretaker });
  assert.strictEqual(res.status, 409);
  assert.strictEqual(res.body.error, 'no free space');
});

test('owner cannot set capacity below the cars parked now', async () => {
  const res = await api.request('PUT', '/api/v1/spaces/capacity', { token: owner, body: { capacity: 2 } });
  assert.strictEqual(res.status, 409);
});

test('owner raises the capacity and the free count follows', async () => {
  const res = await api.request('PUT', '/api/v1/spaces/capacity', { token: owner, body: { capacity: 5 } });
  assert.strictEqual(res.status, 200);
  assert.deepStrictEqual(res.body, { capacity: 5, free: 2, occupied: 3 });
});

test('invalid capacity returns 400', async () => {
  for (const capacity of [0, -1, 2.5, '10', 10001, null]) {
    const res = await api.request('PUT', '/api/v1/spaces/capacity', { token: owner, body: { capacity } });
    assert.strictEqual(res.status, 400, `capacity ${capacity}`);
  }
});

test('releasing a space raises the free count by one', async () => {
  const res = await api.request('POST', '/api/v1/spaces/release', { token: caretaker });
  assert.strictEqual(res.status, 200);
  assert.deepStrictEqual(res.body, { capacity: 5, free: 3, occupied: 2 });
});

test('releasing when every space is free returns 409', async () => {
  await api.request('POST', '/api/v1/spaces/release', { token: caretaker });
  await api.request('POST', '/api/v1/spaces/release', { token: caretaker });
  const res = await api.request('POST', '/api/v1/spaces/release', { token: caretaker });
  assert.strictEqual(res.status, 409);
  const counts = await api.request('GET', '/api/v1/spaces', { token: owner });
  assert.deepStrictEqual(counts.body, { capacity: 5, free: 5, occupied: 0 });
});

test('broken JSON body returns 400', async () => {
  const res = await fetch(`${api.baseUrl}/api/v1/spaces/capacity`, {
    method: 'PUT',
    headers: { 'content-type': 'application/json', authorization: `Bearer ${owner}` },
    body: '{"capacity":',
  });
  assert.strictEqual(res.status, 400);
});