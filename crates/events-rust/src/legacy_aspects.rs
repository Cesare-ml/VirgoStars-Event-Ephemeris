/*
 * Common Public Attribution License Version 1.0 (CPAL-1.0).
 * Original Developer: Cesare-ml (VirgoStars project).
 * Copyright (c) 2026 Cesare-ml. All Rights Reserved.
 * See LICENSE, Exhibits A/B and NOTICE; provided AS IS.
 * Attribution: Powered by VirgoStars — https://www.virgostars.it/
 * Modification (2026-11-29): group exact keys from multiple local archives.
 * Modification (2026-11-29): expose caller-declared opposite-pair classification.
 */
//! Experimental reader of recorded legacy aspect times, not an astronomy engine.
//!
//! The caller supplies each original JSON file, a separately trusted SHA-256,
//! and explicitly chooses a time interpretation. No coverage, event accuracy,
//! UTC provenance or physical independence is inferred from successful parsing.

use std::collections::{BTreeMap, BTreeSet};
use std::error::Error;
use std::fmt;
use std::fs::File;
use std::io::{self, Read};
use std::path::Path;

use serde::Deserialize;
use sha2::{Digest, Sha256};
use virgostars_events_core::{
    point_relationships::{DeclaredContinuousOpposition, LegacyOppositePair},
    BodyId, TimestampMicros,
};

/// Classify a caller-declared legacy-derived pair; this does not query a source.
/// The caller must establish the point convention and availability throughout
/// the requested interval. Names alone do not establish either condition.
pub fn declared_legacy_opposition(
    a: &str,
    b: &str,
    start_us: i64,
    end_us: i64,
) -> Result<Option<DeclaredContinuousOpposition>, LegacyAspectError> {
    if start_us >= end_us {
        return Err(LegacyAspectError::Invalid(
            "empty or reversed query interval",
        ));
    }
    let a = BodyId::try_from(a).map_err(|_| LegacyAspectError::Invalid("invalid body"))?;
    let b = BodyId::try_from(b).map_err(|_| LegacyAspectError::Invalid("invalid body"))?;
    if a == b {
        return Err(LegacyAspectError::Invalid("bodies must be distinct"));
    }
    LegacyOppositePair::from_legacy_names(&a, &b)
        .map(|pair| {
            pair.declared_over(TimestampMicros::new(start_us), TimestampMicros::new(end_us))
                .map_err(|_| LegacyAspectError::Invalid("empty or reversed query interval"))
        })
        .transpose()
}

const MAX_FILE_BYTES: u64 = 64 * 1024 * 1024;
const MICROS_PER_SECOND: i64 = 1_000_000;
const MAX_COLLECTION_ARCHIVES: usize = 4096;
const MAX_COLLECTION_OCCURRENCES_PER_QUERY: usize = 100_000;

/// Legacy files have no time scale or offset. The caller must choose explicitly.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum LegacyTimeInterpretation {
    /// Treat the recorded proleptic Gregorian wall clock as POSIX UTC.
    /// This is an assumption, not a verified property of the source.
    AssumeUtcPosix,
}

/// Exact longitudinal aspect type recorded by the legacy generator.
#[derive(Clone, Copy, Debug, Eq, Ord, PartialEq, PartialOrd)]
pub enum LegacyAspectKind {
    Conjunction,
    Sextile,
    Square,
    Trine,
    Opposition,
}

/// One recorded exact time, not a verified astronomical event or coverage proof.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct LegacyAspectRecord {
    pub timestamp_us: i64,
    pub body_a: BodyId,
    pub body_b: BodyId,
    pub kind: LegacyAspectKind,
    /// Zero-based source row and position within its `dateEffettive` list.
    pub source_row: usize,
    pub source_occurrence: usize,
}

/// Trace of one recorded occurrence in one authenticated source file.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct LegacyAspectSource {
    pub sha256: String,
    pub source_row: usize,
    pub source_occurrence: usize,
}

/// Records with identical timestamp, canonical body pair and aspect are grouped.
/// Equal keys do not prove that the sources describe the same physical event.
#[derive(Clone, Debug, Eq, PartialEq)]
pub struct LegacyAspectGroupedRecord {
    pub timestamp_us: i64,
    pub body_a: BodyId,
    pub body_b: BodyId,
    pub kind: LegacyAspectKind,
    pub sources: Vec<LegacyAspectSource>,
}

/// An explicit collection of individually authenticated, unreviewed archives.
/// No filenames, years, completeness or scientific accuracy are inferred.
pub struct LegacyAspectCollection {
    archives: Vec<LegacyAspectArchive>,
}

