/*
 * The contents of this file are subject to CPAL-1.0. See LICENSE and NOTICE.
 * Original Developer: Cesare-ml (VirgoStars project).
 * Copyright (c) 2026 Cesare-ml. All rights reserved.
 * Powered by VirgoStars — https://www.virgostars.it/
 * Modification (2026-11-29): expose grouped multi-file aspect queries.
 * Modification (2026-11-29): transport declared continuous-pair classification.
 * Modification (2026-12-01): transport unreviewed TT candidate brackets.
 * Modification (2026-12-01): transport unreviewed Chiron 675 brackets.
 */
//! Node transport for the existing experimental Rust archive reader.
use napi::bindgen_prelude::*;
use napi_derive::napi;
use serde_json::{json, Map, Value};
use std::collections::BTreeSet;
use std::fs;
use virgostars_event_ephemeris::chiron_675::Chiron675Report;
use virgostars_event_ephemeris::compact_aspects::{aspect_from_id, CompactAspectArchive};
use virgostars_event_ephemeris::legacy_aspects::{
    declared_legacy_opposition, LegacyAspectArchive, LegacyAspectCollection, LegacyAspectKind,
    LegacyTimeInterpretation,
};
use virgostars_event_ephemeris::tt_aspects::TtAspectDataset;
use virgostars_event_ephemeris::tt_candidates::TtCandidateReport;
use virgostars_event_ephemeris::tt_events::TtEventDataset;
use virgostars_event_ephemeris::tt_supplement::TtSupplement;
use virgostars_events_core::{Event, TimestampMicros, MAX_CONTIGUOUS_MOON_ANCHOR_SPAN_MICROS};
use virgostars_events_p0::P0Archive;

fn error(err: impl std::fmt::Display) -> napi::Error {
    napi::Error::from_reason(err.to_string())
}

fn parse_microseconds(input: &str) -> Result<i64> {
    let value: i64 = input
        .parse()
        .map_err(|_| error("instant must be an i64 decimal string"))?;
    if value.to_string() != input {
        return Err(error("instant must be a canonical i64 decimal string"));
    }
    Ok(value)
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

fn aspect_filter(aspect: Option<&str>) -> Result<Option<LegacyAspectKind>> {
    match aspect {
        None => Ok(None),
        Some("conjunction") => Ok(Some(LegacyAspectKind::Conjunction)),
        Some("sextile") => Ok(Some(LegacyAspectKind::Sextile)),
        Some("square") => Ok(Some(LegacyAspectKind::Square)),
        Some("trine") => Ok(Some(LegacyAspectKind::Trine)),
        Some("opposition") => Ok(Some(LegacyAspectKind::Opposition)),
        _ => Err(error("unknown aspect type")),
    }
}

fn aspect_pair<'a>(
    body_a: Option<&'a str>,
    body_b: Option<&'a str>,
) -> Result<(Option<&'a str>, Option<&'a str>)> {
    match (body_a, body_b) {
        (Some(a), Some(b))
            if a != b
                && virgostars_events_core::BodyId::try_from(a).is_ok()
                && virgostars_events_core::BodyId::try_from(b).is_ok() =>
        {
            if a < b {
                Ok((Some(a), Some(b)))
            } else {
                Ok((Some(b), Some(a)))
            }
        }
        (None, None) => Ok((None, None)),
        _ => Err(error("supply two distinct body identifiers or neither")),
    }
}

/// Transport for the generated TT aspect dataset.
#[napi]
pub struct NativeTtAspectDataset {
    dataset: TtAspectDataset,
}

#[napi]
impl NativeTtAspectDataset {
    #[napi(constructor)]
    pub fn new(path: String, expected_sha256: String, allow_unreviewed: bool) -> Result<Self> {
        Ok(Self {
            dataset: TtAspectDataset::open(path, &expected_sha256, allow_unreviewed)
                .map_err(error)?,
        })
    }

    #[napi]
    pub fn verify_all(&self) -> Result<String> {
        self.dataset.verify_all_json().map_err(error)
    }

