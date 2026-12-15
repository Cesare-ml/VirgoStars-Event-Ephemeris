/*
 * Common Public Attribution License Version 1.0 (CPAL-1.0).
 * Original Developer: Cesare-ml (VirgoStars project).
 * Copyright (c) 2026 Cesare-ml. All Rights Reserved.
 * See LICENSE, Exhibits A/B and NOTICE; provided AS IS.
 * Attribution: Powered by VirgoStars — https://www.virgostars.it/
 */
//! Optional, caller-configured longitudinal aspect orbs. Independent of exact
//! aspect searches, archive events and any particular astrological tradition.

use super::{
    sample_pair, sample_pair_with_budget, short_delta, signed_residual, targets, ExactAspectKind,
    PairSample, MAX_RELATIVE_STEP_DEGREES, MICROS_PER_DAY,
};
use crate::{
    midpoint, needs_refinement, next_time, GenerationError, LongitudeProvider, SearchWindow,
};
use virgostars_events_core::{BodyId, TimestampMicros};

/// One symmetric angular radius for both orientations of one aspect.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct AspectOrb {
    pub aspect: ExactAspectKind,
    pub radius_degrees: f64,
}

impl AspectOrb {
    fn validate(self) -> Result<(), GenerationError> {
        let limit = match self.aspect {
            ExactAspectKind::Conjunction | ExactAspectKind::Opposition => 180.0,
            ExactAspectKind::Sextile | ExactAspectKind::Trine => 60.0,
            ExactAspectKind::Square => 90.0,
        };
        if !(self.radius_degrees > 0.0 && self.radius_degrees < limit) {
            return Err(GenerationError::InvalidAspectOrb);
        }
        Ok(())
    }

    fn orientations(self) -> impl Iterator<Item = u16> {
        targets()
            .into_iter()
            .filter_map(move |(kind, target)| (kind == self.aspect).then_some(target))
    }
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum OrbMotion {
    Applying,
    Separating,
    Exact,
    Stationary,
}

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct OrbState {
    pub relative_target_degrees: u16,
    pub signed_offset_degrees: f64,
    pub motion: OrbMotion,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum OrbTransition {
    Entry,
    Exit,
}

#[derive(Clone, Debug, PartialEq)]
pub struct OrbCandidate {
    pub body_a: BodyId,
    pub body_b: BodyId,
    pub orb: AspectOrb,
    pub relative_target_degrees: u16,
    pub bracket_start_us: i64,
    pub bracket_end_us: i64,
    pub transition: OrbTransition,
}

fn pair<'a>(a: &'a BodyId, b: &'a BodyId) -> Result<(&'a BodyId, &'a BodyId), GenerationError> {
    match a.as_str().cmp(b.as_str()) {
        std::cmp::Ordering::Less => Ok((a, b)),
        std::cmp::Ordering::Greater => Ok((b, a)),
        std::cmp::Ordering::Equal => Err(GenerationError::InvalidBodyPair),
    }
}

/// Return None outside the orb. Both boundaries are included. Applying means
/// decreasing absolute separation from the target at this instant. It does
/// not predict that an exact aspect will occur before the next reversal.
pub fn aspect_orb_state<P: LongitudeProvider>(
    provider: &P,
    body_a: &BodyId,
    body_b: &BodyId,
    at: TimestampMicros,
    orb: AspectOrb,
) -> Result<Option<OrbState>, GenerationError> {
    orb.validate()?;
    let (a, b) = pair(body_a, body_b)?;
    let sample = sample_pair(provider, a, b, at.as_i64())?;
    for target in orb.orientations() {
        let offset = signed_residual(sample.separation, target);
        if offset.abs() <= orb.radius_degrees {
            let motion = if offset == 0.0 {
                OrbMotion::Exact
            } else if sample.relative_speed == 0.0 {
                OrbMotion::Stationary
            } else if offset.is_sign_positive() == sample.relative_speed.is_sign_positive() {
                OrbMotion::Separating
            } else {
                OrbMotion::Applying
            };
            return Ok(Some(OrbState {
                relative_target_degrees: target,
                signed_offset_degrees: offset,
                motion,
            }));
        }
    }
    Ok(None)
}

#[derive(Clone, Copy)]
struct Probe {
    at: i64,
    sample: PairSample,
}

impl Probe {
    fn distance(self, target: u16, edge: f64) -> f64 {
        short_delta(edge, signed_residual(self.sample.separation, target))
    }
}

struct Scan<'a, P> {
    provider: &'a P,
    a: &'a BodyId,
    b: &'a BodyId,
    orb: AspectOrb,
    precision_us: i64,
    budget: &'a mut usize,
    found: Vec<OrbCandidate>,
}

