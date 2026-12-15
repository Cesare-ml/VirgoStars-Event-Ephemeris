/*
 * SPDX-License-Identifier: CPAL-1.0
 * Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
 */
use flate2::{write::GzEncoder, Compression};
use serde_json::{json, Value};
use sha2::{Digest, Sha256};
use std::io::Write;
use std::path::Path;
use virgostars_event_ephemeris::tt_aspects::january1;
use virgostars_event_ephemeris::tt_events::{
    SolarReviewStatus, TtEventDataset, TtEventDetails, TtEventFamily,
};

fn sha(bytes: &[u8]) -> String {
    format!("{:x}", Sha256::digest(bytes))
}

fn year(dir: &Path, y: i16, rows: Value) -> Value {
    let count = rows.as_array().unwrap().len();
    let raw = serde_json::to_vec(&json!({"year": y, "rows": rows})).unwrap();
    let mut encoder = GzEncoder::new(Vec::new(), Compression::fast());
    encoder.write_all(&raw).unwrap();
    let bytes = encoder.finish().unwrap();
    let name = format!(
        "{}{:04}.json.gz",
        if y < 0 { "-" } else { "" },
        y.unsigned_abs()
    );
    std::fs::write(dir.join(name), &bytes).unwrap();
    json!({"year": y, "sha256": sha(&bytes), "count": count})
}

fn fixture(dir: &Path, second_series_index: u8) -> String {
    let anchor = 365 * 8_640_000_i64;
    let first = year(
        dir,
        0,
        json!([
            [0, 1, 1, 2, 0],
            [1, 5, 2, 0, 23],
            [100, 5, 2, 1, 1],
            [100, 5, 2, 3, 1],
            [anchor, 10, 12, 4, 0, anchor, 1, 2],
        ]),
    );
    let second = year(
        dir,
        1,
        json!([[100, 10, 12, 4, 0, anchor, second_series_index, 2]]),
    );
    let input = "4".repeat(64);
    let manifest = serde_json::to_vec(&json!({
        "format": "VSE-TE01", "time_scale": "TT", "start_year": 0, "end_year": 1,
        "accuracy_verified": false, "coverage_certified": false, "safe_to_import": false,
        "aspects_sha256": input, "event_grid_sha256": ["1".repeat(64), "2".repeat(64), "3".repeat(64), "5".repeat(64)],
        "provider": {
            "engine": "Swiss Ephemeris", "version": "fixture",
            "frame": "Swiss apparent geocentric ecliptic of date for physical bodies; Swiss osculating lunar points",
            "kernel_use_independently_traced": false,
            "kernel_sha256": input, "wrapper_sha256": input, "addon_sha256": input,
        },
        "years": [first, second],
    })).unwrap();
    std::fs::write(dir.join("manifest.json"), &manifest).unwrap();
    sha(&manifest)
}

#[test]
fn filters_tt_brackets_and_preserves_a_series_across_year_zero() {
    let dir = tempfile::tempdir().unwrap();
    let hash = fixture(dir.path(), 2);
    assert!(TtEventDataset::open(dir.path(), &hash, false).is_err());
    let reader = TtEventDataset::open(dir.path(), &hash, true).unwrap();
    assert_eq!(reader.aspects_sha256(), "4".repeat(64));
    let rows = reader
        .between(
            january1(0),
            january1(1),
            Some("Mercury"),
            Some(TtEventFamily::Ingress),
        )
        .unwrap();
    assert_eq!(rows.len(), 1);
    assert!(matches!(
        rows[0].details,
        TtEventDetails::Ingress {
            sign_index: 11,
            motion_after: "retrograde"
        }
    ));
    let rows = reader
        .between(
            january1(1),
            january1(2),
            Some("osc. Apogee"),
            Some(TtEventFamily::ApsisConjunction),
        )
        .unwrap();
    assert!(matches!(
        rows[0].details,
        TtEventDetails::ApsisConjunction {
            series_index: 2,
            series_size: 2,
            ..
        }
    ));
    let raw = reader.verify_all_json().unwrap();
    let summary: Value = serde_json::from_str(&raw).unwrap();
    assert_eq!(summary["records"], 6);
    assert_eq!(summary["families"]["apsis_conjunction"], 2);
    assert!(reader.between(f64::NAN, january1(2), None, None).is_err());
}

#[test]
fn rejects_a_tampered_shard_and_inconsistent_series() {
    let dir = tempfile::tempdir().unwrap();
    let hash = fixture(dir.path(), 1);
    let reader = TtEventDataset::open(dir.path(), &hash, true).unwrap();
    assert!(reader
        .verify_all_json()
        .unwrap_err()
        .contains("apsis series"));
    std::fs::write(dir.path().join("0000.json.gz"), b"modified").unwrap();
    assert!(reader
        .between(january1(0), january1(1), None, None)
        .is_err());
}

