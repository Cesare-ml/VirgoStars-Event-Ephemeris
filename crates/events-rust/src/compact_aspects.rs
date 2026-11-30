/*
 * Common Public Attribution License Version 1.0 (CPAL-1.0).
 * Original Developer: Cesare-ml (VirgoStars project).
 * Copyright (c) 2026 Cesare-ml. All Rights Reserved.
 * Powered by VirgoStars — https://www.virgostars.it/
 * Modification (2026-11-30): experimental compact recorded-aspect archive.
 */
//! VSE-AS02 is an experimental recorded-event format, not VSEPH v1.
//!
//! It stores exact occurrences with source digests and row/occurrence indices.
//! It does not store orb windows, original source files, generation provenance,
//! reviewed coverage, scientific accuracy or a verified historical time scale.

use std::collections::{BTreeMap, BTreeSet};
use std::io::{Cursor, Read, Write};
use std::path::Path;

use flate2::{bufread::GzDecoder, write::GzEncoder, Compression};
use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha256};
use virgostars_events_core::BodyId;

use crate::legacy_aspects::{LegacyAspectArchive, LegacyAspectError, LegacyAspectKind};

const MAGIC: &[u8; 8] = b"VSE-AS02";
const WIDTH: usize = 19;
const CHUNK_RECORDS: usize = 2048;
const MAX_HEADER: usize = 1_048_576;
const MAX_SOURCES: usize = 4096;
const MAX_BODIES: usize = 255;
const MAX_RECORDS: usize = 6_000_000;
const MAX_FILE: u64 = 128 * 1024 * 1024;
const MAX_QUERY: usize = 100_000;

#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct Header {
    format: String,
    time_interpretation: String,
    coverage_certified: bool,
    accuracy_verified: bool,
    orb_windows_included: bool,
    source_generation_metadata_included: bool,
    bodies: Vec<String>,
    sources: Vec<String>,
    record_count: u32,
    chunks: Vec<ChunkHeader>,
}

#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
struct ChunkHeader {
    first_us: i64,
    last_us: i64,
    count: u32,
    compressed_len: u32,
    record_sha256: String,
}

struct Chunk {
    header: ChunkHeader,
    offset: usize,
}

/// One recorded occurrence. Body and source IDs index this archive's catalog.
#[derive(Clone, Copy, Debug, Eq, Ord, PartialEq, PartialOrd)]
pub struct CompactAspectOccurrence {
    pub timestamp_us: i64,
    pub body_a_id: u8,
    pub body_b_id: u8,
    pub aspect_id: u8,
    pub source_id: u16,
    pub source_row: u32,
    pub source_occurrence: u16,
}

fn hash(bytes: &[u8]) -> String {
    format!("{:x}", Sha256::digest(bytes))
}

fn valid_hash(s: &str) -> bool {
    s.len() == 64
        && s.bytes()
            .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
}

fn aspect_id(kind: LegacyAspectKind) -> u8 {
    match kind {
        LegacyAspectKind::Conjunction => 0,
        LegacyAspectKind::Sextile => 1,
        LegacyAspectKind::Square => 2,
        LegacyAspectKind::Trine => 3,
        LegacyAspectKind::Opposition => 4,
    }
}

/// Stable aspect IDs for this experimental format.
pub fn aspect_from_id(id: u8) -> Option<LegacyAspectKind> {
    match id {
        0 => Some(LegacyAspectKind::Conjunction),
        1 => Some(LegacyAspectKind::Sextile),
        2 => Some(LegacyAspectKind::Square),
        3 => Some(LegacyAspectKind::Trine),
        4 => Some(LegacyAspectKind::Opposition),
        _ => None,
    }
}

fn write_record(record: &CompactAspectOccurrence, out: &mut Vec<u8>) {
    out.extend_from_slice(&record.timestamp_us.to_le_bytes());
    out.extend_from_slice(&record.source_id.to_le_bytes());
    out.extend_from_slice(&record.source_row.to_le_bytes());
    out.extend_from_slice(&record.source_occurrence.to_le_bytes());
    out.extend_from_slice(&[record.body_a_id, record.body_b_id, record.aspect_id]);
}

