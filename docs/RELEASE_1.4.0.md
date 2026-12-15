# VirgoStars Event Ephemeris 1.4.0

[Release files](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/releases/tag/v1.4.0) ·
[Python](../PYPI_README.md) · [Node](../bindings/event-node/README.md) ·
[WebAssembly](WASM.md) · [Italiano](README.it.md)

**Numerical verification passed for the declared models. Independent scientific
review is pending.** The [review receipt](evidence/tt-numerical-review-1.4.0.json)
binds the [supplement](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/releases/download/v1.4.0/vs-event-ephemeris-tt-supplement-1.4.0.jsonl.gz),
the original 1.3.0 data, the comparison reports and both CSV ledgers by SHA-256.
These are research data. All readers require explicit consent.

## What changed

| Original investigation | Decision in 1.4.0 |
| --- | --- |
| [1,562 Chiron records](CHIRON_RESOLUTION.md) | Retain every original TT bracket. Recomputed primary roots lie inside them. JPL Horizons checks pass for the same orbit after frame alignment. |
| [203 eclipse records](ECLIPSE_RESOLUTION.md) | Repeat geometry for all 47,837 eclipses. Change 4 flagged and 7 previously unflagged solar kinds. Retain every maximum. |
| [All 23,752 solar eclipses](ECLIPSE_RESOLUTION.md#why-the-solar-results-changed) | Recompute global contacts including 12 new umbral instants in 6 grazing cases. |
| [Three near-Sun speed peaks](SOLAR_PEAK_RESOLUTION.md) in the separate base catalog | Preserve the raw Horizons failures. A second calculation passes the original limits and isolates sensitivity to solar deflection during occultation. |

The [1,765 original cases](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/releases/download/v1.4.0/reconciled-1765.csv) and
[11 reclassifications](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/releases/download/v1.4.0/solar-reclassifications.csv) are separate,
overlapping lists. Each CSV uses a source name and zero-based index into
the generator output identified in the [header](evidence/tt-supplement-1.4.0.json).
Times are Julian Date TT. For Chiron, positive Swiss offsets mean the
matched Swiss root is later than the original bracket midpoint. The
contact residual is the largest absolute difference from a second
solver using the adopted geometry.

### Interpreting discrepancies

The original 1.3.0 Swiss comparison stays available. No tolerance was
widened. Of the 203 eclipse exceptions, 4 now pass and 199 still differ.
Eight previously passing eclipses now fail the Swiss search comparison.
The revised Swiss count is **82,982 within limits and 1,769 outside**
(1,562 Chiron, 111 solar and 96 lunar). The global NASA comparison spans
years −1999 through 3000. It retains 66 solar and 5 lunar differences of
kind among matched events, one NASA-only and six local-only entries.

Both [blind scans](evidence/eclipse-resolution-inventory-v1.json) found
the same 47,837 eclipses among 247,391 alignments per grid in years
−5000 through 5000. The independent geometry calculation agreed on
all types and all 201,552 contacts. The largest differences were below
0.938 s at maximum and 0.01725 s at contact. The limits remain 30 s
and 180 s. These differences measure implementation agreement.
DE441, radii and atmosphere assumptions are shared. Some phase margins
are only metres. The search does not determine local visibility or civil
time at remote epochs.

Chiron covers 1900–2099. The 1,561 angular checks and one speed check
share JPL solution #171 with the catalog. Swiss uses a different fit.
The two solar-disk-sensitive latitude selections (23521 and 27594)
carry fine-grid diagnostics, including a possible much earlier R2
reversal. The original three-hour selection stays explicit. See
[limits and alternative roots](CHIRON_RESOLUTION.md).

## Use the revision

Install `vs-event-ephemeris==1.4.0` with pip or
`vs-event-ephemeris@1.4.0` with npm. Prebuilt native packages target
Windows x64. Python also includes a source distribution. For a browser
worker use the new WASM archive and, for the annual base catalogs, the
[unchanged catalog ZIP](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/releases/download/v1.3.0/vs-event-ephemeris-tt-catalog-1.3.0.zip). Rust users can pin the
tagged source. The original 1.1.0 data packages, historical P0 and
[Moon recovery](MOON_RECOVERY.md) are unchanged.

Download the supplement separately and keep the gzip compressed. Compare
its checksum to `SHA256SUMS`. Readers accept the exact 1.3.0 and 1.4.0
digests. The same [query contract](RELEASE_1.3.0.md#supplement-contract)
now adds the following selections.

```python
from virgostars_events import TtSupplement

span = dict(start_jd_tt=-105152.5, end_jd_tt=3547637.5)
with TtSupplement.open("vs-event-ephemeris-tt-supplement-1.4.0.jsonl.gz", allow_unreviewed=True) as db:
    original = db.query(**span, original_reference_within_limits=False)["events"]
    current = db.query(**span, reference_within_limits=False)["events"]
    changed = db.query(**span, kind_changed=True)["events"]
    assert (len(original), len(current), len(changed)) == (1765, 1769, 11)
```

With a 1.3.0 file the first two filters are equivalent and no type has
changed. The 1.4.0 rows add `source_index`, `original_reference_within_limits`
and `reconciliation`. The latter identifies the comparison method and
provides applicable offsets, reasons, original kind and margins of agreement.
An absent NASA match flag means no comparison is available.

## Replay

From the tagged checkout, put the compressed 1.3.0 file in `original`.
Place the new gzip, its JSON header and both CSVs in `release`.
The first command requires only Python 3.11+ and the checked-in evidence.
The second command enforces independent sign-off and exits with status 2.

```sh
python tools/verify_reconciliation.py original/vs-event-ephemeris-tt-supplement-1.3.0.jsonl.gz release
python tools/verify_reconciliation.py original/vs-event-ephemeris-tt-supplement-1.3.0.jsonl.gz release --require-certified
```

For a full recomputation, follow the linked Chiron and eclipse procedures.
Keep the original generator JSONL files in `generated`, and the four
comparison outputs `chiron.jsonl`, `latitude.json`, `horizons.jsonl`
and `eclipses.jsonl` in `resolution`. The build uses a fresh directory.
Different zlib versions may compress the same rows differently.

```sh
python tools/reconcile_tt_supplement.py generated resolution original/vs-event-ephemeris-tt-supplement-1.3.0.jsonl.gz rebuilt
python tools/verify_tt_supplement.py generated release/vs-event-ephemeris-tt-supplement-1.4.0.jsonl.gz node_modules/vs-event-ephemeris bindings/event-wasm/dist/package --resolution resolution --original original/vs-event-ephemeris-tt-supplement-1.3.0.jsonl.gz
```

The [test log](WORK_LOG.md) distinguishes installed reader parity from
scientific assessment. Any independent approval would need to identify
the reviewer, exact hashes, limits, justified exceptions and scope.
`accuracy_verified`, `coverage_certified` and `safe_to_import` remain false.
