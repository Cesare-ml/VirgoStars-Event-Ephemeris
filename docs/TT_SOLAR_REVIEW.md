# Solar review on TT speed peaks

The TT event reader includes `solar_review_status` on each `speed_peak`.
Python and Node return the same values. Rust exposes
`TtEventDetails::SpeedPeak { solar_review_status, .. }` and the
`SolarReviewStatus` enum. Existing exhaustive Rust patterns for this variant
must include the new field or use `..`.

| JSON value | Rust variant | Meaning |
| --- | --- | --- |
| `horizons_outside_limits` | `HorizonsOutsideLimits` | The published JPL Horizons comparison failed at least one speed or timing tolerance for this specific record. |
| `unreviewed` | `Unreviewed` | No matching comparison is attached. The position relative to the solar disk and the accuracy of this peak remain undetermined. |

The [three flagged samples](evidence/tt-release-solar-horizons-1.1.0.json)
are Uranus in astronomical years −3000 and 5000 and Mars in year −1000.
The reader matches the authenticated event manifest SHA-256, body, exact
TT bracket and signed speed from the original TE02 rows. Another manifest
returns `unreviewed` even if it includes identical values. Other families
omit this field. The independent Boolean `solar_review` in the TT aspect
reader retains its existing meaning.

The [1.1.0 review](TT_RELEASE_1.1.0.md) describes the comparison and
tolerances. The reader preserves the original measurements and event counts.
Callers still need explicit consent to unreviewed data. Neither value
certifies accuracy, complete coverage or safe import.
