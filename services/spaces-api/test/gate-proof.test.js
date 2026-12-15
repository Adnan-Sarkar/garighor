const { test } = require('node:test');
const assert = require('node:assert');

test('gate proof: fails on purpose', () => {
  assert.strictEqual(1 + 1, 3);
});
