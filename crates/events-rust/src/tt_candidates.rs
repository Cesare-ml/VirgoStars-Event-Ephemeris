/* SPDX-License-Identifier: CPAL-1.0
 * Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
 * Modification (2026-12-01): read unreviewed TT research brackets. */
//! Reader for the specific unreviewed Uranus–Neptune research scan report.
//!
//! This is not a dataset release. Hash verification establishes byte identity,
//! not scientific accuracy, completeness, or use of the stated kernel. Each
//! candidate is a bounded interval in Julian Date TT, not a UTC timestamp.

use std::fs::File;
use std::io::Read;
use std::path::Path;

use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha256};

const MAX_FILE: u64 = 16 * 1024 * 1024;
const MAX_CANDIDATES: usize = 100_000;
const START: f64 = 1_721_059.5;
const END: f64 = 2_524_958.5;
const TARGETS: [u16; 8] = [0, 60, 90, 120, 180, 240, 270, 300];

/// A sampled sign-change bracket, not an exact event timestamp.
#[derive(Clone, Debug, Deserialize, Serialize, PartialEq)]
#[serde(deny_unknown_fields)]
pub struct TtCandidate {
    pub target_degrees: u16,
    pub start_jd_tt: f64,
    pub end_jd_tt: f64,
    pub start_residual_degrees: f64,
    pub end_residual_degrees: f64,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Report {
    kind: String,
    start_jd_tt: f64,
    end_jd_tt: f64,
    step_days: f64,
    frame: String,
    targets: String,
    time_scale: String,
    swiss_version: String,
    kernel_sha256_observed: String,
    file_use_not_independently_verified: bool,
    flags: String,
    candidates: Vec<TtCandidate>,
    exact_zero_samples: u64,
    accuracy_verified: bool,
    coverage_certified: bool,
    safe_to_import: bool,
    limitations: String,
}

/// An owned, byte-authenticated snapshot. Metadata describes the producer's
/// claims and has not been independently established by this reader.
pub struct TtCandidateReport {
    report: Report,
    sha256: String,
}

fn valid_hash(value: &str) -> bool {
    value.len() == 64
        && value
            .bytes()
            .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
}

impl TtCandidateReport {
    /// Read at most 16 MiB and authenticate exact bytes against a separately
    /// trusted digest. Explicit consent to unreviewed data is mandatory.
    pub fn open(
        path: impl AsRef<Path>,
        expected_sha256: &str,
        allow_unreviewed: bool,
    ) -> Result<Self, String> {
        if !allow_unreviewed || !valid_hash(expected_sha256) {
            return Err("unreviewed consent and a lowercase SHA-256 are required".into());
        }
        let file = File::open(path).map_err(|e| format!("cannot open report: {e}"))?;
        let mut bytes = Vec::new();
        file.take(MAX_FILE + 1)
            .read_to_end(&mut bytes)
            .map_err(|e| format!("cannot read report: {e}"))?;
        if bytes.len() as u64 > MAX_FILE {
            return Err("report exceeds size limit".into());
        }
        let digest = format!("{:x}", Sha256::digest(&bytes));
        if digest != expected_sha256 {
            return Err("report SHA-256 mismatch".into());
        }
        let report: Report =
            serde_json::from_slice(&bytes).map_err(|e| format!("invalid report JSON: {e}"))?;
        Self::validate(&report)?;
        Ok(Self {
            report,
            sha256: digest,
        })
    }

