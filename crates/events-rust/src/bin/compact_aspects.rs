/*
 * Common Public Attribution License Version 1.0 (CPAL-1.0).
 * Original Developer: Cesare-ml (VirgoStars project).
 * Copyright (c) 2026 Cesare-ml. All Rights Reserved.
 * Powered by VirgoStars — https://www.virgostars.it/
 * Modification (2026-11-30): offline experimental compact exporter.
 */
//! Locally create an unreviewed VSE-AS02 archive from a pinned input manifest.
use serde::Deserialize;
use sha2::{Digest, Sha256};
use std::{
    fs::{self, OpenOptions},
    io::{Read, Write},
    path::Path,
};
use virgostars_event_ephemeris::{
    compact_aspects::encode,
    legacy_aspects::{LegacyAspectArchive, LegacyTimeInterpretation},
};

#[derive(Deserialize)]
struct Manifest {
    kind: String,
    coverage_certified: bool,
    accuracy_verified: bool,
    safe_to_import: bool,
    source_count: usize,
    source_occurrences: usize,
    sources: Vec<Source>,
}
#[derive(Deserialize)]
struct Source {
    path: String,
    sha256: String,
    expected_count: usize,
}

fn run() -> Result<(), Box<dyn std::error::Error>> {
    let args: Vec<_> = std::env::args_os().skip(1).collect();
    if args.len() != 6 || args[0] != "--manifest" || args[2] != "--sha256" || args[4] != "--output"
    {
        return Err(
            "usage: compact_aspects --manifest PATH --sha256 HASH --output NEW_FILE".into(),
        );
    }
    let hash = args[3].to_str().ok_or("invalid SHA-256")?;
    if hash.len() != 64
        || !hash
            .bytes()
            .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
    {
        return Err("invalid SHA-256".into());
    }
    let output = Path::new(&args[5]);
    if output.exists() {
        return Err("output already exists".into());
    }
    let mut bytes = Vec::new();
    fs::File::open(&args[1])?
        .take(16 * 1024 * 1024 + 1)
        .read_to_end(&mut bytes)?;
    if bytes.len() > 16 * 1024 * 1024 || format!("{:x}", Sha256::digest(&bytes)) != hash {
        return Err("manifest size or SHA-256 mismatch".into());
    }
    let manifest: Manifest = serde_json::from_slice(&bytes)?;
    if manifest.kind != "LOCAL_UNREVIEWED_HISTORICAL_AND_RECOVERED_COLLECTION_NOT_COVERAGE"
        || manifest.coverage_certified
        || manifest.accuracy_verified
        || manifest.safe_to_import
        || manifest.source_count != manifest.sources.len()
        || !(1..=4096).contains(&manifest.source_count)
    {
        return Err("invalid unreviewed manifest".into());
    }
    let mut sources = Vec::with_capacity(manifest.source_count);
    let mut total = 0_usize;
    for (i, source) in manifest.sources.iter().enumerate() {
        if !Path::new(&source.path).is_absolute() {
            return Err("source path must be absolute".into());
        }
        let archive = LegacyAspectArchive::open(
            &source.path,
            &source.sha256,
            LegacyTimeInterpretation::AssumeUtcPosix,
        )?;
        if archive.len() != source.expected_count {
            return Err("source count mismatch".into());
        }
        total = total
            .checked_add(archive.len())
            .ok_or("record count overflow")?;
        sources.push(archive);
        if (i + 1) % 250 == 0 {
            eprintln!(
                "Opened {}/{} authenticated sources",
                i + 1,
                manifest.source_count
            );
        }
    }
    if total != manifest.source_occurrences {
        return Err("manifest occurrence count mismatch".into());
    }
    let archive = encode(&sources)?;
    let digest = format!("{:x}", Sha256::digest(&archive));
    OpenOptions::new()
        .write(true)
        .create_new(true)
        .open(output)?
        .write_all(&archive)?;
    println!(
        "UNREVIEWED VSE-AS02 sources={} occurrences={} bytes={} sha256={}",
        sources.len(),
        total,
        archive.len(),
        digest
    );
    Ok(())
}
fn main() {
    if let Err(error) = run() {
        eprintln!("compact export: {error}");
        std::process::exit(2);
    }
}
