# Private PostgreSQL export to VSEPH-P0

[The development exporter](../tools/export_source_p0.py) implements P1.2 for
the experimental P0 archive. It requires Python 3.10+ and a separately
installed psycopg 3 driver. Neither the driver nor PostgreSQL is a reader
dependency. The published TT catalogs have separate provenance and licensing.

## Authorized use

Review the [source schema and audits](../sql/audit/README.md) first. Use a
dedicated libpq service configured outside the repository with a role that
can only SELECT the audited columns plus each table's integer primary key
`id`. Confirm that all motion and ingress timestamps represent UTC. An
operator who cannot establish this must leave the export pending.
Use private directories for output and system temporary files. Keep the
bundle and temporary data outside Git and public distribution channels.

```sh
python tools/export_source_p0.py --service approved_reader --confirm-naive-utc --output /private/new-snapshot.zip
```

The service name is a local example. Never supply a password, token or
connection URL as an argument. The CLI prints only SHA-256 digests on
success and suppresses raw driver and source errors. Store the digests
separately. They identify bytes and convey no redistribution rights.

## Snapshot and validation

The exporter starts a single read-only, repeatable-read transaction,
checks both settings and streams three fixed SELECTs in 512-row batches
using named cursors. It rolls back even on success. Rows are ordered by
family, body under C collation, instant and original ID. Synod instants
and extras are converted to UTC. The other tables retain their wall time
under the explicit UTC assumption. Conversion uses Gregorian years 1–9999
and six fractional digits, preserving the distinction between NULL
and empty arrays. Unsupported dates, empty families, malformed phases,
duplicate IDs, repeated body instants and invalid domains fail the export.

Each ZIP contains the three normalized CSV files, `events.vseph-p0`,
`manifest.json` and `manifest.sha256`. CSV normalization and P0 compression
stream rows through one block at a time. The table of contents stays in
memory. The [full parity check](CSV_P0_FIELD_PARITY.md) runs before
publication and uses temporary SQLite plus the bounded archive in memory.
Allow space for the staged files, archive, verification database and ZIP.
For reproducible bytes, use the same Python and zlib versions. The ZIP
uses fixed member dates and has no service or machine metadata.

A completed file appears atomically in the output directory using
no-replace rename on Windows or hard linking on POSIX. If the destination
already exists or the filesystem does not support this operation, the
export fails. No overwrite fallback is used.

## Synthetic verification

```sh
python tools/test_export_source_p0.py -v
python -m unittest discover -s tools -p test_verify_csv_p0.py
python tools/test_export_source_p0.py --pglite
```

The final command uses Node.js and the same optional PGlite installation
as the [audit tests](../sql/audit/README.md). On 2026-12-15 Python 3.12.14
passed four exporter and sixteen parity tests, including a 518-row
multi-block round trip, rollback and a destination race. PGlite 0.6.3
executed all three SELECTs with synthetic VALUES relations. The test
transport preserved microseconds and all four rows passed CSV-to-P0 field
comparison. The transport emulates the psycopg cursor interface. No
external PostgreSQL server, live driver connection or owner data was used.