    #[napi]
    pub fn between_tt_jd(
        &self,
        start: f64,
        end: f64,
        body_a: Option<String>,
        body_b: Option<String>,
        target: Option<u32>,
    ) -> Result<String> {
        let target = target.map(u16::try_from).transpose().map_err(error)?;
        self.dataset
            .query_json(start, end, body_a.as_deref(), body_b.as_deref(), target)
            .map_err(error)
    }

    #[napi]
    pub fn next_tt_jd(
        &self,
        at: f64,
        body_a: Option<String>,
        body_b: Option<String>,
        target: Option<u32>,
    ) -> Result<String> {
        let target = target.map(u16::try_from).transpose().map_err(error)?;
        self.dataset
            .next_json(at, body_a.as_deref(), body_b.as_deref(), target)
            .map_err(error)
    }

    #[napi]
    pub fn previous_tt_jd(
        &self,
        at: f64,
        body_a: Option<String>,
        body_b: Option<String>,
        target: Option<u32>,
    ) -> Result<String> {
        let target = target.map(u16::try_from).transpose().map_err(error)?;
        self.dataset
            .previous_json(at, body_a.as_deref(), body_b.as_deref(), target)
            .map_err(error)
    }
}

#[napi]
pub struct NativeTtSupplement {
    dataset: TtSupplement,
}

#[napi]
impl NativeTtSupplement {
    #[napi(constructor)]
    pub fn new(data: Uint8Array, allow_unreviewed: bool) -> Result<Self> {
        Ok(Self {
            dataset: TtSupplement::open_bytes(&data, allow_unreviewed).map_err(error)?,
        })
    }

    #[napi]
    pub fn info(&self) -> Result<String> {
        self.dataset.info_json().map_err(error)
    }

    #[napi]
    pub fn query(&self, query: String) -> Result<String> {
        self.dataset.query_json(&query).map_err(error)
    }
}

/// Transport for the generated TT event dataset.
#[napi]
pub struct NativeTtEventDataset {
    dataset: TtEventDataset,
}

#[napi]
impl NativeTtEventDataset {
    #[napi(constructor)]
    pub fn new(path: String, expected_sha256: String, allow_unreviewed: bool) -> Result<Self> {
        Ok(Self {
            dataset: TtEventDataset::open(path, &expected_sha256, allow_unreviewed)
                .map_err(error)?,
        })
    }

    #[napi]
    pub fn verify_all(&self) -> Result<String> {
        self.dataset.verify_all_json().map_err(error)
    }

    #[napi]
    pub fn moon_recovery(&self, query: String) -> Result<String> {
        self.dataset.moon_recovery_json(&query).map_err(error)
    }

    #[napi]
    pub fn aspects_sha256(&self) -> String {
        self.dataset.aspects_sha256().into()
    }

    #[napi]
    pub fn between_tt_jd(
        &self,
        start: f64,
        end: f64,
        body: Option<String>,
        family: Option<String>,
    ) -> Result<String> {
        self.dataset
            .query_json(start, end, body.as_deref(), family.as_deref())
            .map_err(error)
    }

    #[napi]
    pub fn next_tt_jd(
        &self,
        at: f64,
        body: Option<String>,
        family: Option<String>,
    ) -> Result<String> {
        self.dataset
            .next_json(at, body.as_deref(), family.as_deref())
            .map_err(error)
    }

    #[napi]
    pub fn previous_tt_jd(
        &self,
        at: f64,
        body: Option<String>,
        family: Option<String>,
    ) -> Result<String> {
        self.dataset
            .previous_json(at, body.as_deref(), family.as_deref())
            .map_err(error)
    }
}

/// Explicitly unreviewed research scan, in TT only.
#[napi]
pub struct NativeTtCandidateReport {
    report: TtCandidateReport,
}

#[napi]
impl NativeTtCandidateReport {
    #[napi(constructor)]
    pub fn new(path: String, expected_sha256: String, allow_unreviewed: bool) -> Result<Self> {
        Ok(Self {
            report: TtCandidateReport::open(path, &expected_sha256, allow_unreviewed)
                .map_err(error)?,
        })
    }

    #[napi]
    pub fn between_tt_jd(&self, start: f64, end: f64, target: Option<u32>) -> Result<String> {
        let target = target
            .map(|v| u16::try_from(v).map_err(error))
            .transpose()?;
        self.report.query_json(start, end, target).map_err(error)
    }
}

