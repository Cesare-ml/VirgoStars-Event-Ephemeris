/*
 * Common Public Attribution License Version 1.0 (CPAL-1.0).
 * Original Developer: Cesare-ml (VirgoStars project).
 * Copyright (c) 2026 Cesare-ml. All Rights Reserved.
 * Powered by VirgoStars — https://www.virgostars.it/
 * Modification (2026-11-29): collection and local batch parity tests.
 */
use sha2::{Digest, Sha256};
use std::fs;
use virgostars_event_ephemeris::legacy_aspects::{
    declared_legacy_opposition, LegacyAspectArchive, LegacyAspectCollection, LegacyAspectError,
    LegacyAspectKind, LegacyTimeInterpretation,
};

#[test]
fn declared_pair_is_explicit_and_does_not_assume_coverage() {
    for (a, b) in [
        ("true Node", "true Node Sud"),
        ("osc. Perigee", "osc. Apogee"),
    ] {
        let declared = declared_legacy_opposition(a, b, i64::MIN, i64::MAX)
            .unwrap()
            .unwrap();
        assert_eq!(declared.start().as_i64(), i64::MIN);
        assert_eq!(declared.end().as_i64(), i64::MAX);
        assert!(declared_legacy_opposition(b, a, 0, 1).unwrap().is_some());
    }
    assert!(declared_legacy_opposition("Moon", "Sun", 0, 1)
        .unwrap()
        .is_none());
    assert!(
        declared_legacy_opposition("True Node", "true Node Sud", 0, 1)
            .unwrap()
            .is_none()
    );
    assert!(declared_legacy_opposition("Moon", "Moon", 0, 1).is_err());
    assert!(declared_legacy_opposition("", "Sun", 0, 1).is_err());
    assert!(declared_legacy_opposition("Moon", "Sun", 1, 1).is_err());
}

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
fn collection_groups_only_exact_keys_and_retains_all_sources() {
    let first = r#"[{"aspetto":"trigono","elA":"Sun","elB":"Moon","dataIngresso":"1969-12-31 23:59:59","dataUscita":"1970-01-01 00:00:02","dateEffettive":["1970-01-01 00:00:00","1970-01-01 00:00:01"]}]"#;
    let second = r#"[{"aspetto":"trigono","elA":"Moon","elB":"Sun","dataIngresso":"1969-12-31 23:59:59","dataUscita":"1970-01-01 00:00:02","dateEffettive":["1970-01-01 00:00:00"]}]"#;
    let hash_a = format!("{:x}", Sha256::digest(first.as_bytes()));
    let hash_b = format!("{:x}", Sha256::digest(second.as_bytes()));
    let collection =
        LegacyAspectCollection::new(vec![open_text(first).unwrap(), open_text(second).unwrap()])
            .unwrap();
    assert_eq!(collection.len(), 2);
    assert!(!collection.coverage_reviewed());
    let events = collection.between(0, 2_000_000).unwrap();
    assert_eq!(events.len(), 2);
    assert_eq!(
        (events[0].body_a.as_str(), events[0].body_b.as_str()),
        ("Moon", "Sun")
    );
    assert_eq!(events[0].kind, LegacyAspectKind::Trine);
    assert_eq!(events[0].sources.len(), 2);
    let mut expected = vec![hash_a.clone(), hash_b];
    expected.sort();
    assert_eq!(
        events[0]
            .sources
            .iter()
            .map(|source| source.sha256.clone())
            .collect::<Vec<_>>(),
        expected
    );
    assert!(events[0]
        .sources
        .iter()
        .all(|source| source.source_row == 0 && source.source_occurrence == 0));
    assert_eq!(events[1].timestamp_us, 1_000_000);
    assert_eq!(events[1].sources[0].sha256, hash_a);
    assert_eq!(events[1].sources[0].source_occurrence, 1);
    assert_eq!(collection.between(0, 1_000_000).unwrap().len(), 1);
    assert!(collection.between(0, 0).is_err());
    let reverse =
        LegacyAspectCollection::new(vec![open_text(second).unwrap(), open_text(first).unwrap()])
            .unwrap();
    assert_eq!(events, reverse.between(0, 2_000_000).unwrap());
    assert!(LegacyAspectCollection::new(vec![]).is_err());
    assert!(LegacyAspectCollection::new(vec![
        open_text(first).unwrap(),
        open_text(first).unwrap()
    ])
    .is_err());
}

