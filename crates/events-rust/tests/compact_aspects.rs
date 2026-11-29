/*
 * Common Public Attribution License Version 1.0 (CPAL-1.0).
 * Original Developer: Cesare-ml (VirgoStars project).
 * Copyright (c) 2026 Cesare-ml. All Rights Reserved.
 * Powered by VirgoStars — https://www.virgostars.it/
 * Modification (2026-11-30): synthetic compact archive checks.
 */
use sha2::{Digest, Sha256};
use std::fs;
use std::io::{Read, Write};
use virgostars_event_ephemeris::{
    compact_aspects::{aspect_from_id, encode, CompactAspectArchive},
    legacy_aspects::{LegacyAspectArchive, LegacyAspectKind, LegacyTimeInterpretation},
};

fn digest(data: &[u8]) -> String {
    format!("{:x}", Sha256::digest(data))
}
fn source(text: &str) -> LegacyAspectArchive {
    let dir = tempfile::tempdir().unwrap();
    let path = dir.path().join("source.json");
    fs::write(&path, text).unwrap();
    LegacyAspectArchive::open(
        path,
        &digest(text.as_bytes()),
        LegacyTimeInterpretation::AssumeUtcPosix,
    )
    .unwrap()
}
fn fixture() -> (LegacyAspectArchive, LegacyAspectArchive) {
    let a = r#"[{"aspetto":"congiunzione","elA":"Sun","elB":"Moon","dataIngresso":"1969-12-31 23:59:59","dataUscita":"1970-01-01 00:00:02","dateEffettive":["1970-01-01 00:00:00","1970-01-01 00:00:01"]}]"#;
    let b = r#"[{"aspetto":"congiunzione","elA":"Moon","elB":"Sun","dataIngresso":"1969-12-31 23:59:59","dataUscita":"1970-01-01 00:00:02","dateEffettive":["1970-01-01 00:00:00"]}]"#;
    (source(a), source(b))
}
fn open(
    bytes: &[u8],
    assumption: bool,
) -> Result<CompactAspectArchive, virgostars_event_ephemeris::legacy_aspects::LegacyAspectError> {
    let dir = tempfile::tempdir().unwrap();
    let p = dir.path().join("aspects.vsa");
    fs::write(&p, bytes).unwrap();
    CompactAspectArchive::open(p, &digest(bytes), assumption)
}
fn mutate_header(bytes: &[u8], change: impl FnOnce(&mut serde_json::Value)) -> Vec<u8> {
    let len = u32::from_le_bytes(bytes[8..12].try_into().unwrap()) as usize;
    let mut h: serde_json::Value = serde_json::from_slice(&bytes[12..12 + len]).unwrap();
    change(&mut h);
    let raw = serde_json::to_vec(&h).unwrap();
    let mut result = Vec::from(&bytes[..8]);
    result.extend_from_slice(&(raw.len() as u32).to_le_bytes());
    result.extend_from_slice(&raw);
    result.extend_from_slice(&bytes[12 + len..]);
    result
}

fn mutate_records(bytes: &[u8], change: impl FnOnce(&mut Vec<u8>)) -> Vec<u8> {
    let len = u32::from_le_bytes(bytes[8..12].try_into().unwrap()) as usize;
    let mut header: serde_json::Value = serde_json::from_slice(&bytes[12..12 + len]).unwrap();
    let mut raw = Vec::new();
    flate2::read::GzDecoder::new(&bytes[12 + len..])
        .read_to_end(&mut raw)
        .unwrap();
    change(&mut raw);
    header["record_sha256"] = digest(&raw).into();
    let mut gzip = flate2::write::GzEncoder::new(Vec::new(), flate2::Compression::default());
    gzip.write_all(&raw).unwrap();
    let compressed = gzip.finish().unwrap();
    let h = serde_json::to_vec(&header).unwrap();
    let mut result = Vec::from(&bytes[..8]);
    result.extend_from_slice(&(h.len() as u32).to_le_bytes());
    result.extend_from_slice(&h);
    result.extend_from_slice(&compressed);
    result
}