fn read_record(bytes: &[u8]) -> CompactAspectOccurrence {
    CompactAspectOccurrence {
        timestamp_us: i64::from_le_bytes(bytes[0..8].try_into().expect("fixed width")),
        source_id: u16::from_le_bytes(bytes[8..10].try_into().expect("fixed width")),
        source_row: u32::from_le_bytes(bytes[10..14].try_into().expect("fixed width")),
        source_occurrence: u16::from_le_bytes(bytes[14..16].try_into().expect("fixed width")),
        body_a_id: bytes[16],
        body_b_id: bytes[17],
        aspect_id: bytes[18],
    }
}

/// Encode authenticated legacy archives deterministically, preserving every
/// recorded occurrence. The result remains unreviewed and has no orb windows.
/// The caller controls how the resulting bytes are stored; no file is written.
pub fn encode(archives: &[LegacyAspectArchive]) -> Result<Vec<u8>, LegacyAspectError> {
    if archives.is_empty() || archives.len() > MAX_SOURCES {
        return Err(LegacyAspectError::Invalid(
            "compact archive requires 1 to 4096 sources",
        ));
    }
    let mut ordered: Vec<_> = archives.iter().collect();
    ordered.sort_by_key(|a| a.verified_sha256());
    if ordered
        .windows(2)
        .any(|w| w[0].verified_sha256() == w[1].verified_sha256())
    {
        return Err(LegacyAspectError::Invalid("duplicate source digest"));
    }
    let count = ordered
        .iter()
        .try_fold(0_usize, |sum, a| sum.checked_add(a.len()))
        .ok_or(LegacyAspectError::Invalid("record count overflow"))?;
    if count > MAX_RECORDS {
        return Err(LegacyAspectError::Invalid(
            "compact archive exceeds record limit",
        ));
    }
    let mut names = BTreeSet::new();
    for archive in &ordered {
        for record in archive.between(i64::MIN, i64::MAX)? {
            names.insert(record.body_a.as_str().to_owned());
            names.insert(record.body_b.as_str().to_owned());
        }
    }
    if names.len() > MAX_BODIES {
        return Err(LegacyAspectError::Invalid(
            "compact archive exceeds body limit",
        ));
    }
    let bodies: Vec<String> = names.into_iter().collect();
    let ids: BTreeMap<&str, u8> = bodies
        .iter()
        .enumerate()
        .map(|(i, n)| (n.as_str(), i as u8))
        .collect();
    let mut records = Vec::with_capacity(count);
    for (source_id, archive) in ordered.iter().enumerate() {
        for record in archive.between(i64::MIN, i64::MAX)? {
            records.push(CompactAspectOccurrence {
                timestamp_us: record.timestamp_us,
                body_a_id: ids[record.body_a.as_str()],
                body_b_id: ids[record.body_b.as_str()],
                aspect_id: aspect_id(record.kind),
                source_id: source_id as u16,
                source_row: u32::try_from(record.source_row)
                    .map_err(|_| LegacyAspectError::Invalid("source row overflow"))?,
                source_occurrence: u16::try_from(record.source_occurrence)
                    .map_err(|_| LegacyAspectError::Invalid("source occurrence overflow"))?,
            });
        }
    }
    records.sort_unstable();
    if records.windows(2).any(|w| w[0] == w[1]) {
        return Err(LegacyAspectError::Invalid("duplicate compact occurrence"));
    }
    let mut chunks = Vec::new();
    let mut payload = Vec::new();
    for group in records.chunks(CHUNK_RECORDS) {
        let mut raw = Vec::with_capacity(group.len() * WIDTH);
        for record in group {
            write_record(record, &mut raw);
        }
        let mut gzip = GzEncoder::new(Vec::new(), Compression::default());
        gzip.write_all(&raw)?;
        let compressed = gzip.finish()?;
        chunks.push(ChunkHeader {
            first_us: group.first().expect("nonempty chunk").timestamp_us,
            last_us: group.last().expect("nonempty chunk").timestamp_us,
            count: group.len() as u32,
            compressed_len: compressed.len() as u32,
            record_sha256: hash(&raw),
        });
        payload.extend_from_slice(&compressed);
    }
    let header = Header {
        format: "VSE-AS02".into(),
        time_interpretation: "assumed_utc_posix".into(),
        coverage_certified: false,
        accuracy_verified: false,
        orb_windows_included: false,
        source_generation_metadata_included: false,
        bodies,
        sources: ordered
            .iter()
            .map(|a| a.verified_sha256().to_owned())
            .collect(),
        record_count: count as u32,
        chunks,
    };
    let header_bytes = serde_json::to_vec(&header)?;
    if header_bytes.len() > MAX_HEADER {
        return Err(LegacyAspectError::Invalid("compact header too large"));
    }
    let mut result = Vec::with_capacity(12 + header_bytes.len() + payload.len());
    result.extend_from_slice(MAGIC);
    result.extend_from_slice(&(header_bytes.len() as u32).to_le_bytes());
    result.extend_from_slice(&header_bytes);
    result.extend_from_slice(&payload);
    if result.len() as u64 > MAX_FILE {
        return Err(LegacyAspectError::Invalid("compact archive too large"));
    }
    Ok(result)
}

