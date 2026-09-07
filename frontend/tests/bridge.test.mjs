import assert from 'node:assert/strict';
import test from 'node:test';

import { callBridge } from '../.test-dist/bridge.js';

test('returns a usable error for invalid desktop responses', async () => {
  for (const payload of ['', 'null', '{}', '{"ok":false}', '{"ok":"yes"}']) {
    const response = await callBridge(callback => callback(payload));
    assert.equal(response.ok, false);
    assert.equal(typeof response.error.message, 'string');
    assert.ok(response.error.message.length > 0);
  }
});

test('returns a usable error when the desktop call throws', async () => {
  const response = await callBridge(() => { throw new Error('Transport closed'); });
  assert.equal(response.ok, false);
  assert.equal(response.error.code, 'bridge_call_failed');
});

test('preserves successful responses and application errors', async () => {
  for (const expected of [
    { ok: true, task: { id: 7 } },
    { ok: false, error: { code: 'task_not_found', message: 'Tarefa não encontrada.' } },
  ]) {
    const response = await callBridge((id, callback) => {
      assert.equal(id, 7);
      callback(JSON.stringify(expected));
    }, 7);
    assert.deepEqual(response, expected);
  }
});
