# Rust candidate generation for aspects, speed peaks and latitude

The development crate `virgostars-events-generator` includes the Rust
detectors and synthetic tests from [#36](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/pull/36)
(`fa7efb4`) and [#37](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/pull/37)
(`b467b7d`), with additional checks described below. The CLI and library
accept externally supplied positions. The offline readers never call them.
These searches have no write path to P0, SQL or the [TT catalog](TT_EVENT_MVP.md).

## Search conventions

Supply a `SearchWindow` with integer UTC/POSIX microseconds, positive
`step_us` and `precision_us`, and at most 100,000 coarse steps. Search
membership uses `[start_us, end_us)`. Event searches may sample the exclusive
end to bracket an earlier crossing. Returned brackets include both bounds.
For peaks and tangencies, scan with additional context on both sides because
endpoints alone cannot demonstrate a local extremum. The resolution
describes the candidate bracket and makes no claim about physical accuracy.

| Rust module | API and interpretation |
| --- | --- |
| [aspects](../crates/events-generator/src/aspects.rs) | `exact_aspect_candidates` scans canonical pairs in body-name order. Relative longitude B−A reaches 0°, ±60°, ±90°, ±120° or 180°. Each step must have a relative displacement and estimated sweep below 30°. `adaptive_exact_aspect_scan` checks midpoints and refines risky intervals. |
| [speed_extrema](../crates/events-generator/src/speed_extrema.rs) | `speed_extremum_candidates` finds positive local maxima of longitudinal speed and negative local minima during retrograde motion. `adaptive_speed_extrema_scan` additionally samples quarter points and suspicious subintervals. |
| [latitude_crossings](../crates/events-generator/src/latitude_crossings.rs) | `ecliptic_plane_crossing_candidates` finds sign changes of geocentric ecliptic latitude β. `latitude_station_candidates` finds reversals of signed dβ/dt. A zero at the window start lacks left-hand context and raises an ambiguity error. Adaptive variants check quarter points. |
| [latitude_extrema](../crates/events-generator/src/latitude_extrema.rs) | `latitude_speed_extremum_candidates` and `adaptive_latitude_speed_extrema_scan` find positive northward maxima and negative southward minima of signed dβ/dt. |

Use the same `LongitudeProvider` for both bodies. Supply a separate
`LatitudeProvider` for β and its signed derivative. Both use degrees and
degrees per day. These latitude events differ from the TT catalog's
Sun-relative `latitude_synod_phase` series.

Adaptive depth ranges from 1 to 8. Supply a mutable probe budget. Each
aspect probe samples both bodies at one instant. The other detectors count
individual samples. Budget exhaustion aborts the scan. Angular calculations
preserve the sign of very small residuals. The adaptive aspect scanner
subdivides equal positions with nonzero motion and rejects unresolved
oscillations. Interior hits that appear flat at the requested precision
also fail. The peak refiners require locally unimodal behavior and reject
observed flat tops. Finite sampling can still miss short events.

Use `potential_aspect_tangencies` for separate warnings at relative
stations, with a threshold between 0 and 0.01 degrees. To declare a
[continuous legacy opposition](CONTINUOUS_POINT_RELATIONSHIPS.md), call
`classified_aspect_search` with `AspectPointConvention::LegacyDerivedOpposites`.
Only the designated opposite-point pairs take this path. The declaration
consumes no provider samples and creates no discrete timestamps.

## Optional aspect orbs

The [orb scanner](../crates/events-generator/src/aspects/orbs.rs) takes an
explicit `AspectOrb { aspect, radius_degrees }`. Use a finite, positive
radius strictly below 60° for a sextile or trine, 90° for a square, and
180° for a conjunction or opposition. These bounds keep the two orientations
of a single aspect disjoint. Call separately for each desired aspect.

`aspect_orb_state` returns `None` outside the radius. Inside or on its
boundary the signed offset uses B−A in canonical body-name order. A zero
offset means `Exact`. Otherwise zero relative speed means `Stationary`.
Opposite offset and speed signs indicate `Applying` and matching signs
indicate `Separating`. A reversal can occur before exact contact.

`aspect_orb_candidates` reports `Entry` and `Exit` crossings in chronological
order. It checks both edges, including when a narrow orb fits inside one
step. It samples midpoints and subdivides apparent reversals up to eight
levels. An unresolved turn near an edge, a stationary boundary, overlapping
brackets or a step with an estimated sweep of 30° or more raises an error.
Sweep estimates use the observed displacement and endpoint relative speeds.
These are sampling heuristics and require separate reference checks. Starting
inside an orb does not generate an artificial entry. This API has no effect
on the stored exact aspects or their timestamps.

## Numerical comparison

`speed_crosscheck::crosscheck_speed_extremum` compares signed speed,
longitude secant and acceleration using the same provider. A wrong sign
contradicts the proposed direction regardless of the tolerance.
`speed_provider_compare::compare_speed_extrema_providers` compares two scans
and reports unmatched peaks and signed residuals.

For latitude, run the following command to see all required options.

```sh
cargo run --locked -p virgostars-events-generator --bin vseph-compare-latitudes -- --help
```

Provide two trusted local executables that implement the
[JSON-lines protocol](../crates/events-generator/src/provider_process.rs).
The [synthetic provider](../crates/events-generator/tests/fixtures/mock_latitude_provider.rs)
illustrates the initial `virgostars.latitude.v1` identity and one reply per
request. Timestamps are decimal strings. The CLI requires matching frame,
plane, positional corrections, time scales and speed definitions. Provider
identity fields are self-reported. Use an external execution deadline for
unresponsive providers. After EOF each provider must exit successfully
within five seconds without extra output.

Modes are `samples`, `events` and `both`. Each provider receives separate
sample and event budgets in `both` mode. The event budget covers all three
latitude searches. Exit code 0 indicates no observed disagreement, 1
indicates differences documented in the JSON report, and 2 indicates a
failed comparison with no report. A clean comparison leaves independence,
accuracy, coverage and import approval unset or false.

## Validation scope

The Rust tests exercise synthetic providers, including wraparound,
retrograde repeats, hidden oscillation, ambiguous plateaus, malformed
samples, numerical overflow, provider failures and late errors on exit.
No independent astronomical validation or full-interval coverage review
was performed for these detectors. Real event acceptance requires an
independent reference, matching conventions, recorded provenance and
reviewed tolerances. The distributed TT manifests remain unchanged.
