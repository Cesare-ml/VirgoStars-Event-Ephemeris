/*
 * Common Public Attribution License Version 1.0 (CPAL-1.0).
 * Original Developer: Cesare-ml (VirgoStars project).
 * Copyright (c) 2026 Cesare-ml. All Rights Reserved.
 * Powered by VirgoStars — https://www.virgostars.it/
 */
//! Synthetic permanent opposition is not an isolated crossing or a proof of absence.
use virgostars_events_core::{BodyId, TimestampMicros};
use virgostars_events_generator::{
    aspects::{
        classified_aspect_search, exact_aspect_candidates, potential_aspect_tangencies,
        AspectPointConvention, ClassifiedAspectSearch,
    },
    LongitudeProvider, LongitudeSample, SearchWindow,
};

const DAY: i64 = 86_400_000_000;

struct OppositePoints;
impl LongitudeProvider for OppositePoints {
    fn sample(&self, body: &BodyId, at: TimestampMicros) -> Result<LongitudeSample, String> {
        let base = at.as_i64() as f64 / DAY as f64;
        let opposite = matches!(body.as_str(), "true Node Sud" | "osc. Perigee");
        Ok(LongitudeSample {
            longitude_degrees: (base + if opposite { 180.0 } else { 0.0 }).rem_euclid(360.0),
            longitude_speed_degrees_per_day: 1.0,
        })
    }
}

struct FailingProvider;
impl LongitudeProvider for FailingProvider {
    fn sample(&self, _: &BodyId, _: TimestampMicros) -> Result<LongitudeSample, String> {
        Err("provider must not be consulted for a declaration".into())
    }
}

#[test]
fn explicit_legacy_convention_returns_interval_without_sampling() {
    let window = SearchWindow {
        start_us: -DAY,
        end_us: DAY,
        step_us: DAY,
        precision_us: 1_000_000,
    };
    for (first, second) in [
        ("true Node", "true Node Sud"),
        ("osc. Apogee", "osc. Perigee"),
    ] {
        let mut budget = 0;
        let result = classified_aspect_search(
            &FailingProvider,
            &body(first),
            &body(second),
            window,
            AspectPointConvention::LegacyDerivedOpposites,
            0,
            &mut budget,
        )
        .unwrap();
        match result {
            ClassifiedAspectSearch::DeclaredContinuousOpposition(relation) => {
                assert_eq!(relation.start().as_i64(), -DAY);
                assert_eq!(relation.end().as_i64(), DAY);
                assert_eq!(budget, 0);
            }
            _ => panic!("expected declared continuous relationship"),
        }
        let mut budget = 10;
        assert!(classified_aspect_search(
            &FailingProvider,
            &body(first),
            &body(second),
            window,
            AspectPointConvention::ProviderDefined,
            1,
            &mut budget
        )
        .is_err());
    }
}

#[test]
fn unrelated_or_same_named_points_are_not_declared_continuous() {
    let window = SearchWindow {
        start_us: 0,
        end_us: DAY,
        step_us: DAY,
        precision_us: 1_000_000,
    };
    let mut budget = 10;
    assert!(classified_aspect_search(
        &FailingProvider,
        &body("Sun"),
        &body("true Node"),
        window,
        AspectPointConvention::LegacyDerivedOpposites,
        1,
        &mut budget
    )
    .is_err());
    assert!(classified_aspect_search(
        &FailingProvider,
        &body("true Node"),
        &body("true Node"),
        window,
        AspectPointConvention::LegacyDerivedOpposites,
        1,
        &mut budget
    )
    .is_err());
}

fn body(name: &str) -> BodyId {
    BodyId::try_from(name).unwrap()
}

#[test]
fn continuously_opposite_points_are_not_invented_as_discrete_events() {
    let window = SearchWindow {
        start_us: 0,
        end_us: 10 * DAY,
        step_us: DAY,
        precision_us: 1_000_000,
    };
    for (first, second) in [
        ("true Node", "true Node Sud"),
        ("osc. Apogee", "osc. Perigee"),
    ] {
        let a = BodyId::try_from(first).unwrap();
        let b = BodyId::try_from(second).unwrap();
        assert!(exact_aspect_candidates(&OppositePoints, &a, &b, window)
            .unwrap()
            .is_empty());
        assert!(
            potential_aspect_tangencies(&OppositePoints, &a, &b, window, 0.001)
                .unwrap()
                .is_empty()
        );
    }
    // These empty crossing lists do not mean opposition is absent: the
    // relation is continuous and needs a distinct interval representation.
}
