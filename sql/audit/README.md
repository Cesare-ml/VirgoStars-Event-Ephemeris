# Read-only source audits for PostgreSQL

These development queries address [#28](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/issues/28),
[#29](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/issues/29) and
[#30](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/issues/30).
They examine the shape of stored source records. No runtime component needs
PostgreSQL. The queries neither export the catalogs nor infer coverage,
planetary state or missing events.

## Source columns and assumptions

Checked against the [Virgo Stars PostgreSQL schema snapshot](https://github.com/Cesare-ml/virgo-stars/blob/4cc379dc419cd38f528ecd52bb6ab54e63f748f5/database/schema/virgo_stars_schema.sql)
at commit `4cc379dc419cd38f528ecd52bb6ab54e63f748f5` (schema Git blob
`259f13ea83aa6dc0e458342c45ad41f63391fd14`). Access to that repository may
be restricted. The table below lists every source field used. Model links and
the application time convention are in the [compatibility inventory](../../docs/BACKEND_COMPATIBILITY.md).

| Audit of public table | Schema lines | Inspected fields |
| --- | --- | --- |
| [sinodi](sinodi.sql) | 1625–1631, 2485 | `id integer` primary key, `elemento varchar(20)`, `dataora timestamptz`, nullable `dataora_extra timestamptz[]` |
| [moto_pianeti](moto_pianeti.sql) | 1465–1473, 2431 | `elemento_celeste varchar(20)`, `dataora timestamp without time zone`, `moto varchar(1)`, `segno integer` |
| [ingresso_segni](ingresso_segni.sql) | 1285–1292, 2359, 2386 | `elemento_celeste varchar(20)`, `dataora timestamp without time zone`, `segno integer` |

All listed fields except `dataora_extra` are declared non-null. The snapshot
also constrains motion to `d` or `r`, motion signs to 0–11, motion keys to
unique timestamps per body, and ingress timestamps to be unique. The tests
deliberately simulate imports or schemas with weaker constraints.

Synod anchors and phases are absolute instants. The report renders anchors
in UTC. Motion and ingress timestamps stay as stored, without applying a
session time zone. The backend treats them as UTC by convention. Confirm
this separately before using them as instants. All displays retain six
fractional digits and an era. PostgreSQL 14+ is required for exact numeric
`extract(epoch ...)` results.

## Reading the reports

Each file contains one parameter-free SELECT with read-only CTEs. The columns
are `body`, `metric`, `value` and `detail`, ordered by body, metric and detail
using the C collation. A null result stays SQL NULL. Empty input yields no rows.

- `rows` counts every record. Time bounds and the largest observed gap use
  distinct finite timestamps per body. One timestamp has no gap. A large
  gap can guide review but cannot establish a missing event.
- `duplicate_keys` counts repeated finite body/instant keys. Each
  `duplicate_rows` row gives the total multiplicity at one such timestamp.
  A later return to the same sign is a separate observation.
- `sign_rows`, `sign_minimum` and `sign_maximum` group ingresses by the
  original sign in `detail`. Motion `direction_rows` groups by the raw code.
  Out-of-domain and missing signs or directions have separate counts.
- `phase_cardinality` counts non-null arrays by element count, including
  empty arrays with cardinality zero. Separate metrics count null, empty,
  nonempty and multidimensional arrays. Phase checks use storage order
  within each original ID. The checks count null or nonfinite elements,
  finite elements at or before their anchor or an earlier finite element,
  and elements reaching or exceeding the next distinct recorded anchor.
  Categories may overlap. No closing anchor is inferred for the final cycle.

## Authorized operator invocation

Use an already authorized connection and a role with SELECT privileges only.
From the repository root, run `psql -X -v ON_ERROR_STOP=1` with that
connection selected by the operator. Run the following in that session.

```sql
BEGIN ISOLATION LEVEL REPEATABLE READ READ ONLY;
SET LOCAL search_path = pg_catalog;
\i sql/audit/sinodi.sql
\i sql/audit/moto_pianeti.sql
\i sql/audit/ingresso_segni.sql
ROLLBACK;
```

These scans can read and sort entire tables. Keep the reports private.
The static test below checks the restricted query syntax and rejects
mutations including writes, DDL, extra statements and unexpected functions.
The database role and read-only transaction enforce access independently.

## Synthetic checks

The [test file](audits.test.cjs) contains fabricated PostgreSQL VALUES
relations and expected report rows. It replaces only the table reference
inside each query. The full test uses the in-memory PostgreSQL engine
from `@electric-sql/pglite` 0.6.3, a test-only dependency. Make a separate
local installation visible via `NODE_PATH` before running the full suite.
The first command requires only Node.js.

```sh
node --test --test-name-pattern="^each source|^reject writes" sql/audit/audits.test.cjs
node --test sql/audit/audits.test.cjs
```

On 2026-12-15 both static tests passed and the full suite passed 3/3 with
Node.js 22.18.0 and PostgreSQL 19.0 embedded in PGlite 0.6.3. The fixture
checks ran in read-only transactions with UTC and America/New_York session
time zones. They cover empty input, cross-body collisions, microseconds
around 1970, equivalent offsets, repeated signs, duplicate timestamps, invalid
domains and invalid phase ordering. No standalone server or owner database
was contacted.
