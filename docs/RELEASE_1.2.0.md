# VirgoStars Event Ephemeris 1.2.0

15 December 2026 • Windows x64 • Python 3.10+ and Node.js 20+

## What changes for callers

Both TT readers now find the nearest recorded bracket in either direction.
The [Python](../PYPI_README.md) and [Node](../bindings/event-node/README.md)
examples use the published event manifest digest. Rust consumers can use
the `virgostars-event-ephemeris` crate at Git tag `v1.2.0`.

| Operation | Python | Node | Rust |
| --- | --- | --- | --- |
| Starts in a half-open interval | `between_tt_jd` | `betweenTtJd` | `between` |
| First start strictly after an instant | `next_tt_jd` | `nextTtJd` | `next` |
| Last start strictly before an instant | `previous_tt_jd` | `previousTtJd` | `previous` |

All inputs are finite Julian dates in TT. The instant may equal either
catalog boundary, including the first day beyond the final year for a
backward search. Outside the interval the reader returns an error.
The methods use the existing event body and family filters or aspect pair
and directed angle filters. A match is based on the bracket start. Equal
starts at the query instant are skipped. For a tie at the nearest matching
time the forward search selects the first row in file order and the
backward search selects the last. Use a range query to retrieve all ties.
The reader checks the digest of each required annual shard before decoding.

Python and Node return the same metadata as interval queries, with zero or
one item in `events`. Rust returns `Result<Option<_>, String>`. An empty
result means the reader found no matching record in that direction.
Continuous oppositions remain separate metadata.

Three specific speed peaks now carry the [JPL discrepancy marker](TT_SOLAR_REVIEW.md).
The field is additive in Python and Node. Rust consumers matching
`TtEventDetails::SpeedPeak` must include `solar_review_status` or `..`.
The Python UTC input parser rejects malformed offsets such as `+00:60`.

## Data and review status

The [1.1.0 catalog](TT_RELEASE_1.1.0.md) remains byte-identical.
Python reuses both pinned data wheels. The npm tarball includes the
corresponding annual files under [CC BY 4.0](../LICENSE-DATA.md).

| Inventory | Count |
| --- | ---: |
| Astronomical years −5000 through 5000 | 10,001 |
| Major aspects | 20,025,615 |
| Other events | 6,473,823 |
| Total numerical brackets | 26,499,438 |

Chiron and eclipse contacts are outside this catalog. Accuracy and
complete coverage remain uncertified. Opening the data requires explicit
consent to unreviewed results. All three review flags remain false.
The [historical Moon audit](MOON_GAP_AUDIT.md) compares separate UTC and
TT inventories. The P0 snapshot is excluded from all release artifacts.

## Development tools

- [Candidate searches](GENERATOR_CANDIDATES.md) cover exact aspects,
  configurable orb transitions, signed longitude speed peaks and ecliptic
  latitude crossings, stations and speed extrema. Real astronomical
  validation of these generator methods remains open.
- [PostgreSQL audits](../sql/audit/README.md) and the [private snapshot exporter](SOURCE_EXPORT.md)
  are development tools. Neither is used by the offline readers.
- The [VSEPH 1.0 candidate parser](VSEPH_FORMAT.md) is isolated from
  existing archives. The [compression benchmark](COMPRESSION_BENCHMARK.md)
  does not change an encoding or add a runtime dependency.

## Reproducing the Windows checks

Use a clean Python build environment with maturin, Twine and cached Cargo
dependencies. Run `python tools/validate_rust.py` and the three preflights
`validate_python_sources.py`, `validate_p0_synthetic.py` and
`validate_wheel_preflight.py` under `tools/`. Use the source preparation
step in the [README](../README.md) before building from the sdist.
Run `python tools/verify_python_wheel.py --wheel <wheel>` and install the
reader alongside its two data dependencies in a second clean environment.
Build the Node addon with `node bindings/event-node/build-native.mjs`,
assemble the directory with `assemble-package.mjs`, stage only the two
authenticated catalogs and their license, then install the packed tarball
in a fresh consumer directory with scripts disabled.

The event and aspect package checks use the structural audits from
`verify_event_mvp_packages.py stage` and `verify_aspect_mvp_dataset.py`.
Use the emitted audit hashes with the Python and Node installation
validators. Finally run `python tools/verify_tt_bindings.py <node-consumer>`
from the environment containing the installed Python reader and data.
See [WORK_LOG](WORK_LOG.md) for results and exclusions.
