const { test, before, after } = require('node:test');
const assert = require('node:assert');
const { Pool } = require('pg');
const { createSpaceStore } = require('../src/store');
const { startTestServer, tokenFor } = require('./helpers');

const url = process.env.TEST_DATABASE_URL;
const skip = url ? false : 'set TEST_DATABASE_URL to run Postgres tests';
const GATES = 50;

let pool;
let store;

before(async () => {
  if (skip) {
    return;
  }
  pool = new Pool({ connectionString: url, max: 20 });
  store = createSpaceStore(pool);
  await pool.query('DROP TABLE IF EXISTS site');
  await Promise.all([store.migrate(10), store.migrate(10), store.migrate(10)]);
});

after(async () => {
  if (pool) {
    await pool.end();
  }
});

test('parallel migrations create one site row', { skip }, async () => {
  const { rows } = await pool.query('SELECT count(*)::int AS n FROM site');
  assert.strictEqual(rows[0].n, 1);
  assert.deepStrictEqual(await store.getCounts(), { capacity: 10, free: 10 });
});

test('migrate keeps the saved capacity on restart', { skip }, async () => {
  await store.migrate(99);
  assert.deepStrictEqual(await store.getCounts(), { capacity: 10, free: 10 });
});

test('database rejects a free count outside 0..capacity', { skip }, async () => {
  await assert.rejects(pool.query('UPDATE site SET free = -1'));
  await assert.rejects(pool.query('UPDATE site SET free = capacity + 1'));
});

test(`${GATES} gates rushing 10 free spaces get exactly 10 spaces`, { skip }, async () => {
  const results = await Promise.all(Array.from({ length: GATES }, () => store.take()));
  assert.strictEqual(results.filter(Boolean).length, 10);
  assert.deepStrictEqual(await store.getCounts(), { capacity: 10, free: 0 });
});

test(`${GATES} parallel releases never go above capacity`, { skip }, async () => {
  const results = await Promise.all(Array.from({ length: GATES }, () => store.release()));
  assert.strictEqual(results.filter(Boolean).length, 10);
  assert.deepStrictEqual(await store.getCounts(), { capacity: 10, free: 10 });
});

test('mixed parallel takes and releases keep the count consistent', { skip }, async () => {
  await Promise.all(Array.from({ length: 5 }, () => store.take()));
  const ops = Array.from({ length: 40 }, (_, i) => (i % 2 ? store.take() : store.release()));
  const results = await Promise.all(ops);
  const taken = results.filter((r, i) => r && i % 2).length;
  const released = results.filter((r, i) => r && !(i % 2)).length;
  const counts = await store.getCounts();
  assert.strictEqual(counts.free, 5 - taken + released);
  assert.ok(counts.free >= 0 && counts.free <= counts.capacity);
});

test(`${GATES} check-ins over HTTP on the last free space: one wins`, { skip }, async () => {
  await store.setCapacity(10);
  await pool.query('UPDATE site SET free = 1');
  const api = await startTestServer({ store });
  const token = tokenFor('caretaker');
  try {
    const results = await Promise.all(
      Array.from({ length: GATES }, () => api.request('POST', '/api/v1/spaces/take', { token })),
    );
    const statuses = results.map((r) => r.status);
    assert.strictEqual(statuses.filter((s) => s === 200).length, 1);
    assert.strictEqual(statuses.filter((s) => s === 409).length, GATES - 1);
    assert.deepStrictEqual(await store.getCounts(), { capacity: 10, free: 0 });
  } finally {
    await api.close();
  }
});

test('capacity change racing with check-ins never breaks the limits', { skip }, async () => {
  await pool.query('UPDATE site SET capacity = 10, free = 10');
  const ops = [
    ...Array.from({ length: 8 }, () => store.take()),
    store.setCapacity(5),
    ...Array.from({ length: 8 }, () => store.take()),
  ];
  await Promise.all(ops);
  const counts = await store.getCounts();
  assert.ok(counts.free >= 0 && counts.free <= counts.capacity);
});