/*
 * Common Public Attribution License Version 1.0 (CPAL-1.0).
 * Original Developer: Cesare-ml (VirgoStars project).
 * Copyright (c) 2026 Cesare-ml. All Rights Reserved.
 * Powered by VirgoStars — https://www.virgostars.it/
 */
use sha2::{Digest, Sha256};
use std::fs;
use virgostars_event_ephemeris::legacy_aspects::{
    LegacyAspectArchive, LegacyAspectError, LegacyAspectKind, LegacyTimeInterpretation,
};

const INPUT: &str = r#"[
  {"aspetto":"opposizione","elA":"Venus","elB":"Mars","dataIngresso":"1969-12-31 23:59:57","dataUscita":"1970-01-01 00:00:02","dateEffettive":["1969-12-31 23:59:59","1970-01-01 00:00:01"]},
  {"aspetto":"congiunzione","elA":"Moon","elB":"Sun","dataIngresso":"1970-01-01 00:00:00","dataUscita":"1970-01-01 00:00:02","dateEffettive":["1970-01-01 00:00:00"]},
  {"aspetto":"sestile","elA":"Mars","elB":"Moon","dataIngresso":"1970-01-01 00:00:00","dataUscita":"1970-01-01 00:00:02","dateEffettive":[]},
  {"aspetto":"quinconce","elA":"Mars","elB":"Venus","dataIngresso":"1970-01-01 00:00:00","dataUscita":"1970-01-01 00:00:02","dateEffettive":["1970-01-01 00:00:01"]}
]"#;

fn open_text(text: &str) -> Result<LegacyAspectArchive, LegacyAspectError> {
    let dir = tempfile::tempdir().unwrap();
    let path = dir.path().join("source.json");
    fs::write(&path, text).unwrap();
    let hash = format!("{:x}", Sha256::digest(text.as_bytes()));
    LegacyAspectArchive::open(&path, &hash, LegacyTimeInterpretation::AssumeUtcPosix)
}

#[test]
fn authenticated_records_are_sorted_canonical_and_half_open() {
    let archive = open_text(INPUT).unwrap();
    assert_eq!(archive.len(), 3);
    assert!(!archive.coverage_reviewed());
    assert_eq!(
        archive.time_interpretation(),
        LegacyTimeInterpretation::AssumeUtcPosix
    );
    let events = archive.between(-1_000_000, 1_000_000).unwrap();
    assert_eq!(events.len(), 2);
    assert_eq!(
        (events[0].body_a.as_str(), events[0].body_b.as_str()),
        ("Mars", "Venus")
    );
    assert_eq!(events[0].kind, LegacyAspectKind::Opposition);
    assert_eq!(events[0].timestamp_us, -1_000_000);
    assert_eq!((events[0].source_row, events[0].source_occurrence), (0, 0));
    assert_eq!(events[1].kind, LegacyAspectKind::Conjunction);
    assert_eq!(events[1].timestamp_us, 0);
    assert!(archive.between(0, 0).is_err());
    let pair: Vec<_> = archive
        .between_pair(
            "Venus",
            "Mars",
            Some(LegacyAspectKind::Opposition),
            -2_000_000,
            2_000_000,
        )
        .unwrap()
        .collect();
    assert_eq!(pair.len(), 2);
    assert!(archive.between_pair("Mars", "Mars", None, -1, 1).is_err());
    assert_eq!(
        archive
            .between_pair(
                "Mars",
                "Venus",
                Some(LegacyAspectKind::Trine),
                -2_000_000,
                2_000_000
            )
            .unwrap()
            .count(),
        0
    );
}

#[test]
fn digest_mismatch_and_bad_digest_fail_before_parsing() {
    let dir = tempfile::tempdir().unwrap();
    let path = dir.path().join("source.json");
    fs::write(&path, b"not json").unwrap();
    assert!(matches!(
        LegacyAspectArchive::open(
            &path,
            &"0".repeat(64),
            LegacyTimeInterpretation::AssumeUtcPosix
        ),
        Err(LegacyAspectError::DigestMismatch)
    ));
    assert!(matches!(
        LegacyAspectArchive::open(&path, "BAD", LegacyTimeInterpretation::AssumeUtcPosix),
        Err(LegacyAspectError::Invalid(_))
    ));
}

#[test]
fn duplicate_records_are_rejected_instead_of_discarded() {
    let row = r#"{"aspetto":"trigono","elA":"Sun","elB":"Moon","dataIngresso":"1970-01-01 00:00:00","dataUscita":"1970-01-01 00:00:02","dateEffettive":["1970-01-01 00:00:01"]}"#;
    let data = format!("[{row},{row}]");
    assert!(matches!(
        open_text(&data),
        Err(LegacyAspectError::Invalid("duplicate exact aspect"))
    ));
}

