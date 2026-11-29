# Declared continuous point relationships

The historical backend defines `true Node Sud` from `true Node` by adding
180 degrees and `osc. Perigee` from `osc. Apogee` in the same way. Under this
particular point convention, both pairs have a continuous 180-degree
relationship in geocentric ecliptic longitude wherever the defining points
exist. There is no isolated opposition instant to search for. The sign or
frame of a calculated position and the existence and accuracy of underlying
ephemeris data remain separate questions.

The Rust core offers an explicitly declared relationship with a half-open
`[start, end)` interval in signed UTC/POSIX microseconds. It is not a recorded
event, and it does not imply that a provider supports the entire interval.
`LegacyOppositePair::from_legacy_names` recognizes the exact source labels
in either order, but matching text alone never verifies the provider's point
definitions. Choose this convention only after establishing those definitions
and independently determining the interval on which the points are available.
This is especially important for dates before UTC; the API performs no UT1,
TT or TDB conversion and does not support leap seconds.

```rust
use virgostars_events_core::{
    point_relationships::LegacyOppositePair, TimestampMicros,
};

let declared = LegacyOppositePair::TrueLunarNodes
    .declared_over(TimestampMicros::new(0), TimestampMicros::new(1_000_000))?;
assert!(declared.contains(TimestampMicros::new(0)));
assert!(!declared.contains(TimestampMicros::new(1_000_000)));
# Ok::<(), Box<dyn std::error::Error>>(())
```

The source-tree Python and Node collection APIs also offer an explicitly
opted-in pair query. For example, after opening a collection with an explicit
UTC/POSIX assumption:

```python
outcome = collection.classify_pair(
    0, 1_000_000, body_a="true Node", body_b="true Node Sud",
    aspect="opposition", convention="legacy_derived_opposites")
assert outcome["classification"] == "declared_continuous_opposition"
assert outcome["coverage_reviewed"] is False
```

Node/TypeScript provides `classifyPairBetweenMicros` with `bodyA`, `bodyB`,
`aspect` and the same explicit `convention`. The return is a discriminated
union: either a caller-declared continuous opposition with the requested
half-open bounds or `recorded_events` containing the ordinary authenticated
collection result. Both APIs require a specific aspect and two body names.
An exact opposite pair is continuous only when the requested aspect is
opposition. Other pairs and aspects return the recorded-event query. The
continuous branch is independent of archive contents and does not verify the
source definitions, existence of positions, or data coverage. Existing raw
`between` / `getAspectsBetweenMicros` queries remain unchanged and can still
return any recorded rows for these pairs. These APIs are source-tree features;
their presence here does not mean they are in any published package.

The declaration does not sample an ephemeris, confirm coverage or compare
alternative conventions. An empty list of discrete events alone does not
establish either the presence or absence of the continuous relationship.
The experimental candidate generator in PR #36 is not integrated with this
declaration yet and is not approved for dataset generation.