impl<P: LongitudeProvider> Scan<'_, P> {
    fn probe(&mut self, at: i64) -> Result<Probe, GenerationError> {
        let sample = sample_pair_with_budget(self.provider, self.a, self.b, at, Some(self.budget))?;
        Ok(Probe { at, sample })
    }

    fn segment(&mut self, start: Probe, end: Probe, depth: u8) -> Result<(), GenerationError> {
        let delta = short_delta(start.sample.separation, end.sample.separation);
        let speeds = [start.sample.relative_speed, end.sample.relative_speed];
        let days = (end.at as i128 - start.at as i128) as f64 / MICROS_PER_DAY;
        let sweep = delta.abs().max(speeds[0].abs().max(speeds[1].abs()) * days);
        if sweep >= MAX_RELATIVE_STEP_DEGREES {
            return Err(GenerationError::AmbiguousAspectStep);
        }
        let increasing = delta > 0.0;
        let reversal = speeds
            .iter()
            .any(|&speed| speed != 0.0 && (delta == 0.0 || (speed > 0.0) != increasing));
        // Inspect every coarse midpoint, then subdivide observed reversals.
        if (depth == 0 || reversal)
            && needs_refinement(start.at, end.at, self.precision_us)
            && depth < 8
        {
            let mid = self.probe(midpoint(start.at, end.at))?;
            self.segment(start, mid, depth + 1)?;
            return self.segment(mid, end, depth + 1);
        }
        if reversal {
            // An off-grid speed reversal can be safely kept separate from
            // a detected crossing only under our sampled sweep assumption.
            // Fail if either edge is reachable, or position contradicts
            // both speeds without any evidence of an intervening station.
            if !super::opposite_nonzero_signs(speeds[0], speeds[1])
                || self.orb.orientations().any(|target| {
                    [start, end].iter().any(|p| {
                        (signed_residual(p.sample.separation, target).abs()
                            - self.orb.radius_degrees)
                            .abs()
                            <= sweep
                    })
                })
            {
                return Err(GenerationError::AmbiguousAspectStep);
            }
            return Ok(());
        }
        for target in self.orb.orientations() {
            // A whole narrow orb can fit inside a single step. Check each
            // boundary independently, even when both endpoints are outside.
            for edge in [-self.orb.radius_degrees, self.orb.radius_degrees] {
                let first = start.distance(target, edge);
                let last = end.distance(target, edge);
                if first == 0.0 && (start.sample.relative_speed == 0.0 || delta == 0.0) {
                    return Err(GenerationError::AmbiguousAspectStep);
                }
                let crossed = if increasing {
                    first <= 0.0 && last > 0.0
                } else {
                    first >= 0.0 && last < 0.0
                };
                if !crossed || delta == 0.0 {
                    continue;
                }
                let mut left = start.at;
                let mut right = if first == 0.0 { left } else { end.at };
                while needs_refinement(left, right, self.precision_us) {
                    let mid = self.probe(midpoint(left, right))?;
                    let distance = mid.distance(target, edge);
                    if distance < first.min(last)
                        || distance > first.max(last)
                        || (mid.sample.relative_speed != 0.0
                            && (mid.sample.relative_speed > 0.0) != increasing)
                    {
                        return Err(GenerationError::AmbiguousAspectStep);
                    }
                    if distance == 0.0 {
                        if mid.sample.relative_speed == 0.0 {
                            return Err(GenerationError::AmbiguousAspectStep);
                        }
                        left = mid.at;
                        right = mid.at;
                    } else if (distance > 0.0) == increasing {
                        right = mid.at;
                    } else {
                        left = mid.at;
                    }
                }
                self.found.push(OrbCandidate {
                    body_a: self.a.clone(),
                    body_b: self.b.clone(),
                    orb: self.orb,
                    relative_target_degrees: target,
                    bracket_start_us: left,
                    bracket_end_us: right,
                    transition: if (edge < 0.0) == increasing {
                        OrbTransition::Entry
                    } else {
                        OrbTransition::Exit
                    },
                });
            }
        }
        Ok(())
    }
}

/// Scan [start, end) in UTC/POSIX microseconds. The budget counts pairs
/// of simultaneous samples. Both edges are searched independently, with
/// a midpoint check and at most eight subdivisions at observed reversals.
/// A sampled stationary boundary or unordered brackets fail as ambiguous.
/// Finite sampling cannot exclude additional unseen crossings.
pub fn aspect_orb_candidates<P: LongitudeProvider>(
    provider: &P,
    body_a: &BodyId,
    body_b: &BodyId,
    window: SearchWindow,
    orb: AspectOrb,
    remaining_probes: &mut usize,
) -> Result<Vec<OrbCandidate>, GenerationError> {
    window.validate()?;
    orb.validate()?;
    let (a, b) = pair(body_a, body_b)?;
    let mut scan = Scan {
        provider,
        a,
        b,
        orb,
        precision_us: window.precision_us,
        budget: remaining_probes,
        found: Vec::new(),
    };
    let mut start = scan.probe(window.start_us)?;
    while start.at < window.end_us {
        let end = scan.probe(next_time(start.at, window))?;
        scan.segment(start, end, 0)?;
        start = end;
    }
    scan.found.sort_by_key(|event| event.bracket_start_us);
    if scan
        .found
        .windows(2)
        .any(|events| events[0].bracket_end_us >= events[1].bracket_start_us)
    {
        return Err(GenerationError::AmbiguousAspectStep);
    }
    Ok(scan.found)
}
