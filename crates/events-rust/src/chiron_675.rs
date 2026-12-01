/* SPDX-License-Identifier: CPAL-1.0
 * Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
 * Modification (2026-12-01): read pinned, unreviewed 675 TT research brackets. */
//! Query a caller-supplied diagnostic, not a certified ephemeris or dataset.
//!
//! Each interval is a sign-change candidate from a mixed-provider model. The
//! SHA verifies the exact research summary, never its astronomical accuracy.

use serde::Serialize;
use serde_json::Value;
use sha2::{Digest, Sha256};
use std::fs::File;
use std::io::Read;
use std::path::Path;

pub const GRID_SHA256: &str = "e8a1951ced2e2d5297ef162be7fd2f64653d057906847fa363a781d974b7c89b";
pub const CUSTOM_SHA256: &str = "f5223f31839ae0bb1c8e72dd03dec4ad2d817af1ca5a96e4ba586d8524bb4aac";
pub const START: f64 = 1_967_598.5;
pub const END: f64 = 1_967_601.5;
const MAX_FILE: u64 = 1024 * 1024;

/// A conditional research interval. It is not a measured or certified event.
#[derive(Clone, Debug, Serialize)]
pub struct Chiron675Candidate {
    pub model: &'static str,
    pub body: String,
    pub directed_target_deg: u16,
    pub start_jd_tt: f64,
    pub end_jd_tt: f64,
    pub start_residual_deg: f64,
    pub end_residual_deg: f64,
    pub source_candidate_index: usize,
    pub source_bracket_index: usize,
}

/// A private, authenticated snapshot of one of two explicitly supported reports.
pub struct Chiron675Report {
    sha256: String,
    kind: &'static str,
    candidates: Vec<Chiron675Candidate>,
}

fn candidates(
    rows: &Value,
    model: &'static str,
    out: &mut Vec<Chiron675Candidate>,
) -> Result<(), String> {
    let rows = rows.as_array().ok_or("invalid model candidates")?;
    if rows.len() > 16 {
        return Err("too many candidates".into());
    }
    for (i, row) in rows.iter().enumerate() {
        let body = row["body"].as_str().ok_or("missing candidate body")?;
        if !["Moon", "true Node", "true Node Sud"].contains(&body) {
            return Err("invalid candidate body".into());
        }
        let target = row["directed_target_deg"].as_u64().ok_or("invalid angle")?;
        if ![0, 60, 90, 120, 180, 240, 270, 300].contains(&target) {
            return Err("invalid angle".into());
        }
        let coarse_start = row["coarse_start_jd_tt"]
            .as_f64()
            .ok_or("invalid coarse start")?;
        let coarse_end = row["coarse_end_jd_tt"]
            .as_f64()
            .ok_or("invalid coarse end")?;
        if !coarse_start.is_finite()
            || !coarse_end.is_finite()
            || !(START <= coarse_start && coarse_start < coarse_end && coarse_end <= END)
        {
            return Err("invalid coarse interval".into());
        }
        let zeros = row["exact_grid_zeros_jd_tt"]
            .as_array()
            .ok_or("missing zero samples")?;
        if !zeros.is_empty() {
            return Err("exact-zero samples are not supported".into());
        }
        let brackets = row["refined_brackets"]
            .as_array()
            .ok_or("missing brackets")?;
        if brackets.len() > 8 {
            return Err("too many brackets".into());
        }
        for (j, b) in brackets.iter().enumerate() {
            let a = b["start_jd_tt"].as_f64().ok_or("invalid start")?;
            let z = b["end_jd_tt"].as_f64().ok_or("invalid end")?;
            let x = b["start_residual_deg"].as_f64().ok_or("invalid residual")?;
            let y = b["end_residual_deg"].as_f64().ok_or("invalid residual")?;
            if ![a, z, x, y].iter().all(|v| v.is_finite())
                || !(coarse_start <= a && a < z && z <= coarse_end)
                || z - a != 0.125
                || !((x < 0. && y > 0.) || (x > 0. && y < 0.))
                || (x - y).abs() >= 180.
            {
                return Err("invalid candidate bracket".into());
            }
            out.push(Chiron675Candidate {
                model,
                body: body.into(),
                directed_target_deg: target as u16,
                start_jd_tt: a,
                end_jd_tt: z,
                start_residual_deg: x,
                end_residual_deg: y,
                source_candidate_index: i,
                source_bracket_index: j,
            });
        }
    }
    Ok(())
}