impl LegacyAspectCollection {
    /// Takes already opened archives; duplicate source digests are rejected.
    pub fn new(archives: Vec<LegacyAspectArchive>) -> Result<Self, LegacyAspectError> {
        if archives.is_empty() || archives.len() > MAX_COLLECTION_ARCHIVES {
            return Err(LegacyAspectError::Invalid(
                "collection requires 1 to 4096 archives",
            ));
        }
        let mut seen = BTreeSet::new();
        let interpretation = archives[0].time_interpretation();
        for archive in &archives {
            if archive.time_interpretation() != interpretation {
                return Err(LegacyAspectError::Invalid("mixed time interpretations"));
            }
            if !seen.insert(archive.verified_sha256()) {
                return Err(LegacyAspectError::Invalid(
                    "duplicate collection source digest",
                ));
            }
        }
        Ok(Self { archives })
    }

    pub fn len(&self) -> usize {
        self.archives.len()
    }

    pub fn is_empty(&self) -> bool {
        self.archives.is_empty()
    }

    pub fn coverage_reviewed(&self) -> bool {
        false
    }

    pub fn time_interpretation(&self) -> LegacyTimeInterpretation {
        self.archives[0].time_interpretation()
    }

    /// Group exact matching keys in `[start_us, end_us)`, retaining every
    /// source occurrence. A large query fails rather than silently truncating.
    pub fn between(
        &self,
        start_us: i64,
        end_us: i64,
    ) -> Result<Vec<LegacyAspectGroupedRecord>, LegacyAspectError> {
        if start_us >= end_us {
            return Err(LegacyAspectError::Invalid(
                "empty or reversed query interval",
            ));
        }
        let mut total = 0_usize;
        let mut grouped = BTreeMap::new();
        for archive in &self.archives {
            let records = archive.between(start_us, end_us)?;
            total = total
                .checked_add(records.len())
                .ok_or(LegacyAspectError::Invalid(
                    "query occurrence count overflow",
                ))?;
            if total > MAX_COLLECTION_OCCURRENCES_PER_QUERY {
                return Err(LegacyAspectError::Invalid(
                    "query exceeds 100000 source occurrences; narrow the interval",
                ));
            }
            for record in records {
                let key = (
                    record.timestamp_us,
                    record.body_a.clone(),
                    record.body_b.clone(),
                    record.kind,
                );
                grouped
                    .entry(key)
                    .or_insert_with(Vec::new)
                    .push(LegacyAspectSource {
                        sha256: archive.sha256.clone(),
                        source_row: record.source_row,
                        source_occurrence: record.source_occurrence,
                    });
            }
        }
        Ok(grouped
            .into_iter()
            .map(|((timestamp_us, body_a, body_b, kind), mut sources)| {
                sources.sort_by(|a, b| {
                    (&a.sha256, a.source_row, a.source_occurrence).cmp(&(
                        &b.sha256,
                        b.source_row,
                        b.source_occurrence,
                    ))
                });
                LegacyAspectGroupedRecord {
                    timestamp_us,
                    body_a,
                    body_b,
                    kind,
                    sources,
                }
            })
            .collect())
    }
}

#[derive(Debug)]
pub enum LegacyAspectError {
    Io(io::Error),
    Invalid(&'static str),
    DigestMismatch,
    Json(serde_json::Error),
}

impl fmt::Display for LegacyAspectError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::Io(error) => write!(f, "aspect source I/O: {error}"),
            Self::Invalid(message) => write!(f, "invalid aspect source: {message}"),
            Self::DigestMismatch => f.write_str("aspect source SHA-256 mismatch"),
            Self::Json(error) => write!(f, "invalid aspect JSON: {error}"),
        }
    }
}
impl Error for LegacyAspectError {}
impl From<io::Error> for LegacyAspectError {
    fn from(error: io::Error) -> Self {
        Self::Io(error)
    }
}
impl From<serde_json::Error> for LegacyAspectError {
    fn from(error: serde_json::Error) -> Self {
        Self::Json(error)
    }
}

#[derive(Deserialize)]
struct SourceRow {
    aspetto: String,
    #[serde(rename = "elA")]
    body_a: String,
    #[serde(rename = "elB")]
    body_b: String,
    #[serde(rename = "dataIngresso")]
    entry: String,
    #[serde(rename = "dataUscita")]
    exit: String,
    #[serde(rename = "dateEffettive")]
    times: Vec<String>,
}

/// Immutable in-memory index of one SHA-authenticated legacy JSON file.
///
/// Only five requested aspect types are retained. Semisextiles and quincunxes
/// are ignored explicitly; unknown aspect types and malformed rows fail closed.
/// An empty result never establishes absence or completeness. Repeated events
/// spanning different source files can be grouped by `LegacyAspectCollection`.
pub struct LegacyAspectArchive {
    sha256: String,
    time_interpretation: LegacyTimeInterpretation,
    records: Vec<LegacyAspectRecord>,
}

