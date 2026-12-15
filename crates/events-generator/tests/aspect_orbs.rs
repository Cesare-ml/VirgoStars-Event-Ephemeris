/*
 * Common Public Attribution License Version 1.0 (CPAL-1.0).
 * Original Developer: Cesare-ml (VirgoStars project).
 * Copyright (c) 2026 Cesare-ml. All Rights Reserved.
 * See LICENSE, Exhibits A/B and NOTICE; provided AS IS.
 * Attribution: Powered by VirgoStars — https://www.virgostars.it/
 */
use virgostars_events_core::{BodyId, TimestampMicros};
use virgostars_events_generator::{
    aspects::{orbs::*, ExactAspectKind},
    GenerationError, LongitudeProvider, LongitudeSample, SearchWindow,
};

const DAY: i64 = 86_400_000_000;

struct Model<F>(F);

impl<F: Fn(f64) -> (f64, f64)> LongitudeProvider for Model<F> {
    fn sample(&self, body: &BodyId, at: TimestampMicros) -> Result<LongitudeSample, String> {
        let (position, speed) = if body.as_str() == "Mars" {
            (0.0, 0.0)
        } else {
            (self.0)(at.as_i64() as f64 / DAY as f64)
        };
        Ok(LongitudeSample {
            longitude_degrees: position.rem_euclid(360.0),
            longitude_speed_degrees_per_day: speed,
        })
    }
}

fn bodies() -> (BodyId, BodyId) {
    (
        BodyId::try_from("Mars").unwrap(),
        BodyId::try_from("Venus").unwrap(),
    )
}

fn window() -> SearchWindow {
    SearchWindow {
        start_us: 0,
        end_us: DAY,
        step_us: DAY,
        precision_us: 100_000,
    }
}

fn orb() -> AspectOrb {
    AspectOrb {
        aspect: ExactAspectKind::Conjunction,
        radius_degrees: 1.0,
    }
}

#[test]
fn both_directions_and_every_orientation_survive_wrap_and_pair_swap() {
    let (a, b) = bodies();
    for kind in ExactAspectKind::all() {
        let config = AspectOrb {
            aspect: kind,
            ..orb()
        };
        for target in [kind.degrees(), (360 - kind.degrees()) % 360] {
            for speed in [4.0, -4.0] {
                let model = Model(|d: f64| (f64::from(target) + speed * (d - 0.5), speed));
                let events =
                    aspect_orb_candidates(&model, &a, &b, window(), config, &mut 200).unwrap();
                assert_eq!(
                    events,
                    aspect_orb_candidates(&model, &b, &a, window(), config, &mut 200).unwrap()
                );
                assert_eq!(events.len(), 2);
                for (event, at, transition, motion) in [
                    (
                        &events[0],
                        DAY / 4,
                        OrbTransition::Entry,
                        OrbMotion::Applying,
                    ),
                    (
                        &events[1],
                        3 * DAY / 4,
                        OrbTransition::Exit,
                        OrbMotion::Separating,
                    ),
                ] {
                    assert_eq!(event.relative_target_degrees, target);
                    assert_eq!(event.transition, transition);
                    assert!(event.bracket_start_us <= at && event.bracket_end_us >= at);
                    assert_eq!(
                        aspect_orb_state(&model, &b, &a, TimestampMicros::new(at), config)
                            .unwrap()
                            .unwrap()
                            .motion,
                        motion
                    );
                }
                assert_eq!(
                    aspect_orb_state(&model, &a, &b, TimestampMicros::new(DAY / 2), config)
                        .unwrap()
                        .unwrap()
                        .motion,
                    OrbMotion::Exact
                );
                assert!(
                    aspect_orb_state(&model, &a, &b, TimestampMicros::new(0), config)
                        .unwrap()
                        .is_none()
                );
            }
        }
    }
}