/// Explicit opt-in reader for two caller-supplied Chiron research summaries.
#[napi]
pub struct NativeChiron675Report {
    report: Chiron675Report,
}

#[napi]
impl NativeChiron675Report {
    #[napi(constructor)]
    pub fn new(path: String, expected_sha256: String, allow_unreviewed: bool) -> Result<Self> {
        Ok(Self {
            report: Chiron675Report::open(path, &expected_sha256, allow_unreviewed)
                .map_err(error)?,
        })
    }

    #[napi]
    pub fn between_tt_jd(
        &self,
        start: f64,
        end: f64,
        model: Option<String>,
        body: Option<String>,
        target: Option<u32>,
    ) -> Result<String> {
        let target = target
            .map(|v| u16::try_from(v).map_err(error))
            .transpose()?;
        self.report
            .query_json(start, end, model.as_deref(), body.as_deref(), target)
            .map_err(error)
    }
}

/// Experimental compact recorded-aspect transport. Coverage is unreviewed.
#[napi]
pub struct NativeCompactAspectReader {
    archive: CompactAspectArchive,
}

#[napi]
impl NativeCompactAspectReader {
    #[napi(constructor)]
    pub fn new(path: String, expected_sha256: String, assume_utc_posix: bool) -> Result<Self> {
        Ok(Self {
            archive: CompactAspectArchive::open(path, &expected_sha256, assume_utc_posix)
                .map_err(error)?,
        })
    }

    #[napi]
    pub fn between_us(
        &self,
        start: String,
        end: String,
        body_a: Option<String>,
        body_b: Option<String>,
        aspect: Option<String>,
    ) -> Result<String> {
        let start_us = parse_microseconds(&start)?;
        let end_us = parse_microseconds(&end)?;
        let kind = aspect_filter(aspect.as_deref())?;
        let (first, second) = aspect_pair(body_a.as_deref(), body_b.as_deref())?;
        let selected: Vec<_> = self
            .archive
            .between(start_us, end_us)
            .map_err(error)?
            .into_iter()
            .filter(|r| {
                (first.is_none()
                    || first == Some(self.archive.bodies()[usize::from(r.body_a_id)].as_str()))
                    && (second.is_none()
                        || second == Some(self.archive.bodies()[usize::from(r.body_b_id)].as_str()))
                    && (kind.is_none() || aspect_from_id(r.aspect_id) == kind)
            })
            .take(10_001)
            .collect();
        if selected.len() > 10_000 {
            return Err(error("result exceeds 10000 records; narrow the interval"));
        }
        let events:Vec<_>=selected.iter().map(|r|json!({
            "timestamp_us":r.timestamp_us.to_string(),"body_a":self.archive.bodies()[usize::from(r.body_a_id)],
            "body_b":self.archive.bodies()[usize::from(r.body_b_id)],"aspect":aspect_code(aspect_from_id(r.aspect_id).expect("verified")),
            "source_sha256":self.archive.source_sha256()[usize::from(r.source_id)],"source_row":r.source_row,"source_occurrence":r.source_occurrence,
        })).collect();
        Ok(json!({"sha256":self.archive.verified_sha256(),"source_sha256":self.archive.source_sha256(),
            "coverage_reviewed":false,"accuracy_verified":false,"orb_windows_included":false,
            "source_generation_metadata_included":false,"time_interpretation":"assumed_utc_posix","events":events}).to_string())
    }
}

#[napi]
pub struct NativeAspectReader {
    archive: LegacyAspectArchive,
}

#[napi]
impl NativeAspectReader {
    #[napi(constructor)]
    pub fn new(path: String, expected_sha256: String, assume_utc_posix: bool) -> Result<Self> {
        if !assume_utc_posix {
            return Err(error("explicit UTC/POSIX assumption is required"));
        }
        Ok(Self {
            archive: LegacyAspectArchive::open(
                path,
                &expected_sha256,
                LegacyTimeInterpretation::AssumeUtcPosix,
            )
            .map_err(error)?,
        })
    }