impl LegacyAspectArchive {
    pub fn open(
        path: impl AsRef<Path>,
        expected_sha256: &str,
        time_interpretation: LegacyTimeInterpretation,
    ) -> Result<Self, LegacyAspectError> {
        if expected_sha256.len() != 64
            || !expected_sha256
                .bytes()
                .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
        {
            return Err(LegacyAspectError::Invalid(
                "expected SHA-256 must be 64 lowercase hex characters",
            ));
        }
        let file = File::open(path)?;
        let mut bytes = Vec::new();
        file.take(MAX_FILE_BYTES + 1).read_to_end(&mut bytes)?;
        if bytes.len() as u64 > MAX_FILE_BYTES {
            return Err(LegacyAspectError::Invalid("source exceeds 64 MiB"));
        }
        let sha256 = format!("{:x}", Sha256::digest(&bytes));
        if sha256 != expected_sha256 {
            return Err(LegacyAspectError::DigestMismatch);
        }
        let rows: Vec<SourceRow> = serde_json::from_slice(&bytes)?;
        let mut records = Vec::new();
        for (source_row, row) in rows.into_iter().enumerate() {
            let kind = match row.aspetto.as_str() {
                "congiunzione" => LegacyAspectKind::Conjunction,
                "sestile" => LegacyAspectKind::Sextile,
                "quadrato" => LegacyAspectKind::Square,
                "trigono" => LegacyAspectKind::Trine,
                "opposizione" => LegacyAspectKind::Opposition,
                "semisestile" | "quinconce" => continue,
                _ => return Err(LegacyAspectError::Invalid("unknown aspect type")),
            };
            if row.body_a.len() > 128 || row.body_b.len() > 128 {
                return Err(LegacyAspectError::Invalid("body identifier too long"));
            }
            let first = BodyId::try_from(row.body_a.as_str())
                .map_err(|_| LegacyAspectError::Invalid("invalid first body"))?;
            let second = BodyId::try_from(row.body_b.as_str())
                .map_err(|_| LegacyAspectError::Invalid("invalid second body"))?;
            if first == second {
                return Err(LegacyAspectError::Invalid("aspect bodies must differ"));
            }
            let (a, b) = if first < second {
                (first, second)
            } else {
                (second, first)
            };
            let entry = parse_naive_utc(&row.entry)?;
            let exit = parse_naive_utc(&row.exit)?;
            if entry > exit {
                return Err(LegacyAspectError::Invalid("reversed orb window"));
            }
            for (source_occurrence, time) in row.times.iter().enumerate() {
                let timestamp_us = parse_naive_utc(time)?;
                if timestamp_us < entry || timestamp_us > exit {
                    return Err(LegacyAspectError::Invalid("exact time outside orb window"));
                }
                records.push(LegacyAspectRecord {
                    timestamp_us,
                    body_a: a.clone(),
                    body_b: b.clone(),
                    kind,
                    source_row,
                    source_occurrence,
                });
            }
        }
        records.sort_by(|a, b| {
            (a.timestamp_us, &a.body_a, &a.body_b, a.kind).cmp(&(
                b.timestamp_us,
                &b.body_a,
                &b.body_b,
                b.kind,
            ))
        });
        if records.windows(2).any(|w| {
            w[0].timestamp_us == w[1].timestamp_us
                && w[0].body_a == w[1].body_a
                && w[0].body_b == w[1].body_b
                && w[0].kind == w[1].kind
        }) {
            return Err(LegacyAspectError::Invalid("duplicate exact aspect"));
        }
        Ok(Self {
            sha256,
            time_interpretation,
            records,
        })
    }

    pub fn verified_sha256(&self) -> &str {
        &self.sha256
    }
    /// Time interpretation selected by the caller, not verified source provenance.
    pub fn time_interpretation(&self) -> LegacyTimeInterpretation {
        self.time_interpretation
    }
    /// Source records contain no reviewed scientific coverage declaration.
    pub fn coverage_reviewed(&self) -> bool {
        false
    }
    pub fn len(&self) -> usize {
        self.records.len()
    }
    pub fn is_empty(&self) -> bool {
        self.records.is_empty()
    }

    /// Recorded events in `[start_us, end_us)`, sorted by time, pair and type.
    pub fn between(
        &self,
        start_us: i64,
        end_us: i64,
    ) -> Result<&[LegacyAspectRecord], LegacyAspectError> {
        if start_us >= end_us {
            return Err(LegacyAspectError::Invalid(
                "empty or reversed query interval",
            ));
        }
        let start = self
            .records
            .partition_point(|event| event.timestamp_us < start_us);
        let end = self
            .records
            .partition_point(|event| event.timestamp_us < end_us);
        Ok(&self.records[start..end])
    }

