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
//! Developer-only replacement for solar contact and kind calculation.
//! Retain the original apparent position convention and TT maxima.
use std::{
    env,
    fs::File,
    io::{self, BufRead},
    thread,
};
use virgostars_ephemeris_core::{
    apparent_ecliptic_of_date::tdb_to_tt_jd,
    de441::{Body, De441, JulianDateTdb},
    earth_orientation::{
        experimental_extrapolated_nutation, iau2006_bias_precession_matrix, matrix_multiply as mul,
        matrix_vector_multiply as rotate, x_rotation, z_rotation,
    },
    experimental_analytic_apparent::experimental_analytic_apparent_icrf_refined as apparent,
    long_term_precession::{experimental_direct_obliquity, mean_date_matrices},
};

const A: f64 = 6378.137;
const B: f64 = A * (1. - 1. / 298.257223563);
const SUN: f64 = 696000.;
const MOON: f64 = 1738.15;
type V = [f64; 3];

fn positions(eph: &mut De441<File>, tt: f64) -> (V, V) {
    let tdb = JulianDateTdb(tt + (tt - tdb_to_tt_jd(tt).unwrap()));
    let mean = mean_date_matrices(tt).unwrap().0;
    let bias = iau2006_bias_precession_matrix(2451545.).unwrap();
    let eps = experimental_direct_obliquity(tt).unwrap();
    let n = experimental_extrapolated_nutation(tt).unwrap();
    let nut = mul(
        x_rotation(-eps - n.d_epsilon_rad),
        mul(z_rotation(-n.d_psi_rad), x_rotation(eps)),
    );
    let frame = mul(nut, mul(mean, bias));
    let mut pos = |body| rotate(frame, apparent(eph, body, tdb).unwrap().position_km);
    (pos(Body::Sun), pos(Body::Moon))
}

fn dot(a: V, b: V) -> f64 {
    a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
}
fn sub(a: V, b: V) -> V {
    [a[0] - b[0], a[1] - b[1], a[2] - b[2]]
}
fn times(a: V, b: f64) -> V {
    [a[0] * b, a[1] * b, a[2] * b]
}
fn unit(v: V) -> V {
    times(v, 1. / dot(v, v).sqrt())
}
fn elliptical(v: V) -> V {
    [v[0] / A, v[1] / A, v[2] / B]
}
fn transverse(v: V, u: V) -> V {
    sub(v, times(u, dot(v, u)))
}

struct Cone {
    u: V,
    w: V,
    outer: f64,
    inner: f64,
    zp: f64,
    zu: f64,
    z0: f64,
    half2: f64,
}

impl Cone {
    fn new((sun, moon): (V, V)) -> Self {
        let v = sub(sun, moon);
        let d = dot(v, v).sqrt();
        let u = unit(v);
        let w = transverse(moon, u);
        let z = dot(moon, u);
        assert!(z > 0.);
        let zp = z + d * MOON / (SUN + MOON);
        let zu = z - d * MOON / (SUN - MOON);
        let slope = |r: f64| r / (d * d - r * r).sqrt();
        let (p, q) = (elliptical(u), elliptical(w));
        let z0 = -dot(p, q) / dot(p, p);
        let half2 = z0 * z0 + (1. - dot(q, q)) / dot(p, p);
        Self {
            u,
            w,
            outer: slope(SUN + MOON),
            inner: slope(SUN - MOON),
            zp,
            zu,
            z0,
            half2,
        }
    }

    // At tangency, the projected center offset minus the projected
    // ellipsoid support point is parallel to unit transverse normal n.
    // The isotropic part of the support point is also parallel to n.
    // Subtract only the flattening term before renormalizing, keeping
    // the iteration well scaled even for a nearly zero radius cone.
    fn overlap(&self, slope: f64, apex: f64) -> f64 {
        let mut n = unit(self.w);
        let e = A * A - B * B;
        for _ in 0..16 {
            let g = sub(n, times(self.u, slope));
            let h = (A * A * dot(g, g) - e * g[2] * g[2]).sqrt();
            let delta = transverse([0., 0., -e * g[2] / h], self.u);
            let next = unit(sub(self.w, delta));
            let distance = sub(next, n);
            if dot(distance, distance) < 1e-27 {
                return slope * apex + h - dot(n, self.w);
            }
            n = next;
        }
        panic!("no convergence at a solar contact");
    }

    fn margin(&self, phase: usize) -> f64 {
        if self.half2 >= 0. {
            return 1.;
        }
        match phase {
            0 => self.overlap(self.outer, self.zp),
            1 => self
                .overlap(self.inner, self.zu)
                .max(self.overlap(-self.inner, self.zu)),
            2 => self.half2,
            _ => unreachable!(),
        }
    }

