/*
 * Common Public Attribution License Version 1.0 (CPAL-1.0).
 * Original Developer: Cesare-ml (VirgoStars project). Copyright (c) 2026 Cesare-ml.
 * See LICENSE, Exhibits A/B and NOTICE. AS IS. Powered by VirgoStars.
 */
'use strict';

const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const test = require('node:test');

const tables = ['ingresso_segni', 'moto_pianeti', 'sinodi'];
const read = name => fs.readFileSync(path.join(__dirname, name + '.sql'), 'utf8');

// Deliberately narrow checks for these three hand-reviewed queries, not a SQL sandbox.
function checkAudit(input, table) {
  const sql = input.replace(/^--[^\r\n]*/gm, '').trim();
  assert.match(sql, /^WITH source_rows AS \([\s\S]*\)\s+SELECT body, metric, value, detail\s+FROM report[\s\S]*;$/);
  assert.doesNotMatch(sql.slice(0, -1), /[;\\$]|--|\/\*/);
  const tokens = sql.slice(0, -1).replace(/'[^']*'/g, ' ').replaceAll('COLLATE "C"', '').replaceAll('::text', '');
  assert.doesNotMatch(tokens, /['":]/);
  assert.doesNotMatch(tokens, /\b(insert|update|delete|merge|into|create|alter|drop|truncate|copy|call|do|execute|set|grant|revoke|vacuum|lock|refresh|for|listen|notify|prepare|begin|commit|rollback)\b/i);
  assert.deepEqual(tokens.match(/\b\w+\s*\.\s*\w+/g), ['public.' + table]);
  const syntax = new Set(['AS', 'OVER', 'FILTER', 'USING', 'LATERAL', 'VALUES', 'IN', 'FROM', 'signs', 'metrics', 'item']);
  const functions = new Set(['array_ndims', 'cardinality', 'count', 'lead', 'isfinite', 'min', 'max', 'to_char', 'extract', 'coalesce', 'unnest']);
  for (const [, name] of tokens.matchAll(/(\w+)\s*\(/g)) {
    assert.ok(syntax.has(name) || functions.has(name), 'unexpected SQL call ' + name);
  }
}

test('each source audit is a single, parameter-free, SELECT-only query', () => {
  assert.deepEqual(fs.readdirSync(__dirname).filter(f => f.endsWith('.sql')).sort(), tables.map(t => t + '.sql'));
  for (const table of tables) checkAudit(read(table), table);
});

test('reject writes, DDL, additional statements, client commands and unexpected calls', () => {
  for (const bad of ['UPDATE foo SET v=1', 'DELETE FROM foo', 'INSERT INTO foo VALUES (1)',
    'COPY foo TO STDOUT', 'DROP TABLE foo', 'ALTER TABLE foo', 'CREATE TABLE foo',
    'SELECT * INTO foo FROM totals', 'SELECT pg_sleep (1)', 'SELECT dblink_connect(1)',
    'SELECT nextval(\'foo\')', 'SELECT 1; SELECT 2', '\\i foo', 'SELECT $1']) {
    const changed = read('sinodi').replace('SELECT id,', bad + ' UNION ALL SELECT id,');
    assert.throws(() => checkAudit(changed, 'sinodi'), bad);
  }
});

const early = '1969-12-31T23:59:59.999999 AD';
const zero = '1970-01-01T00:00:00.000000 AD';
const later = '1970-01-01T00:00:00.000001 AD';
const wallTime = 'timestamp without time zone, UTC assumption unverified';
const commonRows = [
  ['minimum', early, 'stored wall time'], ['maximum', later, 'stored wall time'],
  ['largest_gap_seconds', '0.000001', 'distinct finite instants'],
  ['duplicate_keys', '1'], ['duplicate_rows', '2', zero],
];

const fixtures = {
  ingresso_segni: {
    otherBody: "('Mars', timestamp '1970-01-01 00:00:00', 3)",
    relation: "(VALUES " +
      "('Moon'::varchar(20), timestamp '1969-12-31 23:59:59.999999', 3)," +
      "('Moon', timestamp '1970-01-01 00:00:00', 4)," +
      "('Moon', timestamp '1970-01-01 00:00:00', -1)," +
      "('Moon', timestamp '1970-01-01 00:00:00.000001', 3)," +
      "('Moon', NULL, NULL)) AS fixture(elemento_celeste, dataora, segno)",
    expected: [
      ...commonRows, ['rows', '5', wallTime], ['invalid_timestamp', '1'],
      ['invalid_signs', '1', 'outside 0..11'], ['null_signs', '1'],
      ['sign_rows', '2', '3'], ['sign_minimum', early, '3'], ['sign_maximum', later, '3'],
      ['sign_rows', '1', '4'], ['sign_minimum', zero, '4'], ['sign_maximum', zero, '4'],
      ['sign_rows', '1', '-1'], ['sign_minimum', zero, '-1'], ['sign_maximum', zero, '-1'],
      ['sign_rows', '1'], ['sign_minimum', null], ['sign_maximum', null],
    ],
  },
  moto_pianeti: {
    otherBody: "('Mars', timestamp '1970-01-01 00:00:00', 3, 'r')",
    relation: "(VALUES " +
      "('Moon'::varchar(20), timestamp '1969-12-31 23:59:59.999999', 0, 'd'::varchar(1))," +
      "('Moon', timestamp '1970-01-01 00:00:00', 11, 'r')," +
      "('Moon', timestamp '1970-01-01 00:00:00', 12, '?')," +
      "('Moon', timestamp '1970-01-01 00:00:00.000001', NULL, NULL)) AS fixture(elemento_celeste, dataora, segno, moto)",
    expected: [
      ...commonRows, ['rows', '4', wallTime], ['invalid_timestamp', '0'],
      ['invalid_signs', '1', 'outside 0..11'], ['null_signs', '1'],
      ['invalid_directions', '1', 'outside d/r'], ['null_directions', '1'],
      ['direction_rows', '1', 'd'], ['direction_rows', '1', 'r'],
      ['direction_rows', '1', '?'], ['direction_rows', '1'],
    ],
  },
  sinodi: {
    otherBody: "(6, 'Mars', timestamptz '1970-01-01 00:00:00+00', NULL::timestamptz[])",
    relation: "(VALUES " +
      "(1, 'Moon'::varchar(20), timestamptz '1969-12-31 23:59:59.999999+00', NULL::timestamptz[])," +
      "(2, 'Moon', timestamptz '1970-01-01 01:00:00+01', '{}'::timestamptz[])," +
      "(3, 'Moon', timestamptz '1970-01-01 00:00:00+00', ARRAY[timestamptz '1970-01-01 00:00:00.000001+00'])," +
      "(4, 'Moon', timestamptz '1970-01-01 00:00:00.000001+00', ARRAY[timestamptz '1970-01-01 00:00:01+00'," +
      "NULL, timestamptz '1970-01-01 00:00:00+00', 'infinity'::timestamptz])," +
      "(5, 'Moon', timestamptz '1970-01-01 00:00:03+00', ARRAY[timestamptz '1970-01-01 00:00:04+00'," +
      "timestamptz '1970-01-01 00:00:05+00'])) AS fixture(id, elemento, dataora, dataora_extra)",
    expected: [
      ['rows', '5', 'timestamptz, rendered in UTC'], ['minimum', early, 'UTC'],
      ['maximum', '1970-01-01T00:00:03.000000 AD', 'UTC'], ['invalid_timestamp', '0'],
      ['largest_gap_seconds', '2.999999', 'distinct finite anchors'],
      ['duplicate_keys', '1'], ['duplicate_rows', '2', zero],
      ['null_arrays', '1'], ['empty_arrays', '1'], ['nonempty_arrays', '3'], ['multidimensional_arrays', '0'],
      ...['0', '1', '2', '4'].map(n => ['phase_cardinality', '1', n]),
      ['invalid_phases', '2', 'NULL or nonfinite'], ['at_or_before_anchor', '1'],
      ['nonincreasing_phases', '1', 'at or before any earlier finite element'],
      ['at_or_after_next_anchor', '1', 'next distinct recorded anchor'],
    ],
  },
};

test('synthetic PostgreSQL reports are exact in two session time zones', async t => {
  const { PGlite } = require('@electric-sql/pglite');
  const db = new PGlite();
  t.after(() => db.close());
  for (const zone of ['UTC', 'America/New_York']) {
    await db.exec("BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY; SET LOCAL search_path = pg_catalog; SET LOCAL TIME ZONE '" + zone + "';");
    try {
      for (const table of tables) {
        const sql = read(table);
        checkAudit(sql, table);
        const { relation, expected, otherBody } = fixtures[table];
        const mixed = relation.replace('(VALUES ', '(VALUES ' + otherBody + ', ');
        const query = sql.replace('FROM public.' + table, 'FROM ' + mixed);
        assert.doesNotMatch(query, /public\./);
        const result = await db.query(query);
        const rows = expected.map(([metric, value, detail = null]) => ({ body: 'Moon', metric, value, detail }));
        rows.sort((a, b) => Buffer.compare(Buffer.from(a.metric), Buffer.from(b.metric))
          || Buffer.compare(Buffer.from(a.detail ?? ''), Buffer.from(b.detail ?? '')));
        assert.deepEqual(result.rows.filter(row => row.body === 'Moon'), rows, table + ' / ' + zone);
        const other = result.rows.filter(row => row.body === 'Mars');
        assert.equal(result.rows[0].body, 'Mars');
        assert.equal(other.find(row => row.metric === 'rows').value, '1');
        assert.equal(other.find(row => row.metric === 'duplicate_keys').value, '0');
        assert.equal(other.find(row => row.metric === 'largest_gap_seconds').value, null);
        assert.equal(other.some(row => row.metric === 'duplicate_rows'), false);
        const empty = query.replace(mixed, mixed + ' WHERE false');
        assert.deepEqual((await db.query(empty)).rows, []);
      }
    } finally {
      await db.exec('ROLLBACK');
    }
  }
});