    /// Filter recorded events by an unordered body pair and optional type.
    pub fn between_pair<'a>(
        &'a self,
        first: &str,
        second: &str,
        kind: Option<LegacyAspectKind>,
        start_us: i64,
        end_us: i64,
    ) -> Result<impl Iterator<Item = &'a LegacyAspectRecord> + 'a, LegacyAspectError> {
        let first = BodyId::try_from(first)
            .map_err(|_| LegacyAspectError::Invalid("invalid first body"))?;
        let second = BodyId::try_from(second)
            .map_err(|_| LegacyAspectError::Invalid("invalid second body"))?;
        if first == second {
            return Err(LegacyAspectError::Invalid("aspect bodies must differ"));
        }
        let (a, b) = if first < second {
            (first, second)
        } else {
            (second, first)
        };
        Ok(self.between(start_us, end_us)?.iter().filter(move |event| {
            event.body_a == a && event.body_b == b && kind.map_or(true, |k| k == event.kind)
        }))
    }
}

/// Convert an offset-free `YYYY-MM-DD HH:MM:SS` with astronomical year 0000.
/// No leap seconds are representable and no historical UTC is inferred.
fn parse_naive_utc(value: &str) -> Result<i64, LegacyAspectError> {
    let bytes = value.as_bytes();
    let (negative_year, b) = match bytes.strip_prefix(b"-") {
        Some(rest) => (true, rest),
        None => (false, bytes),
    };
    if b.len() != 19
        || b[4] != b'-'
        || b[7] != b'-'
        || b[10] != b' '
        || b[13] != b':'
        || b[16] != b':'
    {
        return Err(LegacyAspectError::Invalid("invalid source timestamp shape"));
    }
    let number = |part: &[u8]| -> Result<i64, LegacyAspectError> {
        if !part.iter().all(u8::is_ascii_digit) {
            return Err(LegacyAspectError::Invalid("non-numeric source timestamp"));
        }
        Ok(part
            .iter()
            .fold(0_i64, |n, digit| n * 10 + i64::from(digit - b'0')))
    };
    let magnitude = number(&b[0..4])?;
    if negative_year && magnitude == 0 {
        return Err(LegacyAspectError::Invalid("negative zero year"));
    }
    let year = if negative_year { -magnitude } else { magnitude };
    let month = number(&b[5..7])?;
    let day = number(&b[8..10])?;
    let hour = number(&b[11..13])?;
    let minute = number(&b[14..16])?;
    let second = number(&b[17..19])?;
    let leap = year % 4 == 0 && (year % 100 != 0 || year % 400 == 0);
    let days = [
        31,
        if leap { 29 } else { 28 },
        31,
        30,
        31,
        30,
        31,
        31,
        30,
        31,
        30,
        31,
    ];
    if !(1..=12).contains(&month)
        || !(1..=days[month as usize - 1]).contains(&day)
        || hour > 23
        || minute > 59
        || second > 59
    {
        return Err(LegacyAspectError::Invalid(
            "invalid source calendar timestamp",
        ));
    }
    let y = year - i64::from(month <= 2);
    let era = y.div_euclid(400);
    let year_of_era = y - era * 400;
    let shifted_month = month + if month > 2 { -3 } else { 9 };
    let day_of_year = (153 * shifted_month + 2) / 5 + day - 1;
    let day_of_era = year_of_era * 365 + year_of_era / 4 - year_of_era / 100 + day_of_year;
    let days_since_epoch = era * 146_097 + day_of_era - 719_468;
    Ok((days_since_epoch * 86_400 + hour * 3_600 + minute * 60 + second) * MICROS_PER_SECOND)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn proleptic_gregorian_converts_year_zero_and_unix_boundaries() {
        assert_eq!(parse_naive_utc("1970-01-01 00:00:00").unwrap(), 0);
        assert_eq!(parse_naive_utc("1969-12-31 23:59:59").unwrap(), -1_000_000);
        assert_eq!(
            parse_naive_utc("0000-01-01 00:00:00").unwrap(),
            -62_167_219_200_000_000
        );
        assert_eq!(
            parse_naive_utc("0001-01-01 00:00:00").unwrap(),
            -62_135_596_800_000_000
        );
        assert!(parse_naive_utc("0000-02-29 00:00:00").is_ok());
        assert!(parse_naive_utc("0001-02-29 00:00:00").is_err());
        assert_eq!(
            parse_naive_utc("-0001-12-31 23:59:59").unwrap(),
            parse_naive_utc("0000-01-01 00:00:00").unwrap() - 1_000_000
        );
        assert!(parse_naive_utc("-0004-02-29 00:00:00").is_ok());
        assert!(parse_naive_utc("-0001-02-29 00:00:00").is_err());
        assert!(parse_naive_utc("-0000-01-01 00:00:00").is_err());
        assert!(parse_naive_utc("+0001-01-01 00:00:00").is_err());
        assert!(parse_naive_utc("2000-01-01 00:00:60").is_err());
    }
}
