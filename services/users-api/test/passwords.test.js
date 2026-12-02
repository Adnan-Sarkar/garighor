const { test } = require('node:test');
const assert = require('node:assert');
const { hashPassword, verifyPassword } = require('../src/passwords');

test('same password gives a different hash each time', async () => {
  const a = await hashPassword('secret-123');
  const b = await hashPassword('secret-123');
  assert.notStrictEqual(a, b);
});

test('verifyPassword accepts the right password and rejects others', async () => {
  const stored = await hashPassword('secret-123');
  assert.strictEqual(await verifyPassword('secret-123', stored), true);
  assert.strictEqual(await verifyPassword('secret-124', stored), false);
});

test('verifyPassword rejects a malformed stored value', async () => {
  assert.strictEqual(await verifyPassword('secret-123', 'plain-text'), false);
});