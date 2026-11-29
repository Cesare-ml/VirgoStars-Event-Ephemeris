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

This representation does not query an archive, sample an ephemeris, suppress
events automatically, confirm coverage or compare alternative conventions.
Applications must decide separately how to present continuous states and
recorded exact-event lists. An empty list of discrete events alone does not
establish either the presence or absence of the continuous relationship.
The experimental candidate generator's `classified_aspect_search` accepts
an explicit `LegacyDerivedOpposites` convention and returns this declared
interval without sampling for the matching pairs. With `ProviderDefined`,
or for other pairs, it invokes the adaptive discrete candidate scanner. The
choice is the caller's assertion, not an automatic provider verification;
the interval branch intentionally uses no probes and does not validate
provider coverage. The generator is not approved for dataset generation.
