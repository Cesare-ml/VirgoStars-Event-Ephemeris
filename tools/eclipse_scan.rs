/*
 * The contents of this file are subject to the Common Public Attribution
 * License Version 1.0 (the "License"); you may not use this file except in
 * compliance with the License. You may obtain a copy at
 * https://opensource.org/license/CPAL-1.0.
 *
 * The Original Code is VirgoStars-Event-Ephemeris source code.
 * The Original Developer and Initial Developer is Cesare-ml (VirgoStars project).
 * Copyright (c) 2026 Cesare-ml. All Rights Reserved.
 * Distributed on an "AS IS" basis, WITHOUT WARRANTY OF ANY KIND.
 * See repository LICENSE (Exhibits A and B) and NOTICE.
 *
 * Attribution: Powered by VirgoStars — https://www.virgostars.it/
 */
//! Developer-only TT scan. Build with generate_eclipses.py against the pinned
//! VirgoStars-Ephemeris source. The pure geometry routines use the time
//! parameter of the supplied position function, here JD TT throughout.

use std::{env, fs::File, thread};
use virgostars_ephemeris_core::{
    apparent_ecliptic_of_date::tdb_to_tt_jd,
    de441::{Body, De441, JulianDateTdb},
    earth_orientation::{
        experimental_extrapolated_nutation, iau2006_bias_precession_matrix, matrix_multiply as mul,
        matrix_vector_multiply as rotate, x_rotation, z_rotation,
    },
    eclipse::{next_lunar_eclipse, SunMoon},
    experimental_analytic_apparent::experimental_analytic_apparent_icrf_refined as apparent,
    long_term_precession::{experimental_direct_obliquity, mean_date_matrices},
    solar_eclipse::next_solar_eclipse,
};

type Problem = Box<dyn std::error::Error>;

fn positions(eph: &mut De441<File>, tt: f64) -> Result<SunMoon, Problem> {
    // Invert the provider's leading periodic term for the kernel epoch.
    let tdb = JulianDateTdb(tt + (tt - tdb_to_tt_jd(tt)?));
    let mean = mean_date_matrices(tt)?.0;
    let bias = iau2006_bias_precession_matrix(2451545.0)?;
    let eps = experimental_direct_obliquity(tt)?;
    let nut = experimental_extrapolated_nutation(tt)?;
    let to_true = mul(
        x_rotation(-eps - nut.d_epsilon_rad),
        mul(z_rotation(-nut.d_psi_rad), x_rotation(eps)),
    );
    let rotation = mul(to_true, mul(mean, bias));
    let mut vector = |body| -> Result<_, Problem> {
        Ok(rotate(rotation, apparent(eph, body, tdb)?.position_km))
    };
    Ok(SunMoon {
        sun_km: vector(Body::Sun)?,
        moon_km: vector(Body::Moon)?,
    })
}

fn january(year: i32) -> f64 {
    let days = 365 * year + (year + 3).div_euclid(4) - (year + 99).div_euclid(100)
        + (year + 399).div_euclid(400);
    1721059.5 + f64::from(days)
}

fn field(value: Option<f64>) -> String {
    value.map(|x| x.to_string()).unwrap_or_default()
}

fn scan(kernel: &str, from: i32, until: i32, solar: bool, backward: bool) {
    let mut eph = De441::open(kernel).expect("DE441");
    let begin = january(from);
    let end = january(until);
    let mut at = if backward { end + 0.1 } else { begin - 0.1 };
    loop {
        let input = |tt| positions(&mut eph, tt);
        let (family, kind, max, outer, inner, core, magnitude, penumbral) = if solar {
            let r = next_solar_eclipse(input, at, 400.0, backward)
                .unwrap_or_else(|e| panic!("solar at {at}: {e}"));
            (
                "solar",
                format!("{:?}", r.kind),
                r.maximum_ut,
                (r.partial_begin_ut, r.partial_end_ut),
                (r.total_begin_ut, r.total_end_ut),
                (r.center_begin_ut, r.center_end_ut),
                None,
                None,
            )
        } else {
            let r = next_lunar_eclipse(input, at, 400.0, backward)
                .unwrap_or_else(|e| panic!("lunar at {at}: {e}"));
            (
                "lunar",
                format!("{:?}", r.kind),
                r.maximum_ut,
                (r.penumbral_begin_ut, r.penumbral_end_ut),
                (r.partial_begin_ut, r.partial_end_ut),
                (r.total_begin_ut, r.total_end_ut),
                Some(r.umbral_magnitude),
                Some(r.penumbral_magnitude),
            )
        };
        if (backward && max < begin) || (!backward && max >= end) {
            break;
        }
        assert!(if backward { max < at } else { max > at });
        if (begin..end).contains(&max) {
            println!(
                "{family},{kind},{max},{},{},{},{},{},{},{},{}",
                outer.0,
                outer.1,
                field(inner.0),
                field(inner.1),
                field(core.0),
                field(core.1),
                field(magnitude),
                field(penumbral)
            );
        }
        // Exclude the last maximum on the next search without depending
        // on exact floating-point convergence of a second minimization.
        at = max + if backward { -1.0 } else { 1.0 };
    }
}

fn main() {
    let args: Vec<_> = env::args().skip(1).collect();
    let kernel = &args[0];
    let start: i32 = args[1].parse().unwrap();
    let stop: i32 = args[2].parse().unwrap();
    let workers: usize = args[3].parse().unwrap();
    let reverse = args[4] == "reverse";
    assert!(-5000 <= start && start < stop && stop <= 5001 && (1..=64).contains(&workers));
    thread::scope(|scope| {
        for worker in 0..workers {
            scope.spawn(move || {
                let mut index = 0;
                for from in (start..stop).step_by(50) {
                    let until = (from + 50).min(stop);
                    for solar in [true, false] {
                        if index % workers == worker {
                            // Stay within the epoch guard near astronomical year 5001.
                            scan(kernel, from, until, solar, reverse || until >= 4999);
                        }
                        index += 1;
                    }
                }
            });
        }
    });
}
