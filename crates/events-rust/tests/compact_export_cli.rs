/*
 * Common Public Attribution License Version 1.0 (CPAL-1.0).
 * Original Developer: Cesare-ml (VirgoStars project).
 * Copyright (c) 2026 Cesare-ml. All Rights Reserved.
 * Powered by VirgoStars — https://www.virgostars.it/
 * Modification (2026-11-30): exercise the compact exporter as a process.
 */
use sha2::{Digest, Sha256};
use std::{fs, process::Command};
use virgostars_event_ephemeris::compact_aspects::CompactAspectArchive;

fn sha(data: &[u8]) -> String {
    format!("{:x}", Sha256::digest(data))
}
fn command(
    manifest: &std::path::Path,
    digest: &str,
    output: &std::path::Path,
) -> std::process::Output {
    Command::new(env!("CARGO_BIN_EXE_compact_aspects"))
        .args([
            "--manifest",
            manifest.to_str().unwrap(),
            "--sha256",
            digest,
            "--output",
            output.to_str().unwrap(),
        ])
        .output()
        .unwrap()
}

#[test]
fn exporter_authenticates_inputs_and_never_overwrites_output() {
    let dir = tempfile::tempdir().unwrap();
    let source = dir.path().join("source.json");
    let input=br#"[{"aspetto":"congiunzione","elA":"Sun","elB":"Moon","dataIngresso":"1970-01-01 00:00:00","dataUscita":"1970-01-01 00:00:01","dateEffettive":["1970-01-01 00:00:00"]}]"#;
    fs::write(&source, input).unwrap();
    let manifest = dir.path().join("manifest.json");
    let output = dir.path().join("out.vsa");
    let data=serde_json::to_vec(&serde_json::json!({"kind":"LOCAL_UNREVIEWED_HISTORICAL_AND_RECOVERED_COLLECTION_NOT_COVERAGE",
      "coverage_certified":false,"accuracy_verified":false,"safe_to_import":false,"source_count":1,"source_occurrences":1,
      "sources":[{"path":source,"sha256":sha(input),"expected_count":1}]})).unwrap();
    fs::write(&manifest, &data).unwrap();
    assert!(!command(&manifest, &"0".repeat(64), &output)
        .status
        .success());
    assert!(!output.exists());
    assert!(command(&manifest, &sha(&data), &output).status.success());
    let written = fs::read(&output).unwrap();
    let reader = CompactAspectArchive::open(&output, &sha(&written), true).unwrap();
    assert_eq!(reader.len(), 1);
    assert!(!reader.coverage_certified());
    assert!(!command(&manifest, &sha(&data), &output).status.success());
    assert_eq!(fs::read(&output).unwrap(), written);
    fs::write(&source, b"[]").unwrap();
    let other = dir.path().join("other.vsa");
    assert!(!command(&manifest, &sha(&data), &other).status.success());
    assert!(!other.exists());
}