#[test]
fn roundtrip_is_deterministic_preserves_occurrences_and_boundaries() {
    let (a, b) = fixture();
    let a_hash = a.verified_sha256().to_owned();
    let b_hash = b.verified_sha256().to_owned();
    let data = encode(&[a, b]).unwrap();
    let (a, b) = fixture();
    let reversed = encode(&[b, a]).unwrap();
    assert_eq!(data, reversed);
    let archive = open(&data, true).unwrap();
    assert_eq!(archive.verified_sha256(), digest(&data));
    assert_eq!(archive.bodies(), &["Moon".to_string(), "Sun".to_string()]);
    assert_eq!(archive.len(), 3);
    assert!(!archive.coverage_certified());
    let records = archive.between(0, 1_000_000).unwrap();
    assert_eq!(records.len(), 2);
    assert!(records.iter().all(|r| r.timestamp_us == 0
        && r.body_a_id == 0
        && r.body_b_id == 1
        && aspect_from_id(r.aspect_id) == Some(LegacyAspectKind::Conjunction)));
    let mut hashes: Vec<_> = records
        .iter()
        .map(|r| archive.source_sha256()[r.source_id as usize].clone())
        .collect();
    hashes.sort();
    let mut expected = vec![a_hash, b_hash];
    expected.sort();
    assert_eq!(hashes, expected);
    assert_eq!(archive.between(1_000_000, 2_000_000).unwrap().len(), 1);
    assert!(archive.between(0, 0).is_err());
    assert!(open(&data, false).is_err());
}

#[test]
fn refuses_duplicate_sources_and_mismatched_trust_anchor() {
    let (a, _) = fixture();
    let (b, _) = fixture();
    assert!(encode(&[a, b]).is_err());
    let (a, b) = fixture();
    let data = encode(&[a, b]).unwrap();
    let dir = tempfile::tempdir().unwrap();
    let p = dir.path().join("a.vsa");
    fs::write(&p, data).unwrap();
    assert!(CompactAspectArchive::open(&p, &"0".repeat(64), true).is_err());
    assert!(CompactAspectArchive::open(&p, "bad", true).is_err());
}

#[test]
fn rejects_mutated_metadata_gzip_trailing_bytes_and_truncation() {
    let (a, b) = fixture();
    let data = encode(&[a, b]).unwrap();
    for modified in [
        mutate_header(&data, |h| h["coverage_certified"] = true.into()),
        mutate_header(&data, |h| h["record_count"] = 6_000_001.into()),
        mutate_header(&data, |h| h["record_sha256"] = "0".repeat(64).into()),
        mutate_header(&data, |h| {
            h["sources"] = serde_json::json!(["0".repeat(64), "0".repeat(64)])
        }),
        {
            let mut x = data.clone();
            x.extend_from_slice(b"junk");
            x
        },
        data[..data.len() - 1].to_vec(),
    ] {
        assert!(open(&modified, true).is_err());
    }
}

#[test]
fn rejects_invalid_indices_unsorted_records_and_duplicate_rows_even_when_rehashed() {
    let (a, b) = fixture();
    let data = encode(&[a, b]).unwrap();
    for modified in [
        mutate_records(&data, |r| r[18] = 5),
        mutate_records(&data, |r| r[17] = 250),
        mutate_records(&data, |r| r[8] = 250),
        mutate_records(&data, |r| {
            let first = r[..19].to_vec();
            r[19..38].copy_from_slice(&first);
        }),
        mutate_records(&data, |r| {
            let first = r[..19].to_vec();
            let second = r[19..38].to_vec();
            r[..19].copy_from_slice(&second);
            r[19..38].copy_from_slice(&first);
        }),
    ] {
        assert!(open(&modified, true).is_err());
    }
}