/// A digest-authenticated compressed snapshot with on-demand chunk decoding.
pub struct CompactAspectArchive {
    sha256: String,
    bodies: Vec<String>,
    sources: Vec<String>,
    bytes: Vec<u8>,
    chunks: Vec<Chunk>,
    count: usize,
}

impl CompactAspectArchive {
    /// Open the exact supplied bytes after checking a separately trusted digest.
    /// The UTC/POSIX interpretation must be explicitly acknowledged by caller.
    pub fn open(
        path: impl AsRef<Path>,
        expected: &str,
        assume_utc_posix: bool,
    ) -> Result<Self, LegacyAspectError> {
        if !assume_utc_posix {
            return Err(LegacyAspectError::Invalid(
                "explicit UTC/POSIX assumption required",
            ));
        }
        if !valid_hash(expected) {
            return Err(LegacyAspectError::Invalid("invalid compact SHA-256"));
        }
        let mut bytes = Vec::new();
        std::fs::File::open(path)?
            .take(MAX_FILE + 1)
            .read_to_end(&mut bytes)?;
        if bytes.len() as u64 > MAX_FILE {
            return Err(LegacyAspectError::Invalid("compact archive too large"));
        }
        if hash(&bytes) != expected {
            return Err(LegacyAspectError::DigestMismatch);
        }
        Self::from_verified_bytes(bytes, expected.to_owned())
    }

    fn from_verified_bytes(bytes: Vec<u8>, sha256: String) -> Result<Self, LegacyAspectError> {
        if bytes.len() < 12 || &bytes[..8] != MAGIC {
            return Err(LegacyAspectError::Invalid("invalid compact magic"));
        }
        let header_len = u32::from_le_bytes(bytes[8..12].try_into().expect("fixed width")) as usize;
        let end = 12_usize
            .checked_add(header_len)
            .ok_or(LegacyAspectError::Invalid("header overflow"))?;
        if header_len == 0 || header_len > MAX_HEADER || end > bytes.len() {
            return Err(LegacyAspectError::Invalid("invalid compact header length"));
        }
        let header: Header = serde_json::from_slice(&bytes[12..end])?;
        if header.format != "VSE-AS02"
            || header.time_interpretation != "assumed_utc_posix"
            || header.coverage_certified
            || header.accuracy_verified
            || header.orb_windows_included
            || header.source_generation_metadata_included
            || header.sources.is_empty()
            || header.sources.len() > MAX_SOURCES
            || header.bodies.len() > MAX_BODIES
            || header.record_count as usize > MAX_RECORDS
            || header.sources.iter().any(|s| !valid_hash(s))
            || header.sources.windows(2).any(|w| w[0] >= w[1])
            || header.bodies.windows(2).any(|w| w[0] >= w[1])
            || header
                .bodies
                .iter()
                .any(|s| s.len() > 128 || BodyId::try_from(s.as_str()).is_err())
        {
            return Err(LegacyAspectError::Invalid("invalid compact metadata"));
        }
        let mut offset = end;
        let mut total = 0_usize;
        let mut previous_last = None;
        let mut chunks = Vec::with_capacity(header.chunks.len());
        if header.chunks.len() > MAX_RECORDS.div_ceil(CHUNK_RECORDS) {
            return Err(LegacyAspectError::Invalid("too many compact chunks"));
        }
        for h in header.chunks {
            let count = h.count as usize;
            if count == 0
                || count > CHUNK_RECORDS
                || h.compressed_len == 0
                || h.first_us > h.last_us
                || !valid_hash(&h.record_sha256)
                || previous_last.is_some_and(|last| last > h.first_us)
            {
                return Err(LegacyAspectError::Invalid("invalid compact chunk index"));
            }
            previous_last = Some(h.last_us);
            total = total
                .checked_add(count)
                .ok_or(LegacyAspectError::Invalid("count overflow"))?;
            let next = offset
                .checked_add(h.compressed_len as usize)
                .ok_or(LegacyAspectError::Invalid("chunk offset overflow"))?;
            if next > bytes.len() {
                return Err(LegacyAspectError::Invalid("truncated compact chunk"));
            }
            chunks.push(Chunk { header: h, offset });
            offset = next;
        }
        if total != header.record_count as usize || offset != bytes.len() {
            return Err(LegacyAspectError::Invalid("invalid compact chunk lengths"));
        }
        Ok(Self {
            sha256,
            bodies: header.bodies,
            sources: header.sources,
            bytes,
            chunks,
            count: total,
        })
    }

