import assert from 'node:assert/strict';
import test from 'node:test';

import { elapsedSeconds, formatElapsedTime, toIsoDate } from '../.test-dist/dates.js';

test('elapsed duration uses creation, freezes at completion, and handles missing dates', () => {
  const created = '2026-09-01T09:00:00Z';
  const completed = '2026-09-03T12:05:00Z';
  const now = Date.parse('2026-09-04T09:00:00Z');
  assert.equal(elapsedSeconds(created, null, false, now), 259200);
  assert.equal(elapsedSeconds(created, completed, true, now), 183900);
  assert.equal(elapsedSeconds(created, null, true, now), null);
  assert.equal(elapsedSeconds(null, null, false, now), null);
  assert.equal(elapsedSeconds(created, null, false, Date.parse(created) - 1000), 0);
});

test('duration is shown in days, hours, and minutes without clock timestamps', () => {
  assert.equal(formatElapsedTime(183900), '2 dias 3h 5min');
  assert.equal(formatElapsedTime(86400), '1 dia');
  assert.equal(formatElapsedTime(3900), '1h 5min');
  assert.equal(formatElapsedTime(120), '2 min');
  assert.equal(formatElapsedTime(0), 'Menos de 1 min');
  assert.equal(formatElapsedTime(null), 'Indisponível');
});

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
