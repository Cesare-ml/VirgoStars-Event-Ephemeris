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
use virgostars_event_ephemeris::tt_events::{TtEventDataset, TtEventDetails, TtEventFamily};

fn sha(bytes: &[u8]) -> String {
    format!("{:x}", Sha256::digest(bytes))
}

fn year(dir: &Path, y: u16, rows: Value) -> Value {
    let count = rows.as_array().unwrap().len();
    let raw = serde_json::to_vec(&json!({"year": y, "rows": rows})).unwrap();
    let mut encoder = GzEncoder::new(Vec::new(), Compression::fast());
    encoder.write_all(&raw).unwrap();
    let bytes = encoder.finish().unwrap();
    std::fs::write(dir.join(format!("{y:04}.json.gz")), &bytes).unwrap();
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
