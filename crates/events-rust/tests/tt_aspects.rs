/*
 * SPDX-License-Identifier: CPAL-1.0
 * Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
 */
use flate2::{write::GzEncoder, Compression};
use serde_json::{json, Value};
use sha2::{Digest, Sha256};
use std::fs;
use std::io::Write;
use tempfile::tempdir;
use virgostars_event_ephemeris::tt_aspects::{january1, TtAspectDataset, BODIES};

fn digest(bytes: &[u8]) -> String {
    format!("{:x}", Sha256::digest(bytes))
}

fn fixture(trailing: bool) -> (tempfile::TempDir, String) {
    fixture_years(trailing, 0, 1)
}

fn fixture_years(trailing: bool, first: i16, last: i16) -> (tempfile::TempDir, String) {
    let dir = tempdir().unwrap();
    let hash = "0".repeat(64);
    let run = serde_json::to_vec(&json!({
        "format": "VSE-TT01", "time_scale": "TT", "start_year": first, "end_year": last,
        "step_centiseconds": 1080000, "bodies": BODIES, "targets_degrees": [0,60,90,120,180,240,270,300],
        "continuous_oppositions": [[10,11],[12,13]], "accuracy_verified": false,
        "coverage_certified": false, "safe_to_import": false, "provider": {
            "engine": "Swiss Ephemeris", "version": "fixture",
            "addon_sha256": hash, "wrapper_sha256": hash, "kernel_sha256": hash,
            "frame": "Swiss apparent geocentric ecliptic of date for physical bodies; Swiss osculating lunar points",
            "kernel_use_independently_traced": false
        },
    })).unwrap();
    let mut parts = Vec::new();
    for year in first..=last {
        let mut bytes = b"VSE-TT01".to_vec();
        bytes.extend(Sha256::digest(&run));
        bytes.extend(year.to_le_bytes());
        bytes.extend(1u16.to_le_bytes());
        let mut gzip = GzEncoder::new(Vec::new(), Compression::default());
        gzip.write_all(&[0, 0, 0, 0, 100, 7, 8, 8]).unwrap();
        bytes.extend(gzip.finish().unwrap());
        if trailing && year == 1 {
            bytes.push(0);
        }
        let name = format!(
            "{}{:04}.vst",
            if year < 0 { "-" } else { "" },
            year.unsigned_abs()
        );
        fs::write(dir.path().join(name), &bytes).unwrap();
        parts.push(json!({"year": year, "sha256": digest(&bytes), "count": 1}));
    }
    let manifest = serde_json::to_vec(&json!({
        "format": "VSE-TT01", "run_sha256": digest(&run), "years": parts,
    }))
    .unwrap();
    fs::write(dir.path().join("manifest.json"), &manifest).unwrap();
    fs::write(dir.path().join("run.json"), run).unwrap();
    (dir, digest(&manifest))
}

#[test]
fn tt_aspects_keep_annual_bounds_flags_and_canonical_target() {
    let (dir, sha) = fixture(false);
    assert!(TtAspectDataset::open(dir.path(), &sha, false).is_err());
    let dataset = TtAspectDataset::open(dir.path(), &sha, true).unwrap();
    let a = january1(0);
    let b = january1(1);
    assert_eq!(a, 1_721_059.5);
    assert_eq!(b - a, 366.0);
    let rows = dataset
        .between(a, b, Some("Neptune"), Some("Uranus"), Some(0))
        .unwrap();
    assert_eq!(rows.len(), 1);
    assert_eq!(rows[0].start_jd_tt, a);
    assert!(rows[0].solar_review);
    assert!(!rows[0].near_tangency);
    assert!(dataset
        .between(a, b, Some("Chiron"), Some("Sun"), None)
        .is_err());
    let summary: Value = serde_json::from_str(&dataset.verify_all_json().unwrap()).unwrap();
    assert_eq!(summary["records"], 2);
    assert_eq!(summary["years"], 2);
    assert_eq!(summary["solar_review"], 2);
    assert_eq!(summary["coverage_certified"], false);
}

#[test]
fn tt_aspects_detect_late_corruption_and_reject_trailing_payload() {
    let (dir, sha) = fixture(false);
    let reader = TtAspectDataset::open(dir.path(), &sha, true).unwrap();
    fs::write(dir.path().join("0001.vst"), b"modified").unwrap();
    assert!(reader
        .between(january1(0), january1(1), None, None, None)
        .is_ok());
    assert!(reader.verify_all_json().unwrap_err().contains("SHA-256"));

    let (dir, sha) = fixture(true);
    let reader = TtAspectDataset::open(dir.path(), &sha, true).unwrap();
    assert!(reader
        .verify_all_json()
        .unwrap_err()
        .contains("compressed member"));
}

#[test]
fn signed_shard_years_and_negative_julian_dates_are_queryable() {
    assert_eq!(january1(-5000), -105_152.5);
    assert_eq!(january1(-4799) - january1(-4800), 366.0);
    for first in [-5000_i16, -1] {
        let last = first + 1;
        let (dir, sha) = fixture_years(false, first, last);
        let reader = TtAspectDataset::open(dir.path(), &sha, true).unwrap();
        let data = reader
            .between(january1(first), january1(last + 1), None, None, None)
            .unwrap();
        assert_eq!(data.len(), 2);
        assert_eq!(data[0].start_jd_tt, january1(first));
        assert_eq!(data[1].start_jd_tt, january1(last));
        assert!(reader
            .between(january1(first) - 1.0, january1(last), None, None, None)
            .is_err());
    }
}
