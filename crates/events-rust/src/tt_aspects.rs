/*
 * SPDX-License-Identifier: CPAL-1.0
 * Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
 */
//! Offline reader for the generated VSE-TT01 dataset. The byte and interval
//! checks are independent of any scientific acceptance of its candidates.

use super::tt_navigation::Query;
use flate2::bufread::GzDecoder;
use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha256};
#[cfg(not(all(target_arch = "wasm32", target_os = "unknown")))]
use std::fs::File;
use std::io::Read;
use std::path::{Path, PathBuf};

const FORMAT: &str = "VSE-TT01";
const HEADER: usize = 44;
const WIDTH: usize = 8;
const DAY: u32 = 8_640_000;
const MAX_SHARD: usize = 512 * 1024;
pub(super) const MAX_MANIFEST: usize = 2 * 1024 * 1024;
pub(super) const FIRST_YEAR: i16 = -5000;
pub(super) const LAST_YEAR: i16 = 5000;
const MAX_ROWS: usize = 50_000;
const TARGETS: [u16; 8] = [0, 60, 90, 120, 180, 240, 270, 300];
const ASPECTS: [&str; 8] = [
    "conjunction",
    "sextile",
    "square",
    "trine",
    "opposition",
    "trine",
    "square",
    "sextile",
];
const OPPOSITIONS: [[u8; 2]; 2] = [[10, 11], [12, 13]];
pub const BODIES: [&str; 14] = [
    "Sun",
    "Moon",
    "Mercury",
    "Venus",
    "Mars",
    "Jupiter",
    "Saturn",
    "Uranus",
    "Neptune",
    "Pluto",
    "true Node",
    "true Node Sud",
    "osc. Apogee",
    "osc. Perigee",
];

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Manifest {
    format: String,
    run_sha256: String,
    years: Vec<Shard>,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Shard {
    year: i16,
    sha256: String,
    count: usize,
}

#[derive(Deserialize)]
struct Run {
    format: String,
    time_scale: String,
    start_year: i16,
    end_year: i16,
    step_centiseconds: u32,
    bodies: [String; 14],
    targets_degrees: [u16; 8],
    continuous_oppositions: [[u8; 2]; 2],
    accuracy_verified: bool,
    coverage_certified: bool,
    safe_to_import: bool,
    provider: Provider,
}

#[derive(Deserialize, Serialize)]
struct Provider {
    engine: String,
    version: String,
    addon_sha256: String,
    wrapper_sha256: String,
    kernel_sha256: String,
    frame: String,
    kernel_use_independently_traced: bool,
}

#[derive(PartialOrd, Ord, PartialEq, Eq)]
struct Row {
    start: u32,
    body_a: u8,
    body_b: u8,
    code: u8,
    width: u8,
}

/// One numerical TT bracket from the recorded scan model.
#[derive(Debug, Serialize)]
pub struct TtAspect {
    pub body_a: &'static str,
    pub body_b: &'static str,
    pub aspect: &'static str,
    pub target_degrees: u16,
    pub start_jd_tt: f64,
    pub end_jd_tt: f64,
    pub solar_review: bool,
    pub near_tangency: bool,
}

/// The manifest and the run descriptor are authenticated at open. Each
/// queried shard is authenticated and read from a bounded snapshot.
pub struct TtAspectDataset {
    dir: PathBuf,
    sha256: String,
    manifest: Manifest,
    run: Run,
}

/// Midnight JD TT of January 1 in the astronomical proleptic Gregorian calendar.
pub fn january1(year: impl Into<i32>) -> f64 {
    let year = i64::from(year.into());
    let days = 365 * year + (year + 3).div_euclid(4) - (year + 99).div_euclid(100)
        + (year + 399).div_euclid(400);
    1_721_059.5 + days as f64
}

pub(super) fn year_label(year: i16) -> String {
    format!(
        "{}{:04}",
        if year < 0 { "-" } else { "" },
        year.unsigned_abs()
    )
}

pub(super) fn is_sha(value: &str) -> bool {
    value.len() == 64
        && value
            .bytes()
            .all(|c| matches!(c, b'0'..=b'9' | b'a'..=b'f'))
}

pub(super) fn catalog_directory(path: &Path) -> Result<PathBuf, String> {
    #[cfg(all(target_arch = "wasm32", target_os = "unknown"))]
    return Ok(path.to_path_buf());
    #[cfg(not(all(target_arch = "wasm32", target_os = "unknown")))]
    path.canonicalize().map_err(|error| error.to_string())
}

#[cfg(not(all(target_arch = "wasm32", target_os = "unknown")))]
fn read_catalog_file(path: &Path, max: usize) -> Result<Vec<u8>, String> {
    let mut bytes = Vec::new();
    File::open(path)
        .and_then(|file| file.take(max as u64 + 1).read_to_end(&mut bytes))
        .map_err(|error| format!("{}: {error}", path.display()))?;
    Ok(bytes)
}

/// Bare WebAssembly has no filesystem. Only replace file acquisition, keeping
/// the same digest, size, format and review gates as on native platforms.
#[cfg(all(target_arch = "wasm32", target_os = "unknown"))]
pub mod wasm_source {
    use std::{cell::OnceCell, path::Path};

    type ReadFile = fn(&Path, usize) -> Result<Vec<u8>, String>;

    thread_local! {
        static READER: OnceCell<ReadFile> = const { OnceCell::new() };
    }

    pub fn install(reader: ReadFile) -> Result<(), String> {
        READER.with(|slot| {
            slot.set(reader)
                .map_err(|_| "catalog source already installed".into())
        })
    }

    pub(super) fn read_catalog_file(path: &Path, max: usize) -> Result<Vec<u8>, String> {
        READER.with(|slot| slot.get().ok_or("missing catalog source")?(path, max))
    }
}

#[cfg(all(target_arch = "wasm32", target_os = "unknown"))]
use wasm_source::read_catalog_file;

pub(super) fn read_pinned(path: &Path, digest: &str, max: usize) -> Result<Vec<u8>, String> {
    if !is_sha(digest) {
        return Err("expected lowercase SHA-256".into());
    }
    let bytes = read_catalog_file(path, max)?;
    if bytes.len() > max || format!("{:x}", Sha256::digest(&bytes)) != digest {
        return Err(format!("size or SHA-256 mismatch: {}", path.display()));
    }
    Ok(bytes)
}

fn check_run(run: &Run, manifest: &Manifest) -> Result<(), String> {
    if manifest.format != FORMAT
        || run.format != FORMAT
        || run.time_scale != "TT"
        || run.start_year > run.end_year
        || run.start_year < FIRST_YEAR
        || run.end_year > LAST_YEAR
        || ![DAY / 8, DAY / 16].contains(&run.step_centiseconds)
        || run.bodies.iter().map(String::as_str).ne(BODIES)
        || run.targets_degrees != TARGETS
        || run.continuous_oppositions != OPPOSITIONS
        || run.accuracy_verified
        || run.coverage_certified
        || run.safe_to_import
        || run.provider.engine != "Swiss Ephemeris"
        || run.provider.version.is_empty()
        || run.provider.frame != "Swiss apparent geocentric ecliptic of date for physical bodies; Swiss osculating lunar points"
        || run.provider.kernel_use_independently_traced
        || [
            &run.provider.addon_sha256,
            &run.provider.wrapper_sha256,
            &run.provider.kernel_sha256,
        ]
        .iter()
        .any(|value| !is_sha(value))
    {
        return Err("invalid VSE-TT01 run metadata".into());
    }
    let years = run.start_year..=run.end_year;
    if manifest.years.len() != years.len()
        || years.zip(&manifest.years).any(|(year, shard)| {
            shard.year != year || !is_sha(&shard.sha256) || !(1..=MAX_ROWS).contains(&shard.count)
        })
    {
        return Err("missing or invalid VSE-TT01 year entry".into());
    }
    Ok(())
}

fn decode_rows(bytes: &[u8], run_sha: &str, part: &Shard) -> Result<Vec<Row>, String> {
    if bytes.len() <= HEADER
        || &bytes[..8] != FORMAT.as_bytes()
        || bytes[8..40]
            .iter()
            .map(|b| format!("{b:02x}"))
            .collect::<String>()
            != run_sha
        || i16::from_le_bytes([bytes[40], bytes[41]]) != part.year
        || usize::from(u16::from_le_bytes([bytes[42], bytes[43]])) != part.count
    {
        return Err(format!("invalid VSE-TT01 header for {}", part.year));
    }
    let size = part.count * WIDTH;
    let mut raw = Vec::with_capacity(size);
    let mut decoder = GzDecoder::new(&bytes[HEADER..]);
    (&mut decoder)
        .take(size as u64 + 1)
        .read_to_end(&mut raw)
        .map_err(|error| error.to_string())?;
    if raw.len() != size || !decoder.into_inner().is_empty() {
        return Err(format!(
            "invalid VSE-TT01 compressed member for {}",
            part.year
        ));
    }
    let ticks = ((january1(part.year + 1) - january1(part.year)) as u32) * DAY;
    let mut rows = Vec::with_capacity(part.count);
    for data in raw.chunks_exact(WIDTH) {
        let row = Row {
            start: u32::from_le_bytes([data[0], data[1], data[2], data[3]]),
            width: data[4],
            body_a: data[5],
            body_b: data[6],
            code: data[7],
        };
        if row.start >= ticks
            || row.width > 100
            || row.start + u32::from(row.width) > ticks
            || row.body_a >= row.body_b
            || usize::from(row.body_b) >= BODIES.len()
            || OPPOSITIONS.contains(&[row.body_a, row.body_b])
            || row.code > 31
            || rows.last().is_some_and(|last| last >= &row)
        {
            return Err(format!(
                "invalid or unordered VSE-TT01 record in {}",
                part.year
            ));
        }
        rows.push(row);
    }
    Ok(rows)
}

impl TtAspectDataset {
    pub fn open(
        dir: impl AsRef<Path>,
        expected_sha256: &str,
        allow_unreviewed: bool,
    ) -> Result<Self, String> {
        if !allow_unreviewed {
            return Err("explicit consent to unreviewed candidate data is required".into());
        }
        let dir = catalog_directory(dir.as_ref())?;
        let bytes = read_pinned(&dir.join("manifest.json"), expected_sha256, MAX_MANIFEST)?;
        let manifest: Manifest = serde_json::from_slice(&bytes).map_err(|e| e.to_string())?;
        let bytes = read_pinned(&dir.join("run.json"), &manifest.run_sha256, 16 * 1024)?;
        let run = serde_json::from_slice(&bytes).map_err(|e| e.to_string())?;
        check_run(&run, &manifest)?;
        Ok(Self {
            dir,
            sha256: expected_sha256.to_owned(),
            manifest,
            run,
        })
    }

    fn rows(&self, part: &Shard) -> Result<Vec<Row>, String> {
        let file = self.dir.join(format!("{}.vst", year_label(part.year)));
        decode_rows(
            &read_pinned(&file, &part.sha256, MAX_SHARD)?,
            &self.manifest.run_sha256,
            part,
        )
    }

    /// Validate every annual file listed by the manifest.
    pub fn verify_all_json(&self) -> Result<String, String> {
        let mut count = 0;
        let mut solar = 0;
        let mut tangencies = 0;
        for part in &self.manifest.years {
            let rows = self.rows(part)?;
            count += rows.len();
            solar += rows.iter().filter(|row| row.code & 8 != 0).count();
            tangencies += rows.iter().filter(|row| row.code & 16 != 0).count();
        }
        Ok(serde_json::json!({
            "manifest_sha256": self.sha256, "time_scale": "TT", "years": self.manifest.years.len(),
            "records": count, "solar_review": solar, "near_tangency": tangencies,
            "start_year": self.run.start_year, "end_year": self.run.end_year,
            "accuracy_verified": false, "coverage_certified": false, "safe_to_import": false,
        })
        .to_string())
    }

    /// Match TT bracket starts in `[start, end)`. An end bracket may touch
    /// or extend past the query end. A directed filter uses output body order.
    pub fn between(
        &self,
        start: f64,
        end: f64,
        body_a: Option<&str>,
        body_b: Option<&str>,
        target: Option<u16>,
    ) -> Result<Vec<TtAspect>, String> {
        self.select(Query::Between(start, end), body_a, body_b, target)
    }

    /// First matching discrete bracket strictly after `at` JD TT, in file order.
    /// Only bracket starts are compared. Continuous oppositions have no rows.
    pub fn next(
        &self,
        at: f64,
        body_a: Option<&str>,
        body_b: Option<&str>,
        target: Option<u16>,
    ) -> Result<Option<TtAspect>, String> {
        Ok(self.select(Query::Next(at), body_a, body_b, target)?.pop())
    }

    /// Last matching discrete bracket strictly before `at` JD TT, in file order.
    /// No match in the scanned years returns `None`, without a coverage claim.
    pub fn previous(
        &self,
        at: f64,
        body_a: Option<&str>,
        body_b: Option<&str>,
        target: Option<u16>,
    ) -> Result<Option<TtAspect>, String> {
        Ok(self
            .select(Query::Previous(at), body_a, body_b, target)?
            .pop())
    }

    fn select(
        &self,
        query: Query,
        body_a: Option<&str>,
        body_b: Option<&str>,
        target: Option<u16>,
    ) -> Result<Vec<TtAspect>, String> {
        let parts = query.shards(&self.manifest.years, |part| part.year)?;
        if target.is_some_and(|target| !TARGETS.contains(&target)) {
            return Err("invalid directed target".into());
        }
        let index = |name| {
            BODIES
                .iter()
                .position(|&body| body == name)
                .map(|id| id as u8)
        };
        let pair = match (body_a, body_b) {
            (None, None) => None,
            (Some(a), Some(b)) if a != b => {
                let a = index(a).ok_or("unknown body")?;
                let b = index(b).ok_or("unknown body")?;
                Some([a.min(b), a.max(b)])
            }
            _ => return Err("provide two distinct bodies or neither".into()),
        };
        if query.is_navigation() && pair.is_some_and(|ids| OPPOSITIONS.contains(&ids)) {
            return Ok(Vec::new());
        }
        query.scan(
            parts,
            |part| Ok((january1(part.year), self.rows(part)?)),
            |origin, row| {
                let jd = origin + f64::from(row.start) / f64::from(DAY);
                let id = usize::from(row.code & 7);
                if !query.matches(jd)
                    || pair.is_some_and(|ids| ids != [row.body_a, row.body_b])
                    || target.is_some_and(|target| target != TARGETS[id])
                {
                    return None;
                }
                Some(TtAspect {
                    body_a: BODIES[usize::from(row.body_a)],
                    body_b: BODIES[usize::from(row.body_b)],
                    aspect: ASPECTS[id],
                    target_degrees: TARGETS[id],
                    start_jd_tt: jd,
                    end_jd_tt: origin
                        + f64::from(row.start + u32::from(row.width)) / f64::from(DAY),
                    solar_review: row.code & 8 != 0,
                    near_tangency: row.code & 16 != 0,
                })
            },
        )
    }

    pub fn query_json(
        &self,
        start: f64,
        end: f64,
        body_a: Option<&str>,
        body_b: Option<&str>,
        target: Option<u16>,
    ) -> Result<String, String> {
        self.response_json(self.between(start, end, body_a, body_b, target)?)
    }

    pub fn next_json(
        &self,
        at: f64,
        body_a: Option<&str>,
        body_b: Option<&str>,
        target: Option<u16>,
    ) -> Result<String, String> {
        self.response_json(self.select(Query::Next(at), body_a, body_b, target)?)
    }

    pub fn previous_json(
        &self,
        at: f64,
        body_a: Option<&str>,
        body_b: Option<&str>,
        target: Option<u16>,
    ) -> Result<String, String> {
        self.response_json(self.select(Query::Previous(at), body_a, body_b, target)?)
    }

    fn response_json(&self, events: Vec<TtAspect>) -> Result<String, String> {
        Ok(serde_json::json!({
            "manifest_sha256": self.sha256, "time_scale": "TT", "provider": self.run.provider,
            "accuracy_verified": false, "coverage_certified": false, "safe_to_import": false,
            "continuous_oppositions": OPPOSITIONS.map(|[a, b]| [BODIES[usize::from(a)], BODIES[usize::from(b)]]),
            "events": events,
        }).to_string())
    }
}
