# Experimental reader for Chiron 675 research summaries

The Rust `chiron_675::Chiron675Report` and its Python/Node wrappers query
three-hour **candidate brackets**, not validated event times. They require a
caller-supplied local file, its independently specified supported SHA-256 and
explicit consent to unreviewed data. The reader does not ship, download or
regenerate the reports and does not certify coverage. Runtime has no dependency
on Swiss Ephemeris, IMCCE, an ephemeris kernel or another repository.

Two exact byte identities are supported:

| Source summary | SHA-256 | Models and brackets |
| --- | --- | --- |
| [Refined Miriade/Swiss grid](evidence/chiron-675-refined-grid-audit-2026-12-01.json) | `e8a1951ced2e2d5297ef162be7fd2f64653d057906847fa363a781d974b7c89b` | ASTORB: 3; MPCORB: 1 |
| [Custom MPC fit diagnostic](evidence/chiron-675-mpc-model-audit-2026-12-01.json) | `f5223f31839ae0bb1c8e72dd03dec4ad2d817af1ca5a96e4ba586d8524bb4aac` | MPC_CUSTOM: 1 |

An input hash identifies bytes, not correctness, ephemeris provenance or
authorization to claim physical accuracy. Similar files, changed line endings,
alternate grid runs and unknown digests fail closed. Native readers hold a
private in-memory snapshot, so subsequent edits of the supplied file do not
alter an open reader. Python/Node normalize uppercase hex to lowercase; Rust
expects the exact lowercase digest.

Use a half-open **Julian Date TT** query `[start, end)` within
`[1967598.5, 1967601.5)`. Candidate brackets themselves are closed and are
returned when they intersect the query. A bracket ending exactly at the query
start is therefore included; one starting exactly at the query end is not.
Results are ordered by start, model, partner and directed angle; different
models and declared antipodal nodal relationships are never deduplicated.
Optional filters are model (`ASTORB`, `MPCORB`, `MPC_CUSTOM`), partner
(`Moon`, `true Node`, `true Node Sud`) and directed angle (0, 60, 90, 120,
180, 240, 270, 300 degrees). The directed quantity is Chiron longitude minus
partner longitude. An empty result only means no candidate in this specific
report and filter, not that no physical event occurred.

The input grids combine Miriade and Swiss positions whose apparent
ecliptic-of-date conventions have not been fully reconciled. The 12-hour scan
and selected 3-hour refinement can miss tangencies or multiple crossings;
the competing fits and integrators disagree substantially. Each response
therefore fixes `accuracy_verified`, `coverage_certified`, and `safe_to_import`
to false and `file_use_not_independently_verified` to true. For details see
[the model comparison](CHIRON_675_MPC_FIT_COMPARISON_2026-12-01.md).

```python
from virgostars_events import Chiron675Report
with Chiron675Report.open("local-refined-summary.json",
        expected_sha256="e8a1951ced2e2d5297ef162be7fd2f64653d057906847fa363a781d974b7c89b",
        allow_unreviewed=True) as report:
    data = report.between_tt_jd(1967598.5, 1967601.5, model="MPCORB", body="Moon")
    print(data["candidates"], data["coverage_certified"])
```

This is source-level development functionality until a separately reviewed
release. It does not cover Chiron before 675 or complete the requested MVP.
