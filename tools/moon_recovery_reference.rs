/*
 * SPDX-License-Identifier: CPAL-1.0
 * Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
 */
//! Offline development-only comparison against VirgoStars-Ephemeris.
use std::io::{self, BufRead};
use virgostars_ephemeris_core::{
    apparent_ecliptic_of_date::{
        experimental_long_term_apparent_direct_obliquity as apparent, tdb_to_tt_jd,
    },
    de441::{Body, De441, JulianDateTdb},
};

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let path = std::env::args().nth(1).ok_or("missing kernel")?;
    let mut eph = De441::open(path)?;
    let mut n = 0;
    let mut max = [0.0_f64; 2];
    let mut failures = [0; 2];
    let mut total = [0; 2];
    for line in io::stdin().lock().lines() {
        let line = line?;
        let fields = line
            .split_whitespace()
            .map(str::parse::<f64>)
            .collect::<Result<Vec<_>, _>>()?;
        let &[start, end, degrees, phase] = fields.as_slice() else {
            return Err("invalid row".into());
        };
        let idx = usize::from(phase == 1.);
        let mut offset = |tt: f64| -> Result<f64, Box<dyn std::error::Error>> {
            let time = JulianDateTdb(tt + (tt - tdb_to_tt_jd(tt)?));
            let moon = apparent(&mut eph, Body::Moon, time)?.longitude_deg;
            let sun = if idx == 1 {
                apparent(&mut eph, Body::Sun, time)?.longitude_deg
            } else {
                0.
            };
            let delta = (moon - sun - degrees + 180.).rem_euclid(360.) - 180.;
            if !delta.is_finite() {
                return Err("invalid angle".into());
            }
            Ok(delta)
        };
        let residual = offset((start + end) / 2.)?.abs() * 3600.;
        let left = offset(start - 120. / 86400.)?;
        let right = offset(end + 120. / 86400.)?;
        if left >= 0. || right <= 0. || residual > 1. {
            failures[idx] += 1;
        }
        total[idx] += 1;
        max[idx] = max[idx].max(residual);
        n += 1;
    }
    if n == 0 {
        return Err("empty sample".into());
    }
    println!("{{\"count\":{total:?},\"max_arcsec\":{max:?},\"outside_limits\":{failures:?}}}");
    Ok(())
}
