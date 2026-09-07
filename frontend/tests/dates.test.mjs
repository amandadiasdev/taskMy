import assert from 'node:assert/strict';
import test from 'node:test';

import { toIsoDate } from '../.test-dist/dates.js';

test('keeps the local calendar date near midnight in different timezones', () => {
  const originalTimezone = process.env.TZ;
  try {
    for (const zone of ['America/Sao_Paulo', 'Asia/Tokyo', 'UTC']) {
      process.env.TZ = zone;
      assert.equal(toIsoDate(new Date(2026, 8, 6, 23, 30)), '2026-09-06', zone);
      assert.equal(toIsoDate(new Date(2026, 8, 7, 0, 0)), '2026-09-07', zone);
    }
  } finally {
    if (originalTimezone === undefined) delete process.env.TZ;
    else process.env.TZ = originalTimezone;
  }
});