#[test]
fn narrow_orb_inside_one_segment_is_not_lost_and_windows_are_half_open() {
    let (a, b) = bodies();
    let model = Model(|d: f64| (12.0 * d - 3.0, 12.0));
    let events = aspect_orb_candidates(&model, &a, &b, window(), orb(), &mut 100).unwrap();
    assert_eq!(events.len(), 2);
    for (event, at) in events.iter().zip([DAY / 6, DAY / 3]) {
        assert!(event.bracket_start_us <= at && at <= event.bracket_end_us);
        assert!(event.bracket_end_us - event.bracket_start_us <= window().precision_us);
    }
    let limited = SearchWindow {
        start_us: DAY / 6,
        end_us: DAY / 3,
        ..window()
    };
    let events = aspect_orb_candidates(&model, &a, &b, limited, orb(), &mut 100).unwrap();
    assert_eq!(events.len(), 1);
    assert_eq!(events[0].transition, OrbTransition::Entry);
    assert_eq!(events[0].bracket_start_us, DAY / 6);
}

#[test]
fn motion_reverses_inside_orb_without_perfecting_the_aspect() {
    let (a, b) = bodies();
    let model = Model(|d: f64| (0.5 + 8.0 * (d - 0.5).powi(2), 16.0 * (d - 0.5)));
    let events = aspect_orb_candidates(&model, &a, &b, window(), orb(), &mut 100).unwrap();
    assert_eq!(events.len(), 2);
    assert_eq!(events[0].transition, OrbTransition::Entry);
    assert_eq!(events[1].transition, OrbTransition::Exit);
    for (at, motion) in [
        (DAY / 4, OrbMotion::Applying),
        (DAY / 2, OrbMotion::Stationary),
        (3 * DAY / 4, OrbMotion::Separating),
    ] {
        assert_eq!(
            aspect_orb_state(&model, &a, &b, TimestampMicros::new(at), orb())
                .unwrap()
                .unwrap()
                .motion,
            motion
        );
    }
}

#[test]
fn off_grid_station_does_not_hide_entry_and_exit() {
    let (a, b) = bodies();
    let model = Model(|d: f64| (0.5 + 8.0 * (d - 0.4).powi(2), 16.0 * (d - 0.4)));
    let events = aspect_orb_candidates(&model, &a, &b, window(), orb(), &mut 100).unwrap();
    assert_eq!(events.len(), 2);
    for (event, at) in events.iter().zip([DAY * 15 / 100, DAY * 65 / 100]) {
        assert!(event.bracket_start_us <= at && at <= event.bracket_end_us);
    }
}

#[test]
fn ambiguous_boundaries_and_insufficient_evidence_fail_closed() {
    let (a, b) = bodies();
    let tangent = Model(|d: f64| (1.0 + (d - 0.5).powi(2), 2.0 * (d - 0.5)));
    let too_fast = Model(|d: f64| (50.0 * d, 50.0));
    let invalid = Model(|_: f64| (f64::NAN, 0.0));
    let constant = Model(|_: f64| (1.0, 0.0));
    fn scan(provider: &impl LongitudeProvider) -> Result<Vec<OrbCandidate>, GenerationError> {
        let (a, b) = bodies();
        aspect_orb_candidates(provider, &a, &b, window(), orb(), &mut 100)
    }
    assert_eq!(scan(&tangent), Err(GenerationError::AmbiguousAspectStep));
    assert_eq!(scan(&too_fast), Err(GenerationError::AmbiguousAspectStep));
    assert_eq!(scan(&constant), Err(GenerationError::AmbiguousAspectStep));
    assert_eq!(scan(&invalid), Err(GenerationError::InvalidSample));
    assert_eq!(
        aspect_orb_candidates(&constant, &a, &b, window(), orb(), &mut 1),
        Err(GenerationError::TooManySteps)
    );
    assert_eq!(
        aspect_orb_candidates(&constant, &a, &a, window(), orb(), &mut 10),
        Err(GenerationError::InvalidBodyPair)
    );
    for radius_degrees in [f64::NAN, f64::INFINITY, 0.0, -1.0, 60.0, 100.0] {
        let bad = AspectOrb {
            aspect: ExactAspectKind::Sextile,
            radius_degrees,
        };
        assert_eq!(
            aspect_orb_candidates(&constant, &a, &b, window(), bad, &mut 0),
            Err(GenerationError::InvalidAspectOrb)
        );
    }
}