#[test]
fn filters_motion_families_in_astronomical_year_5000() {
    let dir = tempfile::tempdir().unwrap();
    let hash = fixture(dir.path(), 2);
    let mut manifest: Value =
        serde_json::from_slice(&std::fs::read(dir.path().join("manifest.json")).unwrap()).unwrap();
    let tick = 512_510_161;
    let anchor = ((january1(5000) - january1(0)) as i64) * 8_640_000 + tick;
    let shard = year(
        dir.path(),
        5000,
        json!([
            [tick, 50, 5, 6, 0, anchor],
            [tick + 100, 50, 5, 5, 1, -22_500_000],
            [tick + 200, 50, 5, 6, 1, anchor],
            [tick + 300, 50, 5, 6, 2, anchor],
            [tick + 400, 50, 5, 6, 3, anchor],
        ]),
    );
    manifest["format"] = "VSE-TE02".into();
    manifest["start_year"] = 5000.into();
    manifest["end_year"] = 5000.into();
    manifest["years"] = json!([shard]);
    let bytes = serde_json::to_vec(&manifest).unwrap();
    std::fs::write(dir.path().join("manifest.json"), &bytes).unwrap();
    assert!(TtEventDataset::open(dir.path(), &hash, true).is_err());
    let reader = TtEventDataset::open(dir.path(), &sha(&bytes), true).unwrap();
    let peaks = reader
        .between(
            january1(5000),
            january1(5001),
            Some("Jupiter"),
            Some(TtEventFamily::SpeedPeak),
        )
        .unwrap();
    assert_eq!(peaks.len(), 1);
    assert!(matches!(peaks[0].details, TtEventDetails::SpeedPeak {
        direction: "retrograde",
        speed_degrees_per_day,
        solar_review_status: SolarReviewStatus::Unreviewed,
    } if speed_degrees_per_day == -0.0225));
    let response: Value = serde_json::from_str(
        &reader
            .query_json(january1(5000), january1(5001), None, None)
            .unwrap(),
    )
    .unwrap();
    assert_eq!(response["events"][1]["solar_review_status"], "unreviewed");
    assert!(response["events"][0].get("solar_review_status").is_none());
    let phases = reader
        .between(
            january1(5000),
            january1(5001),
            None,
            Some(TtEventFamily::LatitudeSynodPhase),
        )
        .unwrap();
    assert_eq!(phases.len(), 4);
    for (row, expected) in phases.iter().zip(["D1", "R2", "R3", "D4"]) {
        assert!(matches!(row.details, TtEventDetails::LatitudeSynodPhase {
            phase,
            cycle_start_jd_tt,
        } if phase == expected && cycle_start_jd_tt == phases[0].start_jd_tt));
    }
    let report: Value = serde_json::from_str(&reader.verify_all_json().unwrap()).unwrap();
    assert_eq!(report["families"]["speed_peak"], 1);
    assert_eq!(report["families"]["latitude_synod_phase"], 4);

    manifest["format"] = "VSE-TE01".into();
    let legacy_bytes = serde_json::to_vec(&manifest).unwrap();
    std::fs::write(dir.path().join("manifest.json"), &legacy_bytes).unwrap();
    assert!(TtEventDataset::open(dir.path(), &sha(&legacy_bytes), true).is_err());
}

#[test]
fn signed_catalog_queries_keep_anchors_from_ancient_padding() {
    let dir = tempfile::tempdir().unwrap();
    fixture(dir.path(), 2);
    let path = dir.path().join("manifest.json");
    let mut manifest: Value = serde_json::from_slice(&std::fs::read(&path).unwrap()).unwrap();
    let tick = |y| ((january1(y) - january1(0)) as i64) * 8_640_000;
    let oldest_anchor = tick(-5150);
    let series = tick(-5001) + 364 * 8_640_000;
    let first = year(
        dir.path(),
        -5000,
        json!([
            [0, 50, 9, 6, 2, oldest_anchor],
            [50, 50, 9, 6, 3, oldest_anchor],
            [100, 50, 12, 4, 0, series, 2, 2],
        ]),
    );
    let second = year(dir.path(), -4999, json!([[0, 50, 9, 6, 0, tick(-4999)]]));
    manifest["format"] = "VSE-TE02".into();
    manifest["start_year"] = (-5000).into();
    manifest["end_year"] = (-4999).into();
    manifest["years"] = json!([first, second]);
    let bytes = serde_json::to_vec(&manifest).unwrap();
    std::fs::write(&path, &bytes).unwrap();

    let dataset = TtEventDataset::open(dir.path(), &sha(&bytes), true).unwrap();
    let found = dataset
        .between(
            january1(-5000),
            january1(-4998),
            Some("Pluto"),
            Some(TtEventFamily::LatitudeSynodPhase),
        )
        .unwrap();
    assert_eq!(found.len(), 3);
    assert_eq!(found[0].start_jd_tt, january1(-5000));
    assert!(
        matches!(found[0].details, TtEventDetails::LatitudeSynodPhase {
        phase: "R3", cycle_start_jd_tt,
    } if cycle_start_jd_tt == january1(-5150))
    );
    let audit: Value = serde_json::from_str(&dataset.verify_all_json().unwrap()).unwrap();
    assert_eq!(audit["start_year"], -5000);
    assert_eq!(audit["records"], 4);

    manifest["format"] = "VSE-TE01".into();
    let bytes = serde_json::to_vec(&manifest).unwrap();
    std::fs::write(path, &bytes).unwrap();
    assert!(TtEventDataset::open(dir.path(), &sha(&bytes), true).is_err());
}

