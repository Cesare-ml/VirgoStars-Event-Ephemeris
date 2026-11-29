/*
 * The contents of this file are subject to CPAL-1.0. See LICENSE and NOTICE.
 * Original Developer: Cesare-ml (VirgoStars project).
 * Copyright (c) 2026 Cesare-ml. All rights reserved.
 * Powered by VirgoStars — https://www.virgostars.it/
 */
//! Node transport for the existing experimental Rust archive reader.
use napi::bindgen_prelude::*;
use napi_derive::napi;
use serde_json::{json, Map, Value};
use std::fs;
use virgostars_events_core::{Event, TimestampMicros, MAX_CONTIGUOUS_MOON_ANCHOR_SPAN_MICROS};
use virgostars_events_p0::P0Archive;

fn error(err: impl std::fmt::Display) -> napi::Error {
    napi::Error::from_reason(err.to_string())
}

#[napi]
pub struct NativeReader {
    archive: P0Archive,
    sha256: String,
    _snapshot: tempfile::TempDir,
}

#[napi]
impl NativeReader {
    #[napi(constructor)]
    pub fn new(path: String, expected_sha256: String) -> Result<Self> {
        if expected_sha256.len() != 64
            || !expected_sha256
                .bytes()
                .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
        {
            return Err(error(
                "expected SHA-256 must be 64 lower-case hexadecimal digits",
            ));
        }
        P0Archive::open(&path).map_err(error)?;
        let snapshot = tempfile::tempdir().map_err(error)?;
        let copy = snapshot.path().join("verified-archive.vseph-p0");
        fs::copy(path, &copy).map_err(error)?;
        let archive = P0Archive::open(copy).map_err(error)?;
        let sha256 = archive
            .verify_archive_sha256(&expected_sha256)
            .map_err(error)?;
        Ok(Self {
            archive,
            sha256,
            _snapshot: snapshot,
        })
    }

    /// JSON transport uses decimal strings for all i64/u64 values, avoiding
    /// loss of precision in JavaScript Number. Times are POSIX UTC microseconds.
    #[napi]
    pub fn get_synods_at_us(&self, instant: String) -> Result<String> {
        let requested: i64 = instant
            .parse()
            .map_err(|_| error("instant must be an i64 decimal string"))?;
        if requested.to_string() != instant {
            return Err(error("instant must be a canonical i64 decimal string"));
        }
        let mut entries = Map::new();
        for (body, snapshot) in self
            .archive
            .synods_at(TimestampMicros::new(requested))
            .map_err(error)?
        {
            let gap = body.as_str() == "Moon"
                && snapshot.record.as_ref().is_some_and(|r| {
                    snapshot.next_recorded_start.is_some_and(|n| {
                        n.as_i64().saturating_sub(r.at().as_i64())
                            > MAX_CONTIGUOUS_MOON_ANCHOR_SPAN_MICROS
                    })
                });
            let mut warnings = vec!["no_reviewed_coverage_policy"];
            if gap {
                warnings.push("moon_recorded_cycle_gap_over_45_days");
            }
            let (source_id, start, thresholds) = match snapshot.record {
                None => (None, None, None),
                Some(record) => match record.event {
                    Event::Synod(event) => (
                        Some(record.source_id.to_string()),
                        Some(event.start().as_i64().to_string()),
                        event.phases().map(|items| {
                            items
                                .iter()
                                .map(|p| p.at().as_i64().to_string())
                                .collect::<Vec<_>>()
                        }),
                    ),
                    _ => return Err(error("invalid source synod family")),
                },
            };
            let phase = snapshot.phase.map(|p| json!({
                "code": p.stage.map(|s| s.code()),
                "started_at_us": p.started_at.map(|t| t.as_i64().to_string()),
                "status": p.status.code(),
            })).unwrap_or_else(|| json!({"code": null, "started_at_us": null, "status": "no_preceding_recorded_cycle"}));
            entries.insert(body.as_str().to_owned(), json!({
                "body": body.as_str(), "source_id": source_id, "cycle_start_us": start,
                "next_cycle_start_us": snapshot.next_recorded_start.map(|t| t.as_i64().to_string()),
                "phase_thresholds_us": thresholds, "phase": phase,
                "coverage": {"status": "unreviewed", "warnings": warnings},
            }));
        }
        let new_moon = entries
            .get("Moon")
            .filter(|v| !v["cycle_start_us"].is_null())
            .cloned();
        Ok(json!({"requested_at_us": instant, "dataset": {"id": Value::Null, "sha256": self.sha256,
            "format": "VSEPH-P0", "coverage_certified": false}, "synods": entries, "new_moon": new_moon}).to_string())
    }
}
