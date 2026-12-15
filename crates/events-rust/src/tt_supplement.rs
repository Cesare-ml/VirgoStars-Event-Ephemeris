/*
 * SPDX-License-Identifier: CPAL-1.0
 * Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
 */
//! Separately pinned, offline TT supplement. Row bytes are retained only once.
//! The index uses offsets so a browser need not build a JSON DOM for every row.
use super::tt_aspects::{january1, BODIES};
use flate2::bufread::GzDecoder;
use serde::Deserialize;
use serde_json::{json, Value};
use sha2::{Digest, Sha256};
use std::io::Read;

pub const SHA256: &str = "afe15b5ec76166db4d2cc489f966526bf8e4925155d7341d962ea5ff2d1aba60";
const MAX_INPUT: usize = 64 * 1024 * 1024;
const MAX_OUTPUT: u64 = 128 * 1024 * 1024;
const LIMIT: usize = 10_000;
const CHIRON: &[&str] = &[
    "ingress",
    "station",
    "speed_peak",
    "synod_phase",
    "latitude_synod_phase",
    "aspect",
];
const ECLIPSES: &[&str] = &["solar_eclipse", "lunar_eclipse"];

#[derive(Deserialize, Default)]
#[serde(deny_unknown_fields)]
struct Request {
    start_jd_tt: Option<f64>,
    end_jd_tt: Option<f64>,
    next: Option<f64>,
    previous: Option<f64>,
    family: Option<String>,
    body: Option<String>,
    body_b: Option<String>,
    kind: Option<String>,
    target_degrees: Option<u16>,
    reference_within_limits: Option<bool>,
}

impl Request {
    fn validate(&self) -> Result<(), String> {
        let family = self.family.as_deref();
        let body = self.body.as_deref();
        let aspect = self.body_b.is_some() || self.target_degrees.is_some();
        let chiron =
            aspect || family.is_some_and(|s| CHIRON.contains(&s)) || body == Some("Chiron");
        let eclipse = self.kind.is_some()
            || family.is_some_and(|s| ECLIPSES.contains(&s))
            || matches!(body, Some("Sun" | "Moon"));
        if (chiron && eclipse)
            || family.is_some_and(|s| !CHIRON.contains(&s) && !ECLIPSES.contains(&s))
            || (aspect && family.is_some_and(|s| s != "aspect"))
            || !matches!(body, None | Some("Chiron" | "Moon" | "Sun"))
            || matches!(
                (body, family),
                (Some("Sun"), Some("lunar_eclipse")) | (Some("Moon"), Some("solar_eclipse"))
            )
            || self.body_b.as_deref().is_some_and(|s| !BODIES.contains(&s))
            || !matches!(
                self.target_degrees,
                None | Some(0 | 60 | 90 | 120 | 180 | 240 | 270 | 300)
            )
            || !matches!(
                self.kind.as_deref(),
                None | Some("partial" | "annular" | "total" | "hybrid" | "penumbral")
            )
        {
            return Err("invalid or conflicting TT supplement filters".into());
        }
        let (lo, hi) = if chiron {
            (january1(1900), january1(2100))
        } else {
            (january1(-5000), january1(5001))
        };
        match (self.start_jd_tt, self.end_jd_tt, self.next, self.previous) {
            (Some(a), Some(b), None, None) if lo <= a && a < b && b <= hi => Ok(()),
            (None, None, Some(at), None) | (None, None, None, Some(at))
                if (lo..=hi).contains(&at) =>
            {
                Ok(())
            }
            _ => Err("choose one in-range TT interval, next or previous instant".into()),
        }
    }

    fn matches(&self, row: &Value) -> bool {
        self.family.as_ref().map_or(true, |s| row["family"] == *s)
            && self.body.as_ref().map_or(true, |s| row["body"] == *s)
            && self.body_b.as_ref().map_or(true, |s| row["body_b"] == *s)
            && self.kind.as_ref().map_or(true, |s| row["kind"] == *s)
            && self
                .target_degrees
                .map_or(true, |t| row["target_degrees"] == t)
            && self
                .reference_within_limits
                .map_or(true, |ok| row["reference_within_limits"] == ok)
    }
}

struct Row {
    start: f64,
    bytes: std::ops::Range<usize>,
}

pub struct TtSupplement {
    raw: String,
    rows: Vec<Row>,
    info: Value,
}

impl TtSupplement {
    /// The release pin covers the complete gzip stream, including its header.
    pub fn open_bytes(bytes: &[u8], allow_unreviewed: bool) -> Result<Self, String> {
        if !allow_unreviewed {
            return Err("explicit consent to unreviewed TT data required".into());
        }
        if bytes.len() > MAX_INPUT || format!("{:x}", Sha256::digest(bytes)) != SHA256 {
            return Err("unrecognized TT supplement SHA-256".into());
        }
        Self::decode(bytes)
    }