impl Chiron675Report {
    /// Require explicit consent, independently supplied exact digest, and local input.
    pub fn open(
        path: impl AsRef<Path>,
        expected_sha256: &str,
        allow_unreviewed: bool,
    ) -> Result<Self, String> {
        if !allow_unreviewed || ![GRID_SHA256, CUSTOM_SHA256].contains(&expected_sha256) {
            return Err(
                "explicit unreviewed consent and a supported lowercase digest are required".into(),
            );
        }
        let mut bytes = Vec::new();
        File::open(path)
            .map_err(|e| format!("cannot open report: {e}"))?
            .take(MAX_FILE + 1)
            .read_to_end(&mut bytes)
            .map_err(|e| format!("cannot read report: {e}"))?;
        if bytes.len() as u64 > MAX_FILE
            || format!("{:x}", Sha256::digest(&bytes)) != expected_sha256
        {
            return Err("report size or SHA-256 mismatch".into());
        }
        let data: Value =
            serde_json::from_slice(&bytes).map_err(|e| format!("invalid report JSON: {e}"))?;
        if data["time_scale"] != "TT"
            || data["accuracy_verified"] != false
            || data["coverage_certified"] != false
            || data["safe_to_import"] != false
        {
            return Err("invalid report metadata".into());
        }
        let mut found = Vec::new();
        let kind = if expected_sha256 == GRID_SHA256 {
            if data["kind"] != "CHIRON_675_REFINED_GRID_CANDIDATES_NOT_VALIDATION" {
                return Err("invalid grid identity".into());
            }
            candidates(&data["models"]["ASTORB"], "ASTORB", &mut found)?;
            candidates(&data["models"]["MPCORB"], "MPCORB", &mut found)?;
            "CHIRON_675_REFINED_GRID_CANDIDATES_NOT_VALIDATION"
        } else {
            if data["kind"] != "CHIRON_675_MPC_FIT_AND_PROPAGATOR_DIAGNOSTIC_NOT_VALIDATION" {
                return Err("invalid custom identity".into());
            }
            candidates(&data["custom_refined_candidates"], "MPC_CUSTOM", &mut found)?;
            "CHIRON_675_MPC_FIT_AND_PROPAGATOR_DIAGNOSTIC_NOT_VALIDATION"
        };
        if found.len() != if expected_sha256 == GRID_SHA256 { 4 } else { 1 } {
            return Err("unexpected candidate count".into());
        }
        found.sort_by(|a, b| {
            a.start_jd_tt
                .total_cmp(&b.start_jd_tt)
                .then(a.model.cmp(b.model))
                .then(a.body.cmp(&b.body))
                .then(a.directed_target_deg.cmp(&b.directed_target_deg))
        });
        Ok(Self {
            sha256: expected_sha256.into(),
            kind,
            candidates: found,
        })
    }