    pub fn verified_sha256(&self) -> &str {
        &self.sha256
    }
    pub fn bodies(&self) -> &[String] {
        &self.bodies
    }
    pub fn source_sha256(&self) -> &[String] {
        &self.sources
    }
    pub fn len(&self) -> usize {
        self.count
    }
    pub fn is_empty(&self) -> bool {
        self.count == 0
    }
    /// A successful parse never certifies astronomical coverage.
    pub fn coverage_certified(&self) -> bool {
        false
    }

    /// Return recorded occurrences in a half-open POSIX microsecond interval.
    pub fn between(
        &self,
        start: i64,
        end: i64,
    ) -> Result<Vec<CompactAspectOccurrence>, LegacyAspectError> {
        if start >= end {
            return Err(LegacyAspectError::Invalid(
                "empty or reversed query interval",
            ));
        }
        let a = self.chunks.partition_point(|c| c.header.last_us < start);
        let b = self.chunks.partition_point(|c| c.header.first_us < end);
        let mut result = Vec::new();
        let mut previous = None;
        for chunk in &self.chunks[a..b.max(a)] {
            let h = &chunk.header;
            let expected_len = h.count as usize * WIDTH;
            let compressed = &self.bytes[chunk.offset..chunk.offset + h.compressed_len as usize];
            let mut decoder = GzDecoder::new(Cursor::new(compressed));
            let mut raw = Vec::with_capacity(expected_len);
            decoder
                .by_ref()
                .take(expected_len as u64 + 1)
                .read_to_end(&mut raw)?;
            if raw.len() != expected_len
                || decoder.into_inner().position() as usize != compressed.len()
                || hash(&raw) != h.record_sha256
            {
                return Err(LegacyAspectError::Invalid("invalid compact chunk payload"));
            }
            let records: Vec<_> = raw.chunks_exact(WIDTH).map(read_record).collect();
            if records.first().map(|r| r.timestamp_us) != Some(h.first_us)
                || records.last().map(|r| r.timestamp_us) != Some(h.last_us)
                || records.windows(2).any(|w| w[0] >= w[1])
                || previous.is_some_and(|r| r >= records[0])
                || records.iter().any(|r| {
                    r.body_a_id >= r.body_b_id
                        || usize::from(r.body_b_id) >= self.bodies.len()
                        || usize::from(r.source_id) >= self.sources.len()
                        || aspect_from_id(r.aspect_id).is_none()
                })
            {
                return Err(LegacyAspectError::Invalid("invalid compact records"));
            }
            previous = records.last().copied();
            for record in records
                .into_iter()
                .filter(|r| r.timestamp_us >= start && r.timestamp_us < end)
            {
                if result.len() == MAX_QUERY {
                    return Err(LegacyAspectError::Invalid(
                        "compact query exceeds 100000 occurrences",
                    ));
                }
                result.push(record);
            }
        }
        Ok(result)
    }
}