    fn decode(bytes: &[u8]) -> Result<Self, String> {
        let mut gz = GzDecoder::new(bytes);
        let mut raw = String::new();
        (&mut gz)
            .take(MAX_OUTPUT + 1)
            .read_to_string(&mut raw)
            .map_err(|e| e.to_string())?;
        if raw.len() as u64 > MAX_OUTPUT || !gz.into_inner().is_empty() || !raw.ends_with('\n') {
            return Err("invalid supplement envelope".into());
        }
        let mut lines = raw.split_terminator('\n');
        let header = lines.next().ok_or("missing header")?;
        let mut info: Value = serde_json::from_str(header).map_err(|e| e.to_string())?;
        if info["format"] != "VSE-TS01"
            || info["time_scale"] != "TT"
            || info["accuracy_verified"] != false
            || info["coverage_certified"] != false
            || info["safe_to_import"] != false
        {
            return Err("invalid supplement status".into());
        }
        info["supplement_sha256"] = json!(SHA256);
        let mut offset = header.len() + 1;
        let mut rows = Vec::new();
        let mut prev = f64::NEG_INFINITY;
        #[derive(Deserialize)]
        struct Times {
            start_jd_tt: f64,
            end_jd_tt: f64,
        }
        for line in lines {
            let at: Times = serde_json::from_str(line).map_err(|e| e.to_string())?;
            if at.start_jd_tt < prev
                || at.start_jd_tt > at.end_jd_tt
                || !(january1(-5000)..january1(5001)).contains(&at.start_jd_tt)
            {
                return Err("invalid supplement order or epoch".into());
            }
            prev = at.start_jd_tt;
            rows.push(Row {
                start: prev,
                bytes: offset..offset + line.len(),
            });
            offset += line.len() + 1;
        }
        if rows.is_empty() || info["records"] != rows.len() {
            return Err("supplement count mismatch".into());
        }
        Ok(Self { raw, rows, info })
    }

    pub fn info_json(&self) -> Result<String, String> {
        Ok(self.info.to_string())
    }

    /// JSON query. Interval uses [start,end), navigation skips ties at the cursor.
    pub fn query_json(&self, query: &str) -> Result<String, String> {
        let req: Request = serde_json::from_str(query).map_err(|e| e.to_string())?;
        req.validate()?;
        let rows = &self.rows;
        let lo = if let Some(at) = req.next {
            rows.partition_point(|r| r.start <= at)
        } else {
            rows.partition_point(|r| r.start < req.start_jd_tt.unwrap_or(f64::NEG_INFINITY))
        };
        let hi = rows
            .partition_point(|r| r.start < req.end_jd_tt.or(req.previous).unwrap_or(f64::INFINITY));
        let mut selection = rows[lo..hi].iter();
        let mut events = Vec::new();
        while let Some(row) = if req.previous.is_some() {
            selection.next_back()
        } else {
            selection.next()
        } {
            let event: Value =
                serde_json::from_str(&self.raw[row.bytes.clone()]).map_err(|e| e.to_string())?;
            if !req.matches(&event) {
                continue;
            }
            if events.len() == LIMIT {
                return Err("more than 10000 records, narrow the query".into());
            }
            events.push(event);
            if req.next.is_some() || req.previous.is_some() {
                break;
            }
        }
        let mut response = self.info.clone();
        response["events"] = Value::Array(events);
        Ok(response.to_string())
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use flate2::{write::GzEncoder, Compression};
    use std::io::Write;
    fn sample() -> Vec<u8> {
        let mut enc = GzEncoder::new(Vec::new(), Compression::default());
        writeln!(
            enc,
            "{}",
            json!({"format":"VSE-TS01","time_scale":"TT","records":3,
                "coverage_certified":false,"safe_to_import":false,"accuracy_verified":false})
        )
        .unwrap();
        for (jd, body) in [(2451545, "Chiron"), (2451546, "Moon"), (2451547, "Chiron")] {
            writeln!(
                enc,
                "{}",
                json!({"body":body,"start_jd_tt":jd,"end_jd_tt":jd})
            )
            .unwrap();
        }
        enc.finish().unwrap()
    }
    #[test]
    fn release_is_pinned_and_member_is_exact() {
        let mut data = sample();
        assert!(TtSupplement::open_bytes(&data, true).is_err());
        assert!(TtSupplement::open_bytes(&data, false).is_err());
        data.push(0);
        assert!(TtSupplement::decode(&data).is_err());
    }
    #[test]
    fn selection_is_half_open_and_strict() {
        let db = TtSupplement::decode(&sample()).unwrap();
        let run = |q: Value| {
            serde_json::from_str::<Value>(&db.query_json(&q.to_string()).unwrap()).unwrap()
        };
        assert_eq!(
            run(json!({"next":2451545,"body":"Chiron"}))["events"][0]["start_jd_tt"],
            2451547
        );
        assert_eq!(
            run(json!({"previous":2451546}))["events"][0]["start_jd_tt"],
            2451545
        );
        assert_eq!(
            run(json!({"start_jd_tt":2451545,"end_jd_tt":2451546}))["events"]
                .as_array()
                .unwrap()
                .len(),
            1
        );
        for bad in [
            json!({"next":1,"body":"Chiron"}),
            json!({"next":1,"previous":2}),
            json!({"next":1,"family":"unexpected"}),
            json!({"next":1,"unknown":true}),
            json!({"next":2451545,"body_b":"Moon","family":"station"}),
        ] {
            assert!(db.query_json(&bad.to_string()).is_err());
        }
    }
}