    /// Query closed candidate intervals intersecting `[start, end)` in JD TT.
    pub fn query_json(
        &self,
        start: f64,
        end: f64,
        model: Option<&str>,
        body: Option<&str>,
        target: Option<u16>,
    ) -> Result<String, String> {
        if !start.is_finite() || !end.is_finite() || !(START <= start && start < end && end <= END)
        {
            return Err("invalid TT interval".into());
        }
        if model.is_some_and(|m| !["ASTORB", "MPCORB", "MPC_CUSTOM"].contains(&m)) {
            return Err("invalid model filter".into());
        }
        if body.is_some_and(|b| !["Moon", "true Node", "true Node Sud"].contains(&b)) {
            return Err("invalid body filter".into());
        }
        if target.is_some_and(|t| ![0, 60, 90, 120, 180, 240, 270, 300].contains(&t)) {
            return Err("invalid angle filter".into());
        }
        let rows: Vec<_> = self
            .candidates
            .iter()
            .filter(|c| {
                c.start_jd_tt < end
                    && c.end_jd_tt >= start
                    && model.map_or(true, |m| c.model == m)
                    && body.map_or(true, |b| c.body == b)
                    && target.map_or(true, |t| c.directed_target_deg == t)
            })
            .collect();
        serde_json::to_string(&serde_json::json!({"sha256":self.sha256,"report_kind":self.kind,"time_scale":"TT",
            "observer":"Earth geocenter","frame":"mixed-provider apparent ecliptic of date; conventions not fully reconciled",
            "directed_quantity":"Chiron longitude minus partner longitude", "candidate_semantics":"sampled sign-change bracket, not a validated event",
            "accuracy_verified":false,"coverage_certified":false,"safe_to_import":false,"file_use_not_independently_verified":true,
            "candidates":rows})).map_err(|e| e.to_string())
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;

    fn fixture() -> Value {
        json!([{"body":"Moon","directed_target_deg":60,"coarse_start_jd_tt":START,
            "coarse_end_jd_tt":START+0.5,"exact_grid_zeros_jd_tt":[],"refined_brackets":[{
                "start_jd_tt":START+0.125,"end_jd_tt":START+0.25,"start_residual_deg":1.0,"end_residual_deg":-0.1}]}])
    }

    #[test]
    fn rejects_invalid_brackets_and_exact_grid_zeros() {
        let mut out = Vec::new();
        candidates(&fixture(), "ASTORB", &mut out).unwrap();
        assert_eq!(out.len(), 1);
        for (field, value) in [
            ("start_residual_deg", json!(-1.0)),
            ("end_jd_tt", json!(START + 0.4)),
        ] {
            let mut bad = fixture();
            bad[0]["refined_brackets"][0][field] = value;
            assert!(candidates(&bad, "ASTORB", &mut Vec::new()).is_err());
        }
        let mut bad = fixture();
        bad[0]["exact_grid_zeros_jd_tt"] = json!([START + 0.125]);
        assert!(candidates(&bad, "ASTORB", &mut Vec::new()).is_err());
    }

    #[test]
    fn query_preserves_closed_brackets_and_explicit_filters() {
        let mut rows = Vec::new();
        candidates(&fixture(), "ASTORB", &mut rows).unwrap();
        let report = Chiron675Report {
            sha256: GRID_SHA256.into(),
            kind: "test",
            candidates: rows,
        };
        let get = |a, b, m, body, t| -> Value {
            serde_json::from_str(&report.query_json(a, b, m, body, t).unwrap()).unwrap()
        };
        assert_eq!(
            get(START, START + 0.125, None, None, None)["candidates"]
                .as_array()
                .unwrap()
                .len(),
            0
        );
        assert_eq!(
            get(
                START + 0.25,
                START + 0.5,
                Some("ASTORB"),
                Some("Moon"),
                Some(60)
            )["candidates"]
                .as_array()
                .unwrap()
                .len(),
            1
        );
        assert_eq!(
            get(START, END, Some("MPCORB"), None, None)["candidates"]
                .as_array()
                .unwrap()
                .len(),
            0
        );
        assert!(report.query_json(f64::NAN, END, None, None, None).is_err());
        assert!(report
            .query_json(START, END, Some("unknown"), None, None)
            .is_err());
        assert!(report.query_json(START, END, None, None, Some(45)).is_err());
    }

    #[test]
    fn open_requires_consent_and_correct_known_digest() {
        let file = tempfile::NamedTempFile::new().unwrap();
        assert!(Chiron675Report::open(file.path(), GRID_SHA256, false).is_err());
        assert!(Chiron675Report::open(file.path(), &"0".repeat(64), true).is_err());
        assert!(Chiron675Report::open(file.path(), GRID_SHA256, true).is_err());
    }

    #[test]
    #[ignore]
    fn local_pinned_reports() {
        for (var, digest, count) in [
            ("VSEPH_CHIRON_675_GRID", GRID_SHA256, 4),
            ("VSEPH_CHIRON_675_CUSTOM", CUSTOM_SHA256, 1),
        ] {
            let path = std::env::var(var).expect("set report path explicitly");
            let report = Chiron675Report::open(path, digest, true).unwrap();
            let output: Value =
                serde_json::from_str(&report.query_json(START, END, None, None, None).unwrap())
                    .unwrap();
            assert_eq!(output["candidates"].as_array().unwrap().len(), count);
            assert_eq!(output["coverage_certified"], false);
        }
    }
}
