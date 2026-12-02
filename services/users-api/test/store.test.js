const { test, before, after } = require('node:test');
const assert = require('node:assert');
const { Pool } = require('pg');
const { createUserStore } = require('../src/store');

const url = process.env.TEST_DATABASE_URL;
const skip = url ? false : 'set TEST_DATABASE_URL to run Postgres tests';

let pool;
let store;

before(async () => {
  if (skip) {
    return;
  }
  pool = new Pool({ connectionString: url });
  store = createUserStore(pool);
  await pool.query('DROP TABLE IF EXISTS users');
  await Promise.all([store.migrate(), store.migrate(), store.migrate()]);
});

after(async () => {
  if (pool) {
    await pool.end();
  }
});

test('migrations can run in parallel without errors', { skip }, async () => {
  await store.ping();
  const { rows } = await pool.query("SELECT to_regclass('users') AS name");
  assert.strictEqual(rows[0].name, 'users');
});

test('create returns null for a duplicate username', { skip }, async () => {
  const first = await store.create({ username: 'gate1', passwordHash: 'x', role: 'caretaker' });
  const second = await store.create({ username: 'gate1', passwordHash: 'y', role: 'caretaker' });
  assert.strictEqual(first.username, 'gate1');
  assert.strictEqual(second, null);
});

test('database rejects an unknown role', { skip }, async () => {
  await assert.rejects(store.create({ username: 'boss', passwordHash: 'x', role: 'admin' }));
});

test('listCaretakers hides password hashes and owners', { skip }, async () => {
  await store.create({ username: 'owner', passwordHash: 'x', role: 'owner' });
  const list = await store.listCaretakers();
  assert.deepStrictEqual(
    list.map((u) => u.username),
    ['gate1'],
  );
  assert.strictEqual(list[0].password_hash, undefined);
});

test('deactivateCaretaker never touches the owner', { skip }, async () => {
  const owner = await store.findByUsername('owner');
  assert.strictEqual(await store.deactivateCaretaker(owner.id), null);
  const gate1 = await store.findByUsername('gate1');
  const updated = await store.deactivateCaretaker(gate1.id);
  assert.strictEqual(updated.active, false);
});