#[test]
fn collection_rejects_oversized_query_without_truncation() {
    let times = (0..100_001)
        .map(|second| {
            let day = 1 + second / 86_400;
            let seconds_in_day = second % 86_400;
            format!(
                "\"1970-01-{day:02} {:02}:{:02}:{:02}\"",
                seconds_in_day / 3600,
                seconds_in_day / 60 % 60,
                seconds_in_day % 60
            )
        })
        .collect::<Vec<_>>()
        .join(",");
    let input = format!(
        r#"[{{"aspetto":"trigono","elA":"Sun","elB":"Moon","dataIngresso":"1970-01-01 00:00:00","dataUscita":"1970-01-02 23:59:59","dateEffettive":[{times}]}}]"#
    );
    let collection = LegacyAspectCollection::new(vec![open_text(&input).unwrap()]).unwrap();
    assert!(matches!(
        collection.between(0, 100_001_000_000),
        Err(LegacyAspectError::Invalid(
            "query exceeds 100000 source occurrences; narrow the interval"
        ))
    ));
    assert_eq!(collection.between(0, 1_000_000).unwrap().len(), 1);
}

#[test]
#[ignore = "requires a separately supplied local candidate batch and trusted summary digest"]
fn local_batch_collection_preserves_every_source_occurrence() {
    let summary_path = std::path::PathBuf::from(std::env::var_os("ASPECT_BATCH_SUMMARY").unwrap());
    let summary_bytes = fs::read(&summary_path).unwrap();
    assert_eq!(
        format!("{:x}", Sha256::digest(&summary_bytes)),
        std::env::var("ASPECT_BATCH_SUMMARY_SHA256").unwrap()
    );
    let summary: serde_json::Value = serde_json::from_slice(&summary_bytes).unwrap();
    assert_eq!(summary["kind"], "LOCAL_UNREVIEWED_BATCH");
    let mut expected = std::collections::BTreeMap::new();
    let mut archives = Vec::new();
    for source in summary["results"].as_array().unwrap() {
        assert_eq!(source["status"], "unreviewed");
        let year = source["year"].as_u64().unwrap();
        let hash = source["candidate_sha256"].as_str().unwrap();
        let path = summary_path
            .parent()
            .unwrap()
            .join("staged")
            .join(format!("{year:04}.json"));
        let archive =
            LegacyAspectArchive::open(path, hash, LegacyTimeInterpretation::AssumeUtcPosix)
                .unwrap();
        assert_eq!(
            archive.len() as u64,
            source["record_count"].as_u64().unwrap()
        );
        for event in archive.between(i64::MIN, i64::MAX).unwrap() {
            let key = (
                event.timestamp_us,
                event.body_a.clone(),
                event.body_b.clone(),
                event.kind,
            );
            expected.entry(key).or_insert_with(Vec::new).push((
                hash.to_owned(),
                event.source_row,
                event.source_occurrence,
            ));
        }
        archives.push(archive);
    }
    let collection = LegacyAspectCollection::new(archives).unwrap();
    let events = collection.between(i64::MIN, i64::MAX).unwrap();
    assert_eq!(events.len(), expected.len());
    for event in events {
        let key = (event.timestamp_us, event.body_a, event.body_b, event.kind);
        let mut sources = expected.remove(&key).unwrap();
        sources.sort();
        assert_eq!(
            sources,
            event
                .sources
                .into_iter()
                .map(|s| (s.sha256, s.source_row, s.source_occurrence))
                .collect::<Vec<_>>()
        );
    }
    assert!(expected.is_empty());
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
