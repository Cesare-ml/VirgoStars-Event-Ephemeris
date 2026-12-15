/*
 * CPAL-1.0 Exhibit A. Copyright (c) 2026 Cesare-ml (VirgoStars project).
 * Provided AS IS. Powered by VirgoStars. See LICENSE and NOTICE.
 */
import assert from 'node:assert/strict';
import test from 'node:test';
import { makeFixtures, validateFixture } from '../tools/generate-synthetic-fixtures.mjs';

const original = makeFixtures();
const clone = name => structuredClone(original[name + '.json']);
for (const [description, file, mutate, code] of [
  ['duplicate anchor', '01-lunar-cycles', rows => rows.push(structuredClone(rows.at(-1))), 'DUPLICATE_EVENT'],
  ['out of order', '03-motion-stations', rows => rows.reverse(), 'UNSORTED_EVENT'],
  ['bad sign', '04-retrograde-ingresses', rows => { rows[0].sign = -1; }, 'SIGN_RANGE'],
  ['bad motion', '03-motion-stations', rows => { rows[0].direction = 'still'; }, 'INVALID_DIRECTION'],
  ['reversed phases', '01-lunar-cycles', rows => rows[0].phases.reverse(), 'PHASE_ORDER'],
  ['equal phases', '01-lunar-cycles', rows => { rows[0].phases[1] = rows[0].phases[0]; }, 'PHASE_ORDER'],
]) {
  test(description, () => {
    const data = clone(file);
    mutate(data.records);
    assert.ok(validateFixture(data).includes(code));
    assert.deepEqual(original, makeFixtures());
  });
}

test('simultaneous events, null and empty phases, and re-entry are valid', () => {
  const dst = clone('05-boundary-and-dst');
  const optional = clone('02-optional-and-historical');
  const ingresses = clone('04-retrograde-ingresses');
  const synod = dst.records.find(row => row.family === 'synod');
  assert.deepEqual(synod.phases, []);
  assert.ok(dst.records.some(row => row.atUs === synod.atUs && row.family !== synod.family));
  assert.equal(optional.records.find(row => row.body === 'true Node').phases, null);
  assert.deepEqual(ingresses.records.filter(row => row.body === 'Mercury').map(row => row.sign), [0, 11, 0]);
  for (const data of [dst, optional, ingresses]) assert.deepEqual(validateFixture(data), []);
});
