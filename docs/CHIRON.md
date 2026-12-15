# Chiron in the TT supplement

The supplemental catalog has 36,914 Chiron rows for astronomical years
1900–2099. The search interval in Julian Date TT is
`[2415020.5, 2488069.5)`. A result carries `body: "Chiron"`,
`family`, `start_jd_tt`, `end_jd_tt` and `reference_within_limits`.
Both endpoints bound a computed root. The longest numerical bracket
is 0.165 seconds. This describes the solver's resolution. Real positional
uncertainty and differences between orbit solutions can be much larger.

**Scientific status remains unreviewed.** Of 36,914 rows, 35,352 passed
the separate comparison below. The other 1,562 remain in the catalog with
`reference_within_limits: false`. Agreement between two models does not
establish absolute timing accuracy, scientific certification or completeness.
Some rows describe the same physical instant under different classifications.

## Inputs and search

The [development generator](../tools/generate_chiron.cjs) uses
[VirgoStars-Ephemeris](https://github.com/Cesare-ml/VirgoStars-Ephemeris/blob/main/docs/MVP2_CHIRON_2026-11-16.md)
with the caller's DE441 and a heliocentric type-21
[JPL Horizons SPK for 2060 Chiron](https://github.com/Cesare-ml/VirgoStars-Ephemeris/blob/main/docs/evidence/chiron-spk-source-provenance-2026-11-16.json).
The SPK metadata record the JPL solution dated 2026-06-05 and observations
from 1895–2026. A century of forward or backward prediction carries
model uncertainty. No planetary kernel, raw SPK or provider is redistributed.

Positions use the engine's apparent geocentric tropical ecliptic of date
with IAU 2006 precession and 2000B nutation. The engine requires JD TT in
`[2415020, 2488070)`, narrower than the SPK. The supplement uses only whole
calendar years inside both domains. It never extrapolates the orbit into
the ancient catalog. The scan converts TT to TDB by linear interpolation
of six-hour geocentric ERFA `dtdb` offsets. The actual engine argument is TDB.

- Aspects use the directed longitude of `body_b` minus Chiron's longitude
  modulo 360°. Targets are 0, 60, 90, 120, 180, 240, 270 and 300 degrees.
  All fourteen TT partners occur. The south node and osculating perigee are
  opposite their paired lunar points. The scan splits cells near relative
  speed reversals and bisects crossings, including angular wraparound.
- Ingresses carry the destination `sign_index` from zero to eleven and
  `motion_after`. Stations are signed longitude speed reversals.
  Longitudinal synod stages follow the outer-body convention of the
  [TT catalog](TT_EVENT_MVP.md). D1 and R3 coincide with solar conjunction
  and opposition. R2 and D4 coincide with the two motion reversals.
- A speed peak uses the five-point longitude derivative and acceleration
  at 12-hour spacing. The acceleration must reverse in the expected
  direction and retain opposite signs half a day either side. Reported speed
  is signed degrees per TT day. The stencil excludes the first and last day
  from peak searches. A separate three-hour stencil at 17 probes in each
  edge day found negative acceleration throughout in both implementations.
- For latitude cycles, D1 and R3 are ascending and descending crossings of
  Chiron's latitude relative to the Sun. R2 and D4 are the first maximum
  and minimum of Chiron's own latitude within the corresponding halves.
  Selection uses the first change of sign sampled by the three-hour grid.
  Only three closed D1-to-D1 cycles were retained. `cycle_start_jd_tt` is the
  lower bound of the cycle's D1 bracket. The first included D1 starts at
  2432149.226495743 and the final D4 starts at 2481123.531791687.
  Missing leading or trailing anchors are never inferred.

The three-hour release scan and the six-hour comparison each yielded
36,914 rows, with all corresponding brackets overlapping. A separate
90-minute sensitivity run yielded 36,914 rows, with **one different
latitude R2 selection**. The first turn selected by the finer grid starts
at 2469007.303199768 JD TT, when the projected separation of Chiron from
the Sun is approximately 0.073°. This apparent latitude reversal disappears
within two hours. It precedes the three-hour selection at 2469621.516714096
by about 614 days. The latter passes the Swiss local-turn test, which
cannot establish that it was the earliest turn.

A separate short-lived D4 at 2461516.1851444244 JD TT also deserves review.
An exploratory 12-hour persistence rule discarded it along with the alternate
R2. The release preserves the stated three-hour sampling convention without
adding a post-hoc duration cutoff. Near-solar latitude turns remain model-
and cadence-sensitive. No finite grid excludes all missed crossings.

## Independent implementation comparison

Each row was also tested against Swiss Ephemeris 2.09.03 with its separate
asteroid file and native Swiss ephemeris mode. The generator rejects a
fallback. The two calculations use distinct orbit fits and implementations,
but may share observational evidence. The checks use the same numerical
screens as the [existing TT comparison](../tools/check_event_mvp_reference.py).

| Family | Rows | Within limits | Flagged |
| --- | ---: | ---: | ---: |
| Aspects | 35,179 | 33,694 | 1,485 |
| Ingresses | 112 | 60 | 52 |
| Stations | 392 | 392 | 0 |
| Synod phases | 784 | 765 | 19 |
| Speed peaks | 435 | 434 | 1 |
| Latitude phases | 12 | 7 | 5 |

Angular events must have a midpoint residual within one arcsecond and a
crossing within the bracket expanded by 120 seconds on both sides.
For lunar points those limits are five arcseconds and 600 seconds.
The maximum absolute angular residual was 1.819 arcseconds rounded up.
At 1900-01-01 and 2100-01-01 TT, absolute differences in Chiron longitude
were 1.1522″ and 1.0505″. For a slow-moving body even small angular offsets
can shift a crossing outside the comparison window. All 52 disputed
ingresses lacked a crossing inside that window.

Station and latitude-turn checks require the correct reversal of
ten-minute slopes measured one hour either side. Speed peaks require
a reversal of acceleration within 30 minutes and a signed speed
difference no greater than 0.0002 degrees per day. The peak starting
at JD TT 2486496.1962184906 failed the comparison. The largest absolute
speed difference over all 435 checks was 0.000119 degrees per day rounded up.

## Reproduction

Run with Node 22, Python with NumPy and pyerfa 2.0.1.5, and authorized
local providers. The command accepts the absolute VirgoStars-Ephemeris
Node binding directory, DE441 file, Chiron SPK, Python executable,
absolute Swiss Node package directory and a new output file. The Swiss
data files must be alongside the DE441 file. The generator checks the
input hashes before use. Binary pins are specific to these builds.

```sh
node --test tools/test_generate_chiron.cjs
node tools/generate_chiron.cjs "$VS_NODE" "$DE441" "$CHIRON_SPK" "$PYTHON" "$SWISS_NODE" chiron.jsonl
```

Append `--audit-90min` to print the additional cadence comparison,
including any disjoint brackets. Choose a fresh output filename on each run.

| Input or output | SHA-256 |
| --- | --- |
| Chiron SPK | `3bf6d28397afd4fdda6634cfc3d0601cdf0ff7a945f08028b4a440820cf73ace` |
| DE441 | `476096486def4e41bfceb29aa27f50784da0bce318902bcf7b88caad058cd4da` |
| VirgoStars-Ephemeris native binding | `e23fb0e695ad418106d12ffebb4fab58f17fa704e44be3c840ae28d7f48a509b` |
| Swiss asteroid file | `0afe3f94769b6718082411c2c4fb06bf9d1aaa6c0bc1bad8f8b8725421ef8748` |
| Raw supplemental JSONL before packaging | `b75605f58acb22071b335a7a291d6607495d0687bc01523e72c0e546ab5eebe1` |