    fn entry(&self) -> f64 {
        self.z0 + self.half2.max(0.).sqrt() - self.zu
    }
}

fn argmax(mut f: impl FnMut(f64) -> f64, mut a: f64, mut b: f64) -> f64 {
    for _ in 0..55 {
        let m = (a + b) * 0.5;
        let l = (m + a) * 0.5;
        let r = (m + b) * 0.5;
        let (fl, fm, fr) = (f(l), f(m), f(r));
        if fl > fm {
            b = m
        } else if fr > fm {
            a = m
        } else {
            a = l;
            b = r
        }
        if b - a < 1e-8 {
            break;
        }
    }
    (a + b) * 0.5
}

fn root(f: &mut impl FnMut(f64) -> f64, mut inside: f64, mut outside: f64) -> f64 {
    assert!(f(outside) < 0. && f(inside) > 0.);
    for _ in 0..60 {
        let mid = (inside + outside) * 0.5;
        if mid == inside || mid == outside {
            break;
        }
        if f(mid) > 0. {
            inside = mid
        } else {
            outside = mid
        }
    }
    inside
}

fn solve(eph: &mut De441<File>, index: usize, t: f64) {
    let mut cone = |t| Cone::new(positions(eph, t));
    let peak = cone(t);
    let mut fields = Vec::<String>::new();
    let mut kind = "partial";
    for phase in 0..3 {
        let mut f = |jd| cone(jd).margin(phase);
        let best = if peak.margin(phase) > 0. {
            t
        } else {
            // Search displaced grazing minima even when the peak misses the limb.
            if dot(peak.w, peak.w).sqrt() > A + 300. && phase > 0 {
                fields.extend([String::new(), String::new()]);
                continue;
            }
            argmax(&mut f, t - 0.1, t + 0.1)
        };
        if f(best) <= 0. {
            fields.extend([String::new(), String::new()]);
            continue;
        }
        let start = root(&mut f, best, t - 0.4);
        let end = root(&mut f, best, t + 0.4);
        assert!(start < t && t < end);
        fields.extend([start.to_string(), end.to_string()]);
        if phase == 1 {
            let c = cone(best);
            kind = if c.half2 >= 0. || c.overlap(-c.inner, c.zu) > c.overlap(c.inner, c.zu) {
                "total"
            } else {
                "annular"
            };
        }
        if phase == 2 {
            let limb = |c: Cone| c.z0 - c.zu;
            let minimum = limb(cone(start)).min(limb(cone(end)));
            let high = argmax(|jd| cone(jd).entry(), start, end);
            kind = if minimum >= 0. {
                "total"
            } else if cone(high).entry() <= 0. {
                "annular"
            } else {
                "hybrid"
            };
        }
    }
    assert_eq!(fields.len(), 6);
    println!("{index},solar,{kind},{t},{},,", fields.join(","));
}

fn probe(eph: &mut De441<File>, solar: bool, jd: f64) -> f64 {
    let mut clearance = |t| {
        let vectors = positions(eph, t);
        if solar {
            let cone = Cone::new(vectors);
            assert!(cone.half2 < 0.);
            return cone.overlap(cone.outer, cone.zp);
        }
        let (sun, moon) = vectors;
        let d = dot(sun, sun).sqrt();
        let axis = times(sun, -1. / d);
        let s = dot(axis, moon);
        assert!(s > 0.);
        let off = transverse(moon, axis);
        let radius = 6378.14 / 0.99;
        let angle = ((SUN + radius) / d).asin();
        radius / angle.cos() + s * angle.tan() + MOON - dot(off, off).sqrt()
    };
    let t = argmax(&mut clearance, jd - 0.2, jd + 0.2);
    clearance(t)
}

fn main() {
    let args: Vec<_> = env::args().skip(1).collect();
    let jobs: usize = args[1].parse().unwrap();
    assert!((1..=64).contains(&jobs));
    let input: Vec<_> = io::stdin()
        .lock()
        .lines()
        .map(|l| {
            let l = l.unwrap();
            let (index, t) = l.split_once(',').unwrap();
            (index.parse::<usize>().unwrap(), t.parse::<f64>().unwrap())
        })
        .collect();
    if args.get(2).is_some_and(|s| s == "probe") {
        let mut eph = De441::open(&args[0]).unwrap();
        for (solar, jd) in input {
            println!("{}", probe(&mut eph, solar == 1, jd))
        }
        return;
    }
    thread::scope(|s| {
        for worker in 0..jobs {
            let file = &args[0];
            let dates = &input;
            s.spawn(move || {
                let mut eph = De441::open(file).unwrap();
                for &(index, t) in dates.iter().skip(worker).step_by(jobs) {
                    solve(&mut eph, index, t)
                }
            });
        }
    });
}
