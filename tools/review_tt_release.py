# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Reconcile the pinned 1.3.0 research evidence without promoting a certification flag."""
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path
import argparse

EVIDENCE = Path(__file__).resolve().parents[1] / "docs" / "evidence"
FILES = ["tt-release-ancient-1.1.0.json", "tt-release-solar-horizons-1.1.0.json",
         "tt-supplement-1.3.0.json", "moon-recovery-1.3.0.json", "eclipse-global-tt-v1.json"]
DIGEST = "afe15b5ec76166db4d2cc489f966526bf8e4925155d7341d962ea5ff2d1aba60"
FLAGS = ("accuracy_verified", "coverage_certified", "safe_to_import")


def require(ok, label):
    if not ok:
        raise ValueError(f"inconsistent release evidence: {label}")


def review(asset):
    raw = asset.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == DIGEST, "supplement SHA-256")
    evidence = {name:(EVIDENCE / name).read_bytes() for name in FILES}
    base, solar, info, moon, eclipse = map(json.loads, evidence.values())
    require(all(report.get(k) is False for k in FLAGS for report in (base,info,moon,eclipse)), "status")
    require(base["kernel_sha256"] == moon["kernel_sha256"] == eclipse["kernel_sha256"], "DE441")
    require(solar["event_manifest_sha256"] == base["event_manifest_sha256"] ==
            moon["tt_manifest_sha256"] == "793de04728c3f9a1bb9855af326e1a5292e6fb51e0023bd0c97ac42b7fa24377", "event catalog")
    require(base["aspect_manifest_sha256"] == "49268c1a8dc8a2414c40628452eb84c5963c95af558564ac79f98b30abcd951b", "aspect catalog")
    require(eclipse["jsonl_sha256"] == info["source_sha256"]["eclipses.jsonl"], "eclipse source")
    with gzip.open(asset) as f:
        require(dict(json.loads(next(f)), supplement_sha256=DIGEST) == info, "header")
        totals, passing = Counter(), Counter()
        for line in f:
            row = json.loads(line)
            totals[row["family"]] += 1
            if row["reference_within_limits"] is True:
                passing[row["family"]] += 1
    require(totals == info["families"] and passing == info["within_swiss_limits"]
            and sum(totals.values()) == info["records"], "supplement counts")
    for key in ("solar_eclipse", "lunar_eclipse"):
        require(eclipse["swiss_comparison"][key]["within_limits"] == passing[key]
                and eclipse["reverse_rescan"][key]["within_limits"] == totals[key], key)
    checks = moon["reference"]
    require(checks["count"] == [465216,100] and checks["outside_limits"] == [0,0]
            and max(checks["max_arcsec"]) <= 1 and moon["crossing_margin_seconds"] == 120,
            "Moon crossings")
    require([entry["recovered_cycles"] for entry in moon["synods"]] == [13,12]
            and max(entry["recovery_max_seconds"] for entry in moon["synods"]) <= 60, "USNO")
    return {
        "release":"1.3.0", "time_scale":"TT", "supplement_sha256":DIGEST,
        "evidence_sha256":{k:hashlib.sha256(v).hexdigest() for k,v in evidence.items()},
        "evidence_consistent":True,
        "moon_model_comparison":{"result":"pass", "phases":100, "ingresses":465216,
                                 "shared_kernel":"DE441", "max_arcsec":1, "crossing_margin_seconds":120},
        "swiss_within_limits":sum(passing.values()), "swiss_outside_limits_by_family":dict(totals-passing),
        "nasa_comparison":{k:dict(local_only=v["local_records"]-v["matched"],
                                  nasa_only=v["nasa_records"]-v["matched"],
                                  kind_differences=v["kind_differences"])
                           for k,v in eclipse["nasa"].items()},
        "base_horizons_outside_limits":solar["outside_limits"],
        "independent_scientific_signoff":None,
        "scientific_status":"review_required",
        **dict.fromkeys(FLAGS,False),
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("asset", type=Path)
    cli.add_argument("--require-certified", action="store_true",
                     help="Fail closed when the release lacks scientific approval")
    args = cli.parse_args()
    result = review(args.asset)
    print(json.dumps(result, indent=2, sort_keys=True))
    if args.require_certified and not (result["independent_scientific_signoff"]
                                       and result["accuracy_verified"] and result["coverage_certified"]):
        raise SystemExit(2)
