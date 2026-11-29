/*
 * The contents of this file are subject to the Common Public Attribution
 * License Version 1.0 (CPAL-1.0). See LICENSE and NOTICE.
 * Original Developer: Cesare-ml (VirgoStars project).
 * Copyright (c) 2026 Cesare-ml. All rights reserved.
 * Powered by VirgoStars — https://www.virgostars.it/
 */
//! Minimal Python boundary for recorded Rust P0 synods. No scientific
//! reimplementation exists on the Python side; only time/JSON conversion.

use pyo3::exceptions::{PyOSError, PyValueError};
use pyo3::prelude::*;
use serde_json::{json, Map, Value};
use std::fs;
use std::path::Path;
use virgostars_event_ephemeris::legacy_aspects::{
    LegacyAspectArchive, LegacyAspectError, LegacyAspectKind, LegacyTimeInterpretation,
};
use virgostars_events_core::{Event, TimestampMicros, MAX_CONTIGUOUS_MOON_ANCHOR_SPAN_MICROS};
use virgostars_events_p0::{P0Archive, P0Error};

fn as_py_error(err: P0Error) -> PyErr {
    match err {
        P0Error::Io(io) => PyOSError::new_err(io.to_string()),
        P0Error::Invalid(message) | P0Error::Unsupported(message) => PyValueError::new_err(message),
    }
}

fn aspect_error(err: LegacyAspectError) -> PyErr {
    match err {
        LegacyAspectError::Io(error) => PyOSError::new_err(error.to_string()),
        error => PyValueError::new_err(error.to_string()),
    }
}

fn aspect_code(kind: LegacyAspectKind) -> &'static str {
    match kind {
        LegacyAspectKind::Conjunction => "conjunction",
        LegacyAspectKind::Sextile => "sextile",
        LegacyAspectKind::Square => "square",
        LegacyAspectKind::Trine => "trine",
        LegacyAspectKind::Opposition => "opposition",
    }
}

/// Python transport for one locally supplied, unreviewed legacy aspect file.
#[pyclass]
struct NativeAspectReader {
    archive: LegacyAspectArchive,
}

#[pymethods]
impl NativeAspectReader {
    #[new]
    fn new(path: &str, expected_sha256: &str, assume_utc_posix: bool) -> PyResult<Self> {
        if !assume_utc_posix {
            return Err(PyValueError::new_err(
                "explicit UTC/POSIX assumption is required",
            ));
        }
        Ok(Self {
            archive: LegacyAspectArchive::open(
                path,
                expected_sha256,
                LegacyTimeInterpretation::AssumeUtcPosix,
            )
            .map_err(aspect_error)?,
        })
    }

    #[pyo3(signature = (start_us, end_us, body_a=None, body_b=None, aspect=None))]
    fn between_us(
        &self,
        start_us: i64,
        end_us: i64,
        body_a: Option<&str>,
        body_b: Option<&str>,
        aspect: Option<&str>,
    ) -> PyResult<String> {
        let kind = match aspect {
            None => None,
            Some("conjunction") => Some(LegacyAspectKind::Conjunction),
            Some("sextile") => Some(LegacyAspectKind::Sextile),
            Some("square") => Some(LegacyAspectKind::Square),
            Some("trine") => Some(LegacyAspectKind::Trine),
            Some("opposition") => Some(LegacyAspectKind::Opposition),
            _ => return Err(PyValueError::new_err("unknown aspect type")),
        };
        let records = self
            .archive
            .between(start_us, end_us)
            .map_err(aspect_error)?;
        let (first, second) = match (body_a, body_b) {
            (Some(a), Some(b))
                if a != b
                    && virgostars_events_core::BodyId::try_from(a).is_ok()
                    && virgostars_events_core::BodyId::try_from(b).is_ok() =>
            {
                if a < b {
                    (Some(a), Some(b))
                } else {
                    (Some(b), Some(a))
                }
            }
            (None, None) => (None, None),
            _ => {
                return Err(PyValueError::new_err(
                    "supply two distinct body identifiers or neither",
                ))
            }
        };
        let selected: Vec<_> = records
            .iter()
            .filter(|r| {
                first.map_or(true, |a| r.body_a.as_str() == a)
                    && second.map_or(true, |b| r.body_b.as_str() == b)
                    && kind.map_or(true, |k| r.kind == k)
            })
            .take(10_001)
            .collect();
        if selected.len() > 10_000 {
            return Err(PyValueError::new_err(
                "result exceeds 10000 records; narrow the interval",
            ));
        }
        let events: Vec<_> = selected
            .iter()
            .map(|r| {
                json!({
                    "timestamp_us": r.timestamp_us, "body_a": r.body_a.as_str(),
                    "body_b": r.body_b.as_str(), "aspect": aspect_code(r.kind),
                    "source_row": r.source_row, "source_occurrence": r.source_occurrence,
                })
            })
            .collect();
        Ok(
            json!({"sha256": self.archive.verified_sha256(), "coverage_reviewed": false,
                  "time_interpretation": "assumed_utc_posix", "events": events})
            .to_string(),
        )
    }
}

/// Python-visible, read-only, precomputed event archive.
#[pyclass]
struct NativeReader {
    // Keep the verified snapshot alive until Python drops this reader.
    // No mutable original source path is used for subsequent Rust queries.
    archive: P0Archive,
    sha256: String,
    _snapshot_dir: tempfile::TempDir,
}

