/*
 * Common Public Attribution License Version 1.0 (CPAL-1.0).
 * Original Developer: Cesare-ml (VirgoStars project).
 * Copyright (c) 2026 Cesare-ml. All Rights Reserved.
 * Powered by VirgoStars — https://www.virgostars.it/
 */
use virgostars_events_core::{point_relationships::LegacyOppositePair, BodyId, TimestampMicros};

fn body(name: &str) -> BodyId {
    BodyId::try_from(name).unwrap()
}

#[test]
fn matches_only_the_two_declared_legacy_pairs_in_either_order() {
    for pair in [
        LegacyOppositePair::TrueLunarNodes,
        LegacyOppositePair::OsculatingLunarApsides,
    ] {
        let (a, b) = pair.bodies();
        assert_eq!(
            LegacyOppositePair::from_legacy_names(&body(a), &body(b)),
            Some(pair)
        );
        assert_eq!(
            LegacyOppositePair::from_legacy_names(&body(b), &body(a)),
            Some(pair)
        );
        assert_eq!(
            LegacyOppositePair::from_legacy_names(&body(a), &body(a)),
            None
        );
        assert_eq!(
            LegacyOppositePair::from_legacy_names(&body(a), &body("Sun")),
            None
        );
    }
    assert_eq!(
        LegacyOppositePair::from_legacy_names(&body("True Node"), &body("true Node Sud")),
        None
    );
    assert_eq!(
        LegacyOppositePair::from_legacy_names(&body("mean Node"), &body("true Node Sud")),
        None
    );
}

#[test]
fn continuous_relation_is_declared_and_half_open_even_at_integer_limits() {
    let pair = LegacyOppositePair::TrueLunarNodes;
    let interval = pair
        .declared_over(
            TimestampMicros::new(i64::MIN),
            TimestampMicros::new(i64::MAX),
        )
        .unwrap();
    assert_eq!(interval.pair(), pair);
    assert_eq!(interval.start().as_i64(), i64::MIN);
    assert_eq!(interval.end().as_i64(), i64::MAX);
    assert!(interval.contains(TimestampMicros::new(i64::MIN)));
    assert!(interval.contains(TimestampMicros::new(0)));
    assert!(!interval.contains(TimestampMicros::new(i64::MAX)));
    assert!(pair
        .declared_over(TimestampMicros::new(7), TimestampMicros::new(7))
        .is_err());
    assert!(pair
        .declared_over(TimestampMicros::new(8), TimestampMicros::new(7))
        .is_err());
}
