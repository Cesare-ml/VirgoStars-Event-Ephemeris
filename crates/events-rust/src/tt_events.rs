/*
 * SPDX-License-Identifier: CPAL-1.0
 * Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
 */
//! Offline VSE-TE01 and VSE-TE02 TT event reader. Positions and events are computed by
//! development tools. Runtime access authenticates the manifest and shards.

use crate::tt_aspects::{
    is_sha, january1, read_pinned, year_label, TtAspectDataset, BODIES, FIRST_YEAR, LAST_YEAR,
    MAX_MANIFEST,
};
use crate::tt_navigation::Query;
use flate2::bufread::GzDecoder;
use serde::{Deserialize, Serialize};
use serde_json::Value;
use std::io::Read;
use std::path::{Path, PathBuf};
use std::str::FromStr;

const FORMAT: &str = "VSE-TE01";
const EXTENDED_FORMAT: &str = "VSE-TE02";
const DAY: i64 = 8_640_000;
const ORIGIN: f64 = 1_721_059.5;
const MAX_BYTES: usize = 512 * 1024;
const APSIS_PAD_YEARS: i16 = 3;
const LATITUDE_PAD_YEARS: i16 = 300;
const SPEED_SCALE: i64 = 1_000_000_000;
const MAX_SPEED: i64 = 360 * SPEED_SCALE;
const MAX_ROWS: usize = 10_000;
const SOLAR_REVIEW_MANIFEST: &str =
    "793de04728c3f9a1bb9855af326e1a5292e6fb51e0023bd0c97ac42b7fa24377";

/// Evidence for an individual speed peak. Neither status certifies its accuracy.
#[derive(Clone, Copy, Debug, Eq, PartialEq, Serialize)]
#[serde(rename_all = "snake_case")]
pub enum SolarReviewStatus {
    /// The published Horizons comparison failed at least one tolerance.
    HorizonsOutsideLimits,
    /// No matching speed-peak review is attached to this catalog row.
    Unreviewed,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq, Serialize)]
#[serde(rename_all = "snake_case")]
#[repr(u8)]
pub enum TtEventFamily {
    Ingress,
    Station,
    LunarPhase,
    SynodPhase,
    ApsisConjunction,
    SpeedPeak,
    LatitudeSynodPhase,
}

impl TtEventFamily {
    // Share the format's body restrictions with navigation, so impossible
    // filters never require opening every year in a long catalog.
    fn supports(self, body: u8, extended: bool) -> bool {
        match self {
            Self::Ingress | Self::Station => true,
            Self::LunarPhase => body == 1,
            Self::SynodPhase => (2..=11).contains(&body),
            Self::ApsisConjunction => (12..=13).contains(&body),
            Self::SpeedPeak => extended && body <= 9,
            Self::LatitudeSynodPhase => extended && (1..=9).contains(&body),
        }
    }
}

impl FromStr for TtEventFamily {
    type Err = String;

    fn from_str(value: &str) -> Result<Self, String> {
        match value {
            "ingress" => Ok(Self::Ingress),
            "station" => Ok(Self::Station),
            "lunar_phase" => Ok(Self::LunarPhase),
            "synod_phase" => Ok(Self::SynodPhase),
            "apsis_conjunction" => Ok(Self::ApsisConjunction),
            "speed_peak" => Ok(Self::SpeedPeak),
            "latitude_synod_phase" => Ok(Self::LatitudeSynodPhase),
            _ => Err("unknown TT event family".into()),
        }
    }
}

#[derive(Clone, Debug, Serialize)]
#[serde(tag = "family", rename_all = "snake_case")]
pub enum TtEventDetails {
    Ingress {
        sign_index: u8,
        motion_after: &'static str,
    },
    Station {
        motion_after: &'static str,
    },
    LunarPhase {
        phase: &'static str,
        elongation_degrees: u16,
        cycle_stage: &'static str,
    },
    SynodPhase {
        phase: &'static str,
    },
    ApsisConjunction {
        series_start_jd_tt: f64,
        series_index: u8,
        series_size: u8,
    },
    SpeedPeak {
        direction: &'static str,
        speed_degrees_per_day: f64,
        solar_review_status: SolarReviewStatus,
    },
    LatitudeSynodPhase {
        phase: &'static str,
        cycle_start_jd_tt: f64,
    },
}

