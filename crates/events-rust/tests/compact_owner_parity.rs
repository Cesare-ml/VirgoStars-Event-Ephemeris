/*
 * Common Public Attribution License Version 1.0 (CPAL-1.0).
 * Original Developer: Cesare-ml (VirgoStars project).
 * Copyright (c) 2026 Cesare-ml. All Rights Reserved.
 * Powered by VirgoStars — https://www.virgostars.it/
 * Modification (2026-11-30): opt-in owner-source parity check.
 */
use sha2::{Digest, Sha256};
use std::{collections::BTreeMap, fs};
use virgostars_event_ephemeris::{
    compact_aspects::{encode, CompactAspectArchive, CompactAspectOccurrence},
    legacy_aspects::{LegacyAspectArchive, LegacyAspectKind, LegacyTimeInterpretation},
};

fn digest(data: &[u8]) -> String {
    format!("{:x}", Sha256::digest(data))
}
fn kind(value: LegacyAspectKind) -> u8 {
    match value {
        LegacyAspectKind::Conjunction => 0,
        LegacyAspectKind::Sextile => 1,
        LegacyAspectKind::Square => 2,
        LegacyAspectKind::Trine => 3,
        LegacyAspectKind::Opposition => 4,
    }
}
fn start(year: i64) -> i64 {
    fn days(y: i64) -> i64 {
        365 * y + (y + 3) / 4 - (y + 99) / 100 + (y + 399) / 400
    }
    (days(year) - days(1970)) * 86_400_000_000
}

#[test]
#[ignore = "requires separately supplied authenticated owner candidate files"]
fn all_owner_occurrences_roundtrip_with_source_provenance() {
    let manifest = std::env::var("VSE_ASPECT_MANIFEST").expect("manifest path");
    let expected = std::env::var("VSE_ASPECT_MANIFEST_SHA256").expect("trusted manifest hash");
    let raw = fs::read(manifest).unwrap();
    assert_eq!(digest(&raw), expected);
    let manifest: serde_json::Value = serde_json::from_slice(&raw).unwrap();
    assert_eq!(
        manifest["kind"],
        "LOCAL_UNREVIEWED_HISTORICAL_AND_RECOVERED_COLLECTION_NOT_COVERAGE"
    );
    assert_eq!(manifest["coverage_certified"], false);
    assert_eq!(manifest["accuracy_verified"], false);
    let sources = manifest["sources"].as_array().unwrap();
    assert_eq!(
        sources.len(),
        manifest["source_count"].as_u64().unwrap() as usize
    );
    let mut archives = Vec::with_capacity(sources.len());
    for (i, src) in sources.iter().enumerate() {
        let a = LegacyAspectArchive::open(
            src["path"].as_str().unwrap(),
            src["sha256"].as_str().unwrap(),
            LegacyTimeInterpretation::AssumeUtcPosix,
        )
        .unwrap();
        assert_eq!(a.len(), src["expected_count"].as_u64().unwrap() as usize);
        archives.push(a);
        if (i + 1) % 250 == 0 {
            eprintln!("Opened {}/{} authenticated files", i + 1, sources.len());
        }
    }
    let data = encode(&archives).unwrap();
    let whole_hash = digest(&data);
    let dir = tempfile::tempdir().unwrap();
    let file = dir.path().join("compact.vsa");
    fs::write(&file, &data).unwrap();
    let compact = CompactAspectArchive::open(&file, &whole_hash, true).unwrap();
    assert_eq!(
        compact.len(),
        manifest["source_occurrences"].as_u64().unwrap() as usize
    );
    let ids: BTreeMap<_, _> = compact
        .bodies()
        .iter()
        .enumerate()
        .map(|(i, s)| (s.as_str(), i as u8))
        .collect();
    let source_ids: BTreeMap<_, _> = compact
        .source_sha256()
        .iter()
        .enumerate()
        .map(|(i, s)| (s.as_str(), i as u16))
        .collect();
    let mut expected_records = Vec::with_capacity(compact.len());
    for archive in &archives {
        for r in archive.between(i64::MIN, i64::MAX).unwrap() {
            expected_records.push(CompactAspectOccurrence {
                timestamp_us: r.timestamp_us,
                body_a_id: ids[r.body_a.as_str()],
                body_b_id: ids[r.body_b.as_str()],
                aspect_id: kind(r.kind),
                source_id: source_ids[archive.verified_sha256()],
                source_row: u32::try_from(r.source_row).unwrap(),
                source_occurrence: u16::try_from(r.source_occurrence).unwrap(),
            });
        }
    }
    expected_records.sort_unstable();
    let mut offset = 0;
    for (lo, hi) in std::iter::once((i64::MIN, start(0)))
        .chain((0..=2200).map(|y| (start(y), start(y + 1))))
        .chain(std::iter::once((start(2201), i64::MAX)))
    {
        let actual = compact.between(lo, hi).unwrap();
        assert_eq!(actual, &expected_records[offset..offset + actual.len()]);
        offset += actual.len();
    }
    assert_eq!(offset, expected_records.len());
    eprintln!(
        "PASS sources={} occurrences={} compact_bytes={} archive_sha256={}",
        archives.len(),
        compact.len(),
        data.len(),
        whole_hash
    );
}
