/*
 * SPDX-License-Identifier: CPAL-1.0
 * Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
 */
//! An explicitly modelled view for the three discontinuities of the November P0.
//! Never attach generated brackets to recorded UTC rows or invent source IDs.
use super::tt_aspects::january1;
use super::tt_events::{TtEventDataset, TtEventFamily};
use serde::Deserialize;
use serde_json::json;

const TT: &str = "793de04728c3f9a1bb9855af326e1a5292e6fb51e0023bd0c97ac42b7fa24377";
const P0: &str = "c7746927f9132aea8fc338524d4bc6927010229e1589ff6f1bff5e4f8f6d8c2e";

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Request {
    start_jd_tt: f64,
    end_jd_tt: f64,
    family: String,
}

impl TtEventDataset {
    /// Select only the missing cycles or the complete replacement sign stream.
    /// The caller can request a wider time window. The returned windows specify
    /// exactly which portions contribute, independently of any recorded data.
    pub fn moon_recovery_json(&self, query: &str) -> Result<String, String> {
        if self.manifest_sha256() != TT {
            return Err("Moon recovery requires the pinned TE02 catalog".into());
        }
        let Request {
            start_jd_tt: a,
            end_jd_tt: b,
            family,
        } = serde_json::from_str(query).map_err(|e| e.to_string())?;
        if !(january1(-5000) <= a && a < b && b <= january1(5001)) {
            return Err("invalid Moon recovery interval".into());
        }
        // TT cut points lie strictly between successive events, avoiding
        // floating point comparisons to the epochs of the anchors themselves.
        let (ranges, mode) = match family.as_str() {
            "lunar_phase" => (
                vec![(2421960., 2422344.), (2458135., 2458489.)],
                "missing_cycles",
            ),
            "ingress" => (
                vec![(january1(2100), january1(5000))],
                "replace_full_stream",
            ),
            _ => return Err("expected lunar_phase or ingress".into()),
        };
        let kind = family.parse::<TtEventFamily>()?;
        let mut events = Vec::new();
        let mut windows = Vec::new();
        for (lo, hi) in ranges {
            let start = a.max(lo);
            let end = b.min(hi);
            if start < end {
                events.extend(self.between(start, end, Some("Moon"), Some(kind))?);
                windows.push([start, end]);
            }
        }
        Ok(json!({
            "format": "VSE-MR01", "manifest_sha256": TT, "source_p0_sha256": P0,
            "time_scale": "TT", "family":family, "mode":mode, "windows_jd_tt": windows,
            "coverage_certified":false, "accuracy_verified":false, "safe_to_import":false,
            "events":events,
        })
        .to_string())
    }
}