#[derive(Clone, Debug, Serialize)]
pub struct TtEvent {
    pub body: &'static str,
    pub start_jd_tt: f64,
    pub end_jd_tt: f64,
    #[serde(flatten)]
    pub details: TtEventDetails,
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Manifest {
    format: String,
    time_scale: String,
    start_year: i16,
    end_year: i16,
    accuracy_verified: bool,
    coverage_certified: bool,
    safe_to_import: bool,
    aspects_sha256: String,
    event_grid_sha256: Vec<String>,
    provider: Value,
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
#[serde(deny_unknown_fields)]
struct Year {
    year: i16,
    rows: Vec<Vec<i64>>,
}

#[derive(Debug, Clone, Copy)]
struct SeriesMember {
    first: i64,
    index: u8,
    size: u8,
}

#[derive(Debug, Clone, Copy)]
enum Metadata {
    None,
    Apsis(SeriesMember),
    Speed(i64),
    LatitudeAnchor(i64),
}

#[derive(Debug)]
struct Row {
    start: u32,
    width: u8,
    body: u8,
    family: TtEventFamily,
    code: u8,
    metadata: Metadata,
}

fn absolute_tick(origin: f64, offset: i64) -> i64 {
    ((origin - ORIGIN) as i64) * DAY + offset
}

fn jd_from_tick(tick: i64) -> f64 {
    ORIGIN + tick as f64 / DAY as f64
}

impl Row {
    fn parse(
        raw: &[i64],
        origin: f64,
        next: f64,
        extended: bool,
        first_year: i16,
    ) -> Result<Self, String> {
        let [start, width, body, family, code, extra @ ..] = raw else {
            return Err("short TT event row".into());
        };
        let limit = ((next - origin) as i64) * DAY;
        if !(0..limit).contains(start)
            || !(0..=100).contains(width)
            || start + width > limit
            || !(0..BODIES.len() as i64).contains(body)
        {
            return Err("invalid TT event bracket or body".into());
        }
        let family = match (family, code) {
            (0, 0..=23) => TtEventFamily::Ingress,
            (1, 0..=1) => TtEventFamily::Station,
            (2, 0..=3) => TtEventFamily::LunarPhase,
            (3, 0..=3) if *body <= 9 || *code == 0 => TtEventFamily::SynodPhase,
            (4, 0) => TtEventFamily::ApsisConjunction,
            (5, 0..=1) => TtEventFamily::SpeedPeak,
            (6, 0..=3) => TtEventFamily::LatitudeSynodPhase,
            _ => return Err("invalid TT event family or code".into()),
        };
        if !family.supports(*body as u8, extended) {
            return Err("invalid TT event family or code".into());
        }
        let absolute = absolute_tick(origin, *start);
        let apsis_floor = if first_year < 0 {
            absolute_tick(january1(first_year - APSIS_PAD_YEARS), 0)
        } else {
            -1096 * DAY
        };
        let latitude_floor = absolute_tick(january1(first_year.min(0) - LATITUDE_PAD_YEARS), 0);
        let metadata = match (family, extra) {
            (TtEventFamily::ApsisConjunction, [first, index, size])
                if (apsis_floor..=absolute).contains(first)
                    && (1..=100).contains(size)
                    && (1..=*size).contains(index)
                    && (*index == 1) == (*first == absolute) =>
            {
                Metadata::Apsis(SeriesMember {
                    first: *first,
                    index: *index as u8,
                    size: *size as u8,
                })
            }
            (TtEventFamily::ApsisConjunction, _) => return Err("invalid TT apsis series".into()),
            (TtEventFamily::SpeedPeak, [speed])
                if (-MAX_SPEED..=MAX_SPEED).contains(speed)
                    && *speed != 0
                    && (*speed < 0) == (*code == 1) =>
            {
                Metadata::Speed(*speed)
            }
            (TtEventFamily::LatitudeSynodPhase, [anchor])
                if (latitude_floor..=absolute).contains(anchor)
                    && (*anchor == absolute) == (*code == 0) =>
            {
                Metadata::LatitudeAnchor(*anchor)
            }
            (TtEventFamily::SpeedPeak | TtEventFamily::LatitudeSynodPhase, _) => {
                return Err("invalid TT motion event metadata".into());
            }
            (_, []) => Metadata::None,
            _ => return Err("unexpected TT event row metadata".into()),
        };
        Ok(Self {
            start: *start as u32,
            width: *width as u8,
            body: *body as u8,
            family,
            code: *code as u8,
            metadata,
        })
    }

    fn key(&self) -> (u32, u8, u8, u8, u8) {
        (
            self.start,
            self.body,
            self.family as u8,
            self.code,
            self.width,
        )
    }

    fn jd(&self, origin: f64, offset: u32) -> f64 {
        // Use the same conversion for D1 and its cycle anchor in later rows.
        if self.family == TtEventFamily::LatitudeSynodPhase {
            jd_from_tick(absolute_tick(origin, i64::from(offset)))
        } else {
            origin + f64::from(offset) / DAY as f64
        }
    }

    fn solar_review_status(&self, origin: f64, sha256: &str, speed: i64) -> SolarReviewStatus {
        // Match the exact TE02 records behind the failed samples in
        // docs/evidence/tt-release-solar-horizons-1.1.0.json. Use integer
        // centiseconds and signed nanodegrees/day, never a nearby Julian date.
        let tick = absolute_tick(origin, i64::from(self.start));
        if sha256 == SOLAR_REVIEW_MANIFEST
            && matches!(
                (tick, self.width, self.body, speed),
                (-9_465_844_528_521, 66, 7, 62_160_747)
                    | (-3_154_823_651_603, 65, 4, 691_304_269)
                    | (15_781_429_346_418, 66, 7, 62_794_177)
            )
        {
            SolarReviewStatus::HorizonsOutsideLimits
        } else {
            SolarReviewStatus::Unreviewed
        }
    }

    fn event(&self, origin: f64, sha256: &str) -> TtEvent {
        const DIRECTION: [&str; 2] = ["direct", "retrograde"];
        let code = usize::from(self.code);
        const PHASE: [&str; 4] = ["D1", "R2", "R3", "D4"];
        let details = match (self.family, self.metadata) {
            (TtEventFamily::Ingress, Metadata::None) => TtEventDetails::Ingress {
                sign_index: self.code % 12,
                motion_after: DIRECTION[code / 12],
            },
            (TtEventFamily::Station, Metadata::None) => TtEventDetails::Station {
                motion_after: DIRECTION[code],
            },
            (TtEventFamily::LunarPhase, Metadata::None) => TtEventDetails::LunarPhase {
                phase: ["new_moon", "first_quarter", "full_moon", "last_quarter"][code],
                elongation_degrees: [0, 90, 180, 270][code],
                cycle_stage: ["CRESC1", "CRESC2", "CAL1", "CAL2"][code],
            },
            (TtEventFamily::SynodPhase, Metadata::None) => {
                TtEventDetails::SynodPhase { phase: PHASE[code] }
            }
            (TtEventFamily::ApsisConjunction, Metadata::Apsis(series)) => {
                TtEventDetails::ApsisConjunction {
                    series_start_jd_tt: ORIGIN + series.first as f64 / DAY as f64,
                    series_index: series.index,
                    series_size: series.size,
                }
            }
            (TtEventFamily::SpeedPeak, Metadata::Speed(speed)) => TtEventDetails::SpeedPeak {
                direction: DIRECTION[code],
                speed_degrees_per_day: speed as f64 / SPEED_SCALE as f64,
                solar_review_status: self.solar_review_status(origin, sha256, speed),
            },
            (TtEventFamily::LatitudeSynodPhase, Metadata::LatitudeAnchor(anchor)) => {
                TtEventDetails::LatitudeSynodPhase {
                    phase: PHASE[code],
                    cycle_start_jd_tt: jd_from_tick(anchor),
                }
            }
            _ => unreachable!("validated TT event family and metadata"),
        };
        TtEvent {
            body: BODIES[usize::from(self.body)],
            start_jd_tt: self.jd(origin, self.start),
            end_jd_tt: self.jd(origin, self.start + u32::from(self.width)),
            details,
        }
    }
}

/// A pinned TT event catalog with a reference to its VSE-TT01 aspects.
pub struct TtEventDataset {
    directory: PathBuf,
    sha256: String,
    manifest: Manifest,
}

impl TtEventDataset {
    pub fn open(
        path: impl AsRef<Path>,
        expected_sha256: &str,
        allow_unreviewed: bool,
    ) -> Result<Self, String> {
        if !allow_unreviewed {
            return Err("explicit consent to unreviewed candidate data is required".into());
        }
        let directory = crate::tt_aspects::catalog_directory(path.as_ref())?;
        let bytes = read_pinned(
            &directory.join("manifest.json"),
            expected_sha256,
            MAX_MANIFEST,
        )?;
        let manifest: Manifest =
            serde_json::from_slice(&bytes).map_err(|error| error.to_string())?;
        let provider = &manifest.provider;
        let extended = manifest.format == EXTENDED_FORMAT;
        if (!extended && manifest.format != FORMAT)
            || manifest.time_scale != "TT"
            || manifest.start_year > manifest.end_year
            || manifest.start_year < if extended { FIRST_YEAR } else { 0 }
            || manifest.end_year > if extended { LAST_YEAR } else { 2200 }
            || manifest.accuracy_verified
            || manifest.coverage_certified
            || manifest.safe_to_import
            || !is_sha(&manifest.aspects_sha256)
            || !manifest.event_grid_sha256.iter().all(|sha| is_sha(sha))
            || !(2..=4).contains(&manifest.event_grid_sha256.len())
            || manifest.event_grid_sha256.iter().enumerate().any(|(i, hash)| manifest.event_grid_sha256[..i].contains(hash))
            || provider["engine"] != "Swiss Ephemeris"
            || provider["kernel_use_independently_traced"] != false
            || provider["frame"] != "Swiss apparent geocentric ecliptic of date for physical bodies; Swiss osculating lunar points"
            || ["kernel_sha256", "addon_sha256", "wrapper_sha256"].iter()
                .any(|key| !provider[key].as_str().is_some_and(is_sha))
            || manifest.years.iter().map(|shard| shard.year).ne(manifest.start_year..=manifest.end_year)
            || manifest.years.iter().any(|shard| !is_sha(&shard.sha256) || !(1..=MAX_ROWS).contains(&shard.count))
        {
            return Err("invalid TT event catalog provenance or coverage".into());
        }
        Ok(Self {
            directory,
            sha256: expected_sha256.into(),
            manifest,
        })
    }

    /// SHA-256 of the authenticated annual event manifest.
    pub fn manifest_sha256(&self) -> &str {
        &self.sha256
    }

    pub fn aspects_sha256(&self) -> &str {
        &self.manifest.aspects_sha256
    }

    pub fn open_aspects(&self, directory: impl AsRef<Path>) -> Result<TtAspectDataset, String> {
        TtAspectDataset::open(directory, self.aspects_sha256(), true)
    }

    fn rows(&self, part: &Shard) -> Result<Vec<Row>, String> {
        let file = self
            .directory
            .join(format!("{}.json.gz", year_label(part.year)));
        let bytes = read_pinned(&file, &part.sha256, MAX_BYTES)?;
        let mut decoder = GzDecoder::new(bytes.as_slice());
        let mut decoded = Vec::new();
        (&mut decoder)
            .take((MAX_BYTES + 1) as u64)
            .read_to_end(&mut decoded)
            .map_err(|error| error.to_string())?;
        if decoded.len() > MAX_BYTES || !decoder.into_inner().is_empty() {
            return Err("invalid TT event shard gzip bounds".into());
        }
        let year: Year = serde_json::from_slice(&decoded).map_err(|error| error.to_string())?;
        if year.year != part.year || year.rows.len() != part.count {
            return Err("TT event shard identity or count mismatch".into());
        }
        let origin = january1(part.year);
        let next = january1(part.year + 1);
        let rows: Vec<Row> = year
            .rows
            .iter()
            .map(|row| {
                Row::parse(
                    row,
                    origin,
                    next,
                    self.manifest.format == EXTENDED_FORMAT,
                    self.manifest.start_year,
                )
            })
            .collect::<Result<_, _>>()?;
        if rows.windows(2).any(|pair| pair[0].key() >= pair[1].key()) {
            return Err("unsorted or duplicate TT event rows".into());
        }
        Ok(rows)
    }

    pub fn verify_all_json(&self) -> Result<String, String> {
        let mut counts = [0; 7];
        let mut latitude_cycles: [Option<(i64, u8)>; 9] = [None; 9];
        let mut series: [Option<SeriesMember>; 2] = [None; 2];
        for part in &self.manifest.years {
            for row in self.rows(part)? {
                counts[row.family as usize] += 1;
                if let Metadata::Apsis(member) = row.metadata {
                    let last = &mut series[usize::from(row.body - 12)];
                    if let Some(previous) = last {
                        let continuing = member.first == previous.first
                            && member.size == previous.size
                            && member.index == previous.index + 1;
                        let next = member.first > previous.first
                            && previous.index == previous.size
                            && member.index == 1;
                        if !(continuing || next) {
                            return Err("missing or reordered TT apsis series member".into());
                        }
                    }
                    *last = Some(member);
                }
                if let Metadata::LatitudeAnchor(anchor) = row.metadata {
                    let last = &mut latitude_cycles[usize::from(row.body - 1)];
                    if let Some((previous, phase)) = *last {
                        let continuing = anchor == previous && row.code > phase;
                        let next = anchor > previous && row.code == 0;
                        if !(continuing || next) {
                            return Err("reordered TT latitude synod phase or anchor".into());
                        }
                    }
                    *last = Some((anchor, row.code));
                }
            }
        }
        let mut families = serde_json::json!({
            "ingress": counts[0], "station": counts[1], "lunar_phase": counts[2],
            "synod_phase": counts[3], "apsis_conjunction": counts[4],
        });
        if self.manifest.format == EXTENDED_FORMAT {
            families["speed_peak"] = counts[5].into();
            families["latitude_synod_phase"] = counts[6].into();
        }
        Ok(serde_json::json!({
            "manifest_sha256": self.sha256, "aspects_sha256": self.aspects_sha256(),
            "time_scale": "TT", "years": self.manifest.years.len(), "records": counts.iter().sum::<usize>(),
            "start_year": self.manifest.start_year, "end_year": self.manifest.end_year,
            "accuracy_verified": false, "coverage_certified": false, "safe_to_import": false,
            "families": families,
        }).to_string())
    }

    /// Match TT bracket starts within the requested half-open interval.
    pub fn between(
        &self,
        start: f64,
        end: f64,
        body: Option<&str>,
        family: Option<TtEventFamily>,
    ) -> Result<Vec<TtEvent>, String> {
        self.select(Query::Between(start, end), body, family)
    }

    /// First matching bracket strictly after `at` JD TT, in file order.
    /// Only bracket starts are compared, without inferring a physical state.
    pub fn next(
        &self,
        at: f64,
        body: Option<&str>,
        family: Option<TtEventFamily>,
    ) -> Result<Option<TtEvent>, String> {
        Ok(self.select(Query::Next(at), body, family)?.pop())
    }

    /// Last matching bracket strictly before `at` JD TT, in file order.
    /// No match in the scanned years returns `None`, without a coverage claim.
    pub fn previous(
        &self,
        at: f64,
        body: Option<&str>,
        family: Option<TtEventFamily>,
    ) -> Result<Option<TtEvent>, String> {
        Ok(self.select(Query::Previous(at), body, family)?.pop())
    }

    fn select(
        &self,
        query: Query,
        body: Option<&str>,
        family: Option<TtEventFamily>,
    ) -> Result<Vec<TtEvent>, String> {
        let parts = query.shards(&self.manifest.years, |part| part.year)?;
        let body = body
            .map(|name| {
                BODIES
                    .iter()
                    .position(|&body| body == name)
                    .ok_or("unknown TT event body")
            })
            .transpose()?;
        if query.is_navigation()
            && family.is_some_and(|selected| {
                !(0..BODIES.len()).any(|id| {
                    (body.is_none() || body == Some(id))
                        && selected.supports(id as u8, self.manifest.format == EXTENDED_FORMAT)
                })
            })
        {
            return Ok(Vec::new());
        }
        query.scan(
            parts,
            |part| Ok((january1(part.year), self.rows(part)?)),
            |origin, row| {
                let jd = row.jd(origin, row.start);
                if !query.matches(jd)
                    || body.is_some_and(|id| id != usize::from(row.body))
                    || family.is_some_and(|selected| selected != row.family)
                {
                    return None;
                }
                Some(row.event(origin, &self.sha256))
            },
        )
    }

    pub fn query_json(
        &self,
        start: f64,
        end: f64,
        body: Option<&str>,
        family: Option<&str>,
    ) -> Result<String, String> {
        self.response_json(self.between(start, end, body, family.map(str::parse).transpose()?)?)
    }

    pub fn next_json(
        &self,
        at: f64,
        body: Option<&str>,
        family: Option<&str>,
    ) -> Result<String, String> {
        self.response_json(self.select(
            Query::Next(at),
            body,
            family.map(str::parse).transpose()?,
        )?)
    }

    pub fn previous_json(
        &self,
        at: f64,
        body: Option<&str>,
        family: Option<&str>,
    ) -> Result<String, String> {
        self.response_json(self.select(
            Query::Previous(at),
            body,
            family.map(str::parse).transpose()?,
        )?)
    }

    fn response_json(&self, events: Vec<TtEvent>) -> Result<String, String> {
        Ok(serde_json::json!({
            "manifest_sha256": self.sha256, "aspects_sha256": self.aspects_sha256(),
            "time_scale": "TT", "provider": self.manifest.provider,
            "accuracy_verified": false, "coverage_certified": false, "safe_to_import": false,
            "events": events,
        })
        .to_string())
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn only_exact_speed_peaks_in_the_reviewed_manifest_get_the_horizons_warning() {
        // TE02 shard records and the corresponding published Horizons midpoints.
        for (year, raw, expected_midpoint) in [
            (
                -3000,
                [1_236_751_479, 66, 7, 5, 0, 62_160_747],
                625475.6425361112,
            ),
            (
                -1000,
                [867_228_397, 65, 4, 5, 0, 691_304_269],
                1355917.8736608217,
            ),
            (
                5000,
                [2_949_026_418, 66, 7, 5, 0, 62_794_177],
                3547613.8225059025,
            ),
        ] {
            let origin = january1(year);
            let parse = |values: &[i64]| {
                Row::parse(values, origin, january1(year + 1), true, -5000).unwrap()
            };
            let row = parse(&raw);
            let event = row.event(origin, SOLAR_REVIEW_MANIFEST);
            assert_eq!(
                (event.start_jd_tt + event.end_jd_tt) / 2.0,
                expected_midpoint
            );
            let json = serde_json::to_value(event).unwrap();
            assert_eq!(json["solar_review_status"], "horizons_outside_limits");

            let other = row.event(origin, &"1".repeat(64));
            assert!(matches!(
                other.details,
                TtEventDetails::SpeedPeak {
                    solar_review_status: SolarReviewStatus::Unreviewed,
                    ..
                }
            ));
            for index in [0, 1, 2, 5] {
                let mut changed = raw;
                changed[index] += 1;
                let neighbor = parse(&changed).event(origin, SOLAR_REVIEW_MANIFEST);
                assert!(matches!(
                    neighbor.details,
                    TtEventDetails::SpeedPeak {
                        solar_review_status: SolarReviewStatus::Unreviewed,
                        ..
                    }
                ));
            }
        }
    }
}