#[test]
fn malformed_times_and_duplicate_json_keys_fail_closed() {
    let data = INPUT.replace("1969-12-31 23:59:59", "1969-02-29 23:59:59");
    assert!(matches!(
        open_text(&data),
        Err(LegacyAspectError::Invalid(_))
    ));
    let data = INPUT.replacen("\"elA\":\"Venus\"", "\"elA\":\"Venus\",\"elA\":\"Mars\"", 1);
    assert!(matches!(open_text(&data), Err(LegacyAspectError::Json(_))));
}

#[test]
fn negative_year_windows_and_events_are_ordered_across_year_zero() {
    let input = r#"[{"aspetto":"quadrato","elA":"Moon","elB":"Sun","dataIngresso":"-0001-12-31 20:25:32","dataUscita":"0000-01-01 18:58:00","dateEffettive":["0000-01-01 07:46:10"]}]"#;
    let archive = open_text(input).unwrap();
    let events = archive
        .between(-62_167_219_200_000_000, -62_167_132_800_000_000)
        .unwrap();
    assert_eq!(events.len(), 1);
    assert_eq!(events[0].timestamp_us, -62_167_191_230_000_000);
    assert!(open_text(&input.replace("-0001-12-31", "-0000-12-31")).is_err());
    assert!(open_text(&input.replace("-0001-12-31 20:25:32", "-0001-02-29 20:25:32")).is_err());
    assert!(open_text(&input.replace("-0001-12-31 20:25:32", "0000-01-02 20:25:32")).is_err());
}

#[test]
#[ignore = "requires separately supplied owner legacy aspect files"]
fn owner_files_match_independent_local_inventory() {
    let directory = std::env::var_os("LEGACY_ASPECT_SOURCES")
        .expect("set LEGACY_ASPECT_SOURCES to the owner-provided directory");
    let base = std::path::Path::new(&directory);
    for (year, hash, total, start, end, inside) in [
        (
            1,
            "73ac1decb7ffbef276229c02edcc2812ad6aa749e120f6b33dc7f045ace17877",
            1991,
            -62_135_596_800_000_000,
            -62_104_060_800_000_000,
            1991,
        ),
        (
            2026,
            "7d25fe073f07a3987b56182f5e8fe91b7c7abcefddee38b700a48aa3250edc68",
            2165,
            1_767_225_600_000_000,
            1_798_761_600_000_000,
            2163,
        ),
        (
            2200,
            "1516273411421a95ae6071c0dad4d2ed9b23883b815a6a4006a9dd66deaf0ee5",
            2187,
            7_258_118_400_000_000,
            7_289_654_400_000_000,
            2185,
        ),
    ] {
        let path = base.join(format!("tabella_aspetti_{year:04}.json"));
        let archive =
            LegacyAspectArchive::open(path, hash, LegacyTimeInterpretation::AssumeUtcPosix)
                .unwrap();
        assert_eq!(archive.len(), total, "{year}");
        assert_eq!(archive.between(start, end).unwrap().len(), inside, "{year}");
    }
}

#[test]
#[ignore = "requires the separately supplied source files and local inventory"]
fn owner_files_match_full_local_inventory() {
    let directory = std::env::var_os("LEGACY_ASPECT_SOURCES").expect("set LEGACY_ASPECT_SOURCES");
    let report = std::env::var_os("LEGACY_ASPECT_AUDIT").expect("set LEGACY_ASPECT_AUDIT");
    let json: serde_json::Value = serde_json::from_slice(&fs::read(report).unwrap()).unwrap();
    assert_eq!(json["kind"], "RECORDED_SOURCE_INVENTORY_NOT_VALIDATION");
    let files = json["files"].as_array().unwrap();
    assert_eq!(files.len(), 2198);
    let mut records = 0_u64;
    for file in files {
        let year = file["year"].as_u64().unwrap();
        let hash = file["sha256"].as_str().unwrap();
        let expected = file["counts"]["exact_timestamps"].as_u64().unwrap_or(0);
        let path = std::path::Path::new(&directory).join(format!("tabella_aspetti_{year:04}.json"));
        let archive =
            LegacyAspectArchive::open(path, hash, LegacyTimeInterpretation::AssumeUtcPosix)
                .unwrap_or_else(|error| panic!("year {year}: {error}"));
        assert_eq!(archive.len() as u64, expected, "year {year}");
        records += expected;
    }
    assert_eq!(records, 4_556_250);
}