    fn validate(r: &Report) -> Result<(), String> {
        if r.kind != "UNREVIEWED_URANUS_NEPTUNE_TT_CANDIDATE_BRACKETS"
            || r.start_jd_tt != START
            || r.end_jd_tt != END
            || ![0.5, 1.0].contains(&r.step_days)
            || r.frame != "Swiss apparent geocentric true ecliptic of date"
            || r.targets != "DE441 Uranus and Neptune system barycenters"
            || r.time_scale != "TT"
            || r.swiss_version.is_empty()
            || r.swiss_version.len() > 128
            || !valid_hash(&r.kernel_sha256_observed)
            || !r.file_use_not_independently_verified
            || r.flags != "SEFLG_JPLEPH | SEFLG_SPEED"
            || r.exact_zero_samples != 0
            || r.accuracy_verified
            || r.coverage_certified
            || r.safe_to_import
            || r.limitations.is_empty()
            || r.limitations.len() > 1024
            || r.candidates.len() > MAX_CANDIDATES
        {
            return Err("invalid or unsupported unreviewed report metadata".into());
        }
        let mut previous: Option<&TtCandidate> = None;
        for c in &r.candidates {
            if !TARGETS.contains(&c.target_degrees)
                || !c.start_jd_tt.is_finite()
                || !c.end_jd_tt.is_finite()
                || c.start_jd_tt < START
                || c.end_jd_tt > END
                || c.start_jd_tt >= c.end_jd_tt
                || (c.end_jd_tt - c.start_jd_tt) * 86_400.0 > 1.001
                || !c.start_residual_degrees.is_finite()
                || !c.end_residual_degrees.is_finite()
                || !((c.start_residual_degrees < 0.0 && c.end_residual_degrees > 0.0)
                    || (c.start_residual_degrees > 0.0 && c.end_residual_degrees < 0.0))
                || (c.start_residual_degrees - c.end_residual_degrees).abs() >= 180.0
                || previous.is_some_and(|p| {
                    p.start_jd_tt > c.start_jd_tt
                        || (p.start_jd_tt == c.start_jd_tt && p.target_degrees >= c.target_degrees)
                })
            {
                return Err("invalid or unordered candidate bracket".into());
            }
            previous = Some(c);
        }
        Ok(())
    }

    /// Digest of the authenticated source bytes, not a scientific certification.
    pub fn sha256(&self) -> &str {
        &self.sha256
    }

    /// Self-reported provenance and limitations from the original scan.
    pub fn provenance(&self) -> (&str, &str, &str) {
        (
            &self.report.swiss_version,
            &self.report.kernel_sha256_observed,
            &self.report.limitations,
        )
    }

    /// Return brackets intersecting `[start_jd_tt, end_jd_tt)` in TT. A bracket
    /// ending exactly at the query start intersects; one starting at the query
    /// end does not. No claim is made that every physical crossing was found.
    pub fn between(
        &self,
        start_jd_tt: f64,
        end_jd_tt: f64,
        target: Option<u16>,
    ) -> Result<Vec<TtCandidate>, String> {
        if !start_jd_tt.is_finite()
            || !end_jd_tt.is_finite()
            || start_jd_tt < START
            || end_jd_tt > END
            || start_jd_tt >= end_jd_tt
            || target.is_some_and(|t| !TARGETS.contains(&t))
        {
            return Err("invalid TT query or directed target".into());
        }
        Ok(self
            .report
            .candidates
            .iter()
            .filter(|c| {
                c.start_jd_tt < end_jd_tt
                    && c.end_jd_tt >= start_jd_tt
                    && target.map_or(true, |t| c.target_degrees == t)
            })
            .cloned()
            .collect())
    }