#[pymethods]
impl NativeReader {
    #[new]
    fn new(path: &str, expected_sha256: &str) -> PyResult<Self> {
        // This native class is independently importable; Python's public
        // VirgoStarsEvents.open() validation can be bypassed. Reject an
        // invalid trust anchor before touching the source or temp storage.
        if expected_sha256.len() != 64
            || !expected_sha256
                .bytes()
                .all(|byte| byte.is_ascii_digit() || (b'a'..=b'f').contains(&byte))
        {
            return Err(PyValueError::new_err(
                "expected archive SHA-256 must be 64 lower-case hex characters",
            ));
        }
        // Reject invalid P0 framing before copying any input. We never bundle
        // or publish the owner dataset: this is a per-reader private snapshot.
        P0Archive::open(path).map_err(as_py_error)?;
        let snapshot_dir =
            tempfile::tempdir().map_err(|error| PyOSError::new_err(error.to_string()))?;
        let snapshot = snapshot_dir.path().join("verified-archive.vseph-p0");
        // A changing source cannot be authenticated accidentally: validate
        // the exact copied bytes against the caller's independent SHA-256.
        // Each reader thereafter only queries this private, stable path.
        fs::copy(Path::new(path), &snapshot)
            .map_err(|error| PyOSError::new_err(error.to_string()))?;
        let archive = P0Archive::open(&snapshot).map_err(as_py_error)?;
        let sha256 = archive
            .verify_archive_sha256(expected_sha256)
            .map_err(as_py_error)?;
        Ok(Self {
            archive,
            sha256,
            _snapshot_dir: snapshot_dir,
        })
    }

    /// Internal JSON transport; public Python wrapper returns a native dict.
    fn get_synods_at_us(&self, requested_at_us: i64) -> PyResult<String> {
        // The archive was copied and authenticated at construction. Queries
        // read only this reader's private snapshot, even when the original
        // path is overwritten, replaced or removed. No per-query full-file
        // SHA pass is needed for this read-only snapshot.
        let t = TimestampMicros::new(requested_at_us);
        let snapshots = self.archive.synods_at(t).map_err(as_py_error)?;
        let mut entries = Map::new();

        for (body, snapshot) in snapshots {
            // The P0 archive is immutable for pagination but may contain
            // scientifically missing lunar cycles. Retain its last recorded
            // new moon without claiming CAL2 across a year-long gap.
            let has_moon_gap = body.as_str() == "Moon"
                && snapshot.record.as_ref().is_some_and(|record| {
                    snapshot.next_recorded_start.is_some_and(|next| {
                        next.as_i64().saturating_sub(record.at().as_i64())
                            > MAX_CONTIGUOUS_MOON_ANCHOR_SPAN_MICROS
                    })
                });
            let mut warnings = vec!["no_reviewed_coverage_policy"];
            if has_moon_gap {
                warnings.push("moon_recorded_cycle_gap_over_45_days");
            }
            let (source_id, cycle_start_us, phase_thresholds_us) = match snapshot.record {
                Some(record) => match record.event {
                    Event::Synod(synod) => (
                        Some(record.source_id),
                        Some(synod.start().as_i64()),
                        synod.phases().map(|extras| {
                            extras
                                .iter()
                                .map(|extra| extra.at().as_i64())
                                .collect::<Vec<_>>()
                        }),
                    ),
                    _ => return Err(PyValueError::new_err("invalid source synod family")),
                },
                None => (None, None, None),
            };

            let (phase_code, phase_started_at_us, phase_status) = match snapshot.phase {
                Some(assessment) => (
                    assessment.stage.map(|stage| stage.code()),
                    assessment.started_at.map(TimestampMicros::as_i64),
                    assessment.status.code(),
                ),
                None => (None, None, "no_preceding_recorded_cycle"),
            };

            entries.insert(
                body.as_str().to_owned(),
                json!({
                    "body": body.as_str(),
                    "source_id": source_id,
                    "cycle_start_us": cycle_start_us,
                    "next_cycle_start_us": snapshot.next_recorded_start.map(TimestampMicros::as_i64),
                    "phase_thresholds_us": phase_thresholds_us,
                    "phase": {
                        "code": phase_code,
                        "started_at_us": phase_started_at_us,
                        "status": phase_status
                    },
                    "coverage": {
                        "status": "unreviewed",
                        "warnings": warnings
                    }
                }),
            );
        }

        let new_moon = entries
            .get("Moon")
            .filter(|moon| !moon["cycle_start_us"].is_null())
            .cloned()
            .unwrap_or(Value::Null);

        Ok(json!({
            "requested_at_us": requested_at_us,
            "dataset": {
                "id": Value::Null,
                "sha256": self.sha256,
                "format": "VSEPH-P0",
                "coverage_certified": false
            },
            "synods": Value::Object(entries),
            "new_moon": new_moon
        })
        .to_string())
    }
}

#[pymodule]
fn _native(module: &Bound<'_, PyModule>) -> PyResult<()> {
    module.add_class::<NativeReader>()?;
    module.add_class::<NativeAspectReader>()?;
    Ok(())
}
