/*
 * Common Public Attribution License Version 1.0 (CPAL-1.0).
 * Original Developer: Cesare-ml (VirgoStars project). Copyright (c) 2026 Cesare-ml.
 * See LICENSE, Exhibits A/B and NOTICE. AS IS. Powered by VirgoStars.
 */
//! Matched-epoch heliocentric SPK and barycentric planetary states.
//! Development probe linked against the caller's VirgoStars-Ephemeris.
use std::io::{self, BufRead};
use virgostars_ephemeris_core::{
    de441::{Body, De441, JulianDateTdb},
    spk_type21::SmallBodySpk,
};

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let args: Vec<_> = std::env::args().skip(1).collect();
    let [kernel, spk] = args.as_slice() else {
        return Err("supply DE441 and Chiron SPK".into());
    };
    let mut eph = De441::open(kernel)?;
    let orbit = SmallBodySpk::from_bytes(std::fs::read(spk)?)?;
    if orbit.target_id() != 20002060 || orbit.center_id() != 10 {
        return Err("wrong SPK target or center".into());
    }
    for line in io::stdin().lock().lines() {
        let fields = line?
            .split_whitespace()
            .map(str::parse::<f64>)
            .collect::<Result<Vec<_>, _>>()?;
        let &[t, emission] = fields.as_slice() else {
            return Err("expected two TDB epochs".into());
        };
        if !t.is_finite() || !(0.0..0.2).contains(&(t - emission)) {
            return Err("invalid or unretarded epoch".into());
        }
        let earth = eph.state(Body::Earth, Body::SolarSystemBarycenter, JulianDateTdb(t))?;
        let sun = eph.state(
            Body::Sun,
            Body::SolarSystemBarycenter,
            JulianDateTdb(emission),
        )?;
        let (heliocentric, _) = orbit.state_at(JulianDateTdb(emission))?;
        let origin: [f64; 3] = std::array::from_fn(|i| sun.position_km[i] - earth.position_km[i]);
        println!("[{origin:?},{heliocentric:?}]");
    }
    Ok(())
}