#[test]
fn navigation_skips_equal_starts_and_preserves_file_order_for_ties() {
    let dir = tempfile::tempdir().unwrap();
    let hash = fixture(dir.path(), 2);
    let reader = TtEventDataset::open(dir.path(), &hash, true).unwrap();
    let a = january1(0);
    let b = january1(1);
    let end = january1(2);
    let rows = reader.between(a, end, None, None).unwrap();
    let tie = rows[2].start_jd_tt;
    assert_eq!(tie, rows[3].start_jd_tt);
    for row in &rows {
        let t = row.start_jd_tt;
        let next = reader.next(t, None, None).unwrap();
        let previous = reader.previous(t, None, None).unwrap();
        assert_eq!(json!(next), json!(rows.iter().find(|r| r.start_jd_tt > t)));
        assert_eq!(
            json!(previous),
            json!(rows.iter().rev().find(|r| r.start_jd_tt < t))
        );
    }
    assert_eq!(
        json!(reader
            .next(a, Some("Mercury"), Some(TtEventFamily::SynodPhase))
            .unwrap()),
        json!(rows[3])
    );
    assert_eq!(
        json!(reader
            .previous(b, Some("Mercury"), Some(TtEventFamily::Station))
            .unwrap()),
        json!(rows[2])
    );
    let result: Value =
        serde_json::from_str(&reader.previous_json(end, None, Some("station")).unwrap()).unwrap();
    assert_eq!(result["manifest_sha256"], hash);
    assert_eq!(result["events"], json!([rows[2]]));
    assert_eq!(result["time_scale"], "TT");
    assert_eq!(result["accuracy_verified"], false);
    let result: Value =
        serde_json::from_str(&reader.next_json(tie, Some("Mercury"), None).unwrap()).unwrap();
    assert_eq!(result["events"], json!([]));
    assert!(reader.previous_json(end, None, Some("other")).is_err());
    assert!(reader.next(end, Some("Chiron"), None).is_err());
    for bad in [f64::NAN, f64::NEG_INFINITY, a - 1.0, end + 1.0] {
        assert!(reader.next(bad, None, None).is_err());
        assert!(reader.previous(bad, None, None).is_err());
    }
}

#[test]
fn navigation_stops_at_the_first_matching_shard_but_never_skips_corruption() {
    let dir = tempfile::tempdir().unwrap();
    let hash = fixture(dir.path(), 2);
    let reader = TtEventDataset::open(dir.path(), &hash, true).unwrap();
    let a = january1(0);
    let b = january1(1);
    let end = january1(2);
    std::fs::write(dir.path().join("0001.json.gz"), b"modified").unwrap();
    assert!(reader.next(a, Some("Mercury"), None).unwrap().is_some());
    assert!(reader.previous(b, None, None).unwrap().is_some());
    assert!(reader.next(b, None, None).unwrap_err().contains("SHA-256"));
    assert!(reader
        .previous(end, Some("Mercury"), None)
        .unwrap_err()
        .contains("SHA-256"));
    // The TE01 schema has no speed peaks, and only the Moon has lunar phases.
    // Explicit range reads still authenticate all years touched by the interval.
    assert!(reader
        .between(a, end, None, Some(TtEventFamily::SpeedPeak))
        .is_err());
    assert!(reader
        .next(a, None, Some(TtEventFamily::SpeedPeak))
        .unwrap()
        .is_none());
    assert!(reader
        .previous(end, Some("Mars"), Some(TtEventFamily::LunarPhase))
        .unwrap()
        .is_none());
}