    /// Language-neutral experimental response. The scan provenance is
    /// self-reported; the status fields must remain false.
    pub fn query_json(&self, start: f64, end: f64, target: Option<u16>) -> Result<String, String> {
        let candidates = self.between(start, end, target)?;
        if candidates.len() > 10_000 {
            return Err("result exceeds 10000 brackets; narrow the interval".into());
        }
        let (version, kernel, limitations) = self.provenance();
        Ok(serde_json::json!({
            "sha256": self.sha256(), "time_scale": "TT",
            "frame": "Swiss apparent geocentric true ecliptic of date",
            "targets": "DE441 Uranus and Neptune system barycenters",
            "accuracy_verified": false, "coverage_certified": false, "safe_to_import": false,
            "file_use_not_independently_verified": true,
            "producer_swiss_version": version, "producer_observed_kernel_sha256": kernel,
            "scan_start_jd_tt": self.report.start_jd_tt, "scan_end_jd_tt": self.report.end_jd_tt,
            "scan_step_days": self.report.step_days, "exact_zero_samples": self.report.exact_zero_samples,
            "limitations": limitations, "candidates": candidates
        })
        .to_string())
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::{json, Value};
    use std::io::Write;

    fn fixture() -> Value {
        json!({
            "kind": "UNREVIEWED_URANUS_NEPTUNE_TT_CANDIDATE_BRACKETS",
            "start_jd_tt": START, "end_jd_tt": END, "step_days": 1,
            "frame": "Swiss apparent geocentric true ecliptic of date",
            "targets": "DE441 Uranus and Neptune system barycenters", "time_scale": "TT",
            "swiss_version": "test", "kernel_sha256_observed": "a".repeat(64),
            "file_use_not_independently_verified": true, "flags": "SEFLG_JPLEPH | SEFLG_SPEED",
            "candidates": [{"target_degrees": 0, "start_jd_tt": START + 10.0,
                "end_jd_tt": START + 10.0 + 0.5 / 86400.0,
                "start_residual_degrees": -0.001, "end_residual_degrees": 0.001}],
            "exact_zero_samples": 0, "accuracy_verified": false,
            "coverage_certified": false, "safe_to_import": false,
            "limitations": "synthetic test"
        })
    }

    fn open_value(value: &Value) -> Result<TtCandidateReport, String> {
        let bytes = serde_json::to_vec(value).unwrap();
        let digest = format!("{:x}", Sha256::digest(&bytes));
        let mut file = tempfile::NamedTempFile::new().unwrap();
        file.write_all(&bytes).unwrap();
        TtCandidateReport::open(file.path(), &digest, true)
    }

    #[test]
    fn authenticated_snapshot_and_interval_edges() {
        let bytes = serde_json::to_vec(&fixture()).unwrap();
        let digest = format!("{:x}", Sha256::digest(&bytes));
        let mut file = tempfile::NamedTempFile::new().unwrap();
        file.write_all(&bytes).unwrap();
        assert!(TtCandidateReport::open(file.path(), &digest, false).is_err());
        assert!(TtCandidateReport::open(file.path(), &"0".repeat(64), true).is_err());
        let report = TtCandidateReport::open(file.path(), &digest, true).unwrap();
        std::fs::write(file.path(), b"changed").unwrap();
        let all = report.between(START, END, None).unwrap();
        assert_eq!(all.len(), 1);
        let c = &all[0];
        assert_eq!(report.sha256(), digest);
        assert!(report
            .between(START, c.start_jd_tt, None)
            .unwrap()
            .is_empty());
        assert_eq!(
            report
                .between(c.end_jd_tt, c.end_jd_tt + 1.0, None)
                .unwrap()
                .len(),
            1
        );
        assert!(report.between(START, END, Some(60)).unwrap().is_empty());
        assert!(report.between(START, END, Some(45)).is_err());
        assert!(report.between(f64::NAN, END, None).is_err());
    }

    #[test]
    fn rejects_false_assurances_and_invalid_brackets() {
        for (key, value) in [
            ("accuracy_verified", json!(true)),
            ("coverage_certified", json!(true)),
            ("safe_to_import", json!(true)),
            ("time_scale", json!("UTC")),
            ("exact_zero_samples", json!(1)),
            ("extra", json!(1)),
        ] {
            let mut input = fixture();
            input[key] = value;
            assert!(open_value(&input).is_err(), "accepted {key}");
        }
        for (key, value) in [
            ("target_degrees", json!(45)),
            ("end_residual_degrees", json!(-0.2)),
            ("end_jd_tt", json!(START + 11.0)),
        ] {
            let mut input = fixture();
            input["candidates"][0][key] = value;
            assert!(open_value(&input).is_err(), "accepted {key}");
        }
        let mut input = fixture();
        let duplicate = input["candidates"][0].clone();
        input["candidates"].as_array_mut().unwrap().push(duplicate);
        assert!(open_value(&input).is_err());
    }

    /// Opt-in real research artifact: no scientific endorsement is implied.
    #[test]
    #[ignore]
    fn reads_local_research_scan() {
        let path = std::env::var("VSEPH_TT_CANDIDATES").expect("set VSEPH_TT_CANDIDATES");
        let digest = "40d6437132c5f3559c528d101ac7a045f7c9fb27993055d7b8bdb6f398f67494";
        let report = TtCandidateReport::open(path, digest, true).unwrap();
        let all = report.between(START, END, None).unwrap();
        assert_eq!(all.len(), 660);
        assert_eq!(report.between(START, END, Some(0)).unwrap().len(), 27);
        assert_eq!(
            report
                .between(2_449_000.0, 2_449_400.0, Some(0))
                .unwrap()
                .len(),
            3
        );
    }
}
