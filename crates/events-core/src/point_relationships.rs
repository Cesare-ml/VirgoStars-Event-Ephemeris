/*
 * Common Public Attribution License Version 1.0 (CPAL-1.0).
 * Original Developer: Cesare-ml (VirgoStars project).
 * Copyright (c) 2026 Cesare-ml. All Rights Reserved.
 * See LICENSE, Exhibits A/B and NOTICE; provided AS IS.
 * Attribution: Powered by VirgoStars — https://www.virgostars.it/
 */
//! Explicit legacy-derived point relationships, separate from recorded events.
//!
//! Under the legacy convention the south true node is defined as the north
//! true node plus 180 degrees; the osculating perigee is similarly defined
//! from the osculating apogee. This is a statement about that convention,
//! not a measurement or proof that a position exists over any interval.

use crate::{BodyId, TimestampMicros};
use std::{error::Error, fmt};

/// A pair whose ecliptic longitudes are opposites by the legacy definition.
///
/// Construct or match this only when the caller explicitly uses that same
/// point convention. Other providers can use different definitions even if
/// their body names look similar.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum LegacyOppositePair {
    TrueLunarNodes,
    OsculatingLunarApsides,
}

impl LegacyOppositePair {
    /// Exact legacy identifiers, in stable order, without aliases.
    pub const fn bodies(self) -> (&'static str, &'static str) {
        match self {
            Self::TrueLunarNodes => ("true Node", "true Node Sud"),
            Self::OsculatingLunarApsides => ("osc. Apogee", "osc. Perigee"),
        }
    }

    /// Match an unordered pair against exact legacy identifiers.
    ///
    /// Matching names does not verify a provider's point convention or data.
    pub fn from_legacy_names(a: &BodyId, b: &BodyId) -> Option<Self> {
        [Self::TrueLunarNodes, Self::OsculatingLunarApsides]
            .into_iter()
            .find(|pair| {
                let (first, second) = pair.bodies();
                (a.as_str() == first && b.as_str() == second)
                    || (a.as_str() == second && b.as_str() == first)
            })
    }

    /// Express the caller-declared relationship over a half-open interval.
    ///
    /// The caller must establish that its source implements this convention
    /// and that both points are defined on the interval. No sample, coverage,
    /// time-scale conversion, ephemeris or astronomical accuracy is verified.
    pub fn declared_over(
        self,
        start: TimestampMicros,
        end: TimestampMicros,
    ) -> Result<DeclaredContinuousOpposition, InvalidInterval> {
        if start >= end {
            return Err(InvalidInterval);
        }
        Ok(DeclaredContinuousOpposition {
            pair: self,
            start,
            end,
        })
    }
}

/// A caller-declared continuous 180° relationship, not a discrete event.
///
/// The interval uses signed UTC/POSIX microseconds with no leap seconds;
/// its bounds are an assertion by the caller, not certified data coverage.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct DeclaredContinuousOpposition {
    pair: LegacyOppositePair,
    start: TimestampMicros,
    end: TimestampMicros,
}

impl DeclaredContinuousOpposition {
    pub const fn pair(self) -> LegacyOppositePair {
        self.pair
    }

    pub const fn start(self) -> TimestampMicros {
        self.start
    }

    pub const fn end(self) -> TimestampMicros {
        self.end
    }

    pub fn contains(self, at: TimestampMicros) -> bool {
        self.start <= at && at < self.end
    }
}

/// A declared interval must have a strictly earlier start than end.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct InvalidInterval;

impl fmt::Display for InvalidInterval {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str("continuous relationship requires a nonempty [start, end) interval")
    }
}

impl Error for InvalidInterval {}