    #[napi]
    pub fn between_us(
        &self,
        start: String,
        end: String,
        body_a: Option<String>,
        body_b: Option<String>,
        aspect: Option<String>,
    ) -> Result<String> {
        let start_us = parse_microseconds(&start)?;
        let end_us = parse_microseconds(&end)?;
        let kind = aspect_filter(aspect.as_deref())?;
        let (first, second) = aspect_pair(body_a.as_deref(), body_b.as_deref())?;
        let selected: Vec<_> = self
            .archive
            .between(start_us, end_us)
            .map_err(error)?
            .iter()
            .filter(|r| {
                (first.is_none() || first == Some(r.body_a.as_str()))
                    && (second.is_none() || second == Some(r.body_b.as_str()))
                    && (kind.is_none() || kind == Some(r.kind))
            })
            .take(10_001)
            .collect();
        if selected.len() > 10_000 {
            return Err(error("result exceeds 10000 records; narrow the interval"));
        }
        let events: Vec<_> = selected
            .iter()
            .map(|r| {
                json!({
                    "timestamp_us": r.timestamp_us.to_string(), "body_a": r.body_a.as_str(),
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

#[napi(object)]
pub struct NativeAspectSource {
    pub path: String,
    pub sha256: String,
}

#[napi]
pub struct NativeAspectCollectionReader {
    collection: LegacyAspectCollection,
    hashes: Vec<String>,
}

#[napi]
impl NativeAspectCollectionReader {
    #[napi]
    pub fn declared_opposition(
        &self,
        a: String,
        b: String,
        start: String,
        end: String,
    ) -> Result<bool> {
        Ok(declared_legacy_opposition(
            &a,
            &b,
            parse_microseconds(&start)?,
            parse_microseconds(&end)?,
        )
        .map_err(error)?
        .is_some())
    }

    #[napi(constructor)]
    pub fn new(sources: Vec<NativeAspectSource>, assume_utc_posix: bool) -> Result<Self> {
        if !assume_utc_posix {
            return Err(error("explicit UTC/POSIX assumption is required"));
        }
        if sources.is_empty() || sources.len() > 4096 {
            return Err(error("collection requires 1 to 4096 archives"));
        }
        let mut seen = BTreeSet::new();
        for source in &sources {
            if !seen.insert(source.sha256.clone()) {
                return Err(error("duplicate collection source digest"));
            }
        }
        let mut archives = Vec::with_capacity(sources.len());
        for source in &sources {
            archives.push(
                LegacyAspectArchive::open(
                    &source.path,
                    &source.sha256,
                    LegacyTimeInterpretation::AssumeUtcPosix,
                )
                .map_err(error)?,
            );
        }
        Ok(Self {
            collection: LegacyAspectCollection::new(archives).map_err(error)?,
            hashes: seen.into_iter().collect(),
        })
    }

    #[napi]
    pub fn between_us(
        &self,
        start: String,
        end: String,
        body_a: Option<String>,
        body_b: Option<String>,
        aspect: Option<String>,
    ) -> Result<String> {
        let start_us = parse_microseconds(&start)?;
        let end_us = parse_microseconds(&end)?;
        let kind = aspect_filter(aspect.as_deref())?;
        let (first, second) = aspect_pair(body_a.as_deref(), body_b.as_deref())?;
        let records = self.collection.between(start_us, end_us).map_err(error)?;
        let selected: Vec<_> = records
            .iter()
            .filter(|r| {
                (first.is_none() || first == Some(r.body_a.as_str()))
                    && (second.is_none() || second == Some(r.body_b.as_str()))
                    && (kind.is_none() || kind == Some(r.kind))
            })
            .take(10_001)
            .collect();
        if selected.len() > 10_000 {
            return Err(error("result exceeds 10000 records; narrow the interval"));
        }
        let events: Vec<_> = selected.iter().map(|r| json!({
            "timestamp_us": r.timestamp_us.to_string(), "body_a": r.body_a.as_str(), "body_b": r.body_b.as_str(),
            "aspect": aspect_code(r.kind), "sources": r.sources.iter().map(|s| json!({
                "sha256": s.sha256, "source_row": s.source_row, "source_occurrence": s.source_occurrence,
            })).collect::<Vec<_>>(),
        })).collect();
        Ok(
            json!({"source_sha256": self.hashes, "coverage_reviewed": false,
            "time_interpretation": "assumed_utc_posix", "events": events})
            .to_string(),
        )
    }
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
