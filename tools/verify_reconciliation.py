# Common Public Attribution License Version 1.0 (CPAL-1.0).
# Original Developer: Cesare-ml (VirgoStars project).
# Copyright (c) 2026 Cesare-ml. All Rights Reserved.
# See LICENSE, Exhibits A/B and NOTICE. Distributed AS IS.
# Attribution: Powered by VirgoStars — https://www.virgostars.it/
"""Check both VSE-TS01 releases and the 1.4.0 numerical evidence, offline."""
import argparse
from collections import Counter
import gzip
import json
from pathlib import Path

from reconcile_tt_supplement import NAME, PINS, SOURCES, digest, exact, require, write_ledger
from review_tt_release import EVIDENCE, FLAGS, review
from verify_tt_supplement import RECONCILED, kind_changed, original_failure

FILES = (
    "tt-review-1.3.0.json", "tt-supplement-1.4.0.json", "chiron-resolution-1.4.0.json",
    "chiron-resolution-latitude-1.4.0.json", "chiron-horizons-1.4.0.json",
    "eclipse-resolution-v1.json", "eclipse-resolution-inventory-v1.json",
    "solar-peak-resolution-te02.json",
)
REPORT = "tt-numerical-review-1.4.0.json"


def compare(before, after):
    """Allow only documented changes. Check provenance even for retained records."""
    current = dict(after)
    index = current.pop("source_index")
    was = current.pop("original_reference_within_limits")
    proof = current.pop("reconciliation")
    require(was is before["reference_within_limits"] and type(index) is int, "original flag or index")
    if before["body"] == "Chiron":
        require(current == before, "Chiron mutation")
        require(proof["method"] == ("swiss" if was else "horizons_171"), "Chiron method")
        if not was:
            mid = (before["start_jd_tt"] + before["end_jd_tt"]) / 2
            require(abs((proof["swiss_jd_tt"] - mid) * 86400 - proof["swiss_delta_seconds"]) < .001,
                    "Swiss timing")
            if before["family"] == "speed_peak":
                require(0 <= proof["speed_error_deg_per_day"] <= .0002, "speed")
            else:
                limit = 5 if before.get("body_b") in ("true Node", "true Node Sud") else 1
                require(abs(proof["midpoint_arcsec"]) <= limit, "angular residual")
        return "chiron", index
    require(proof["method"] == "de441_shadow" and proof["original_kind"] == before["kind"], "eclipse")
    require(0 <= proof["maximum_error_seconds"] <= 30 and
            0 <= proof["max_contact_error_seconds"] <= 180, "contact or maximum residual")
    require(bool(proof.get("original_swiss_failure_reasons")) is not was and
            bool(proof.get("swiss_failure_reasons")) is not current["reference_within_limits"], "search flags")
    if before["family"] == "solar_eclipse":
        for key in ("kind", "contacts_jd_tt", "reference_within_limits"):
            current[key] = before[key]
    require(current == before, "unexpected eclipse change")
    return "eclipses", index


def check_inventory(scan, geometry, families):
    require(scan["start_inclusive"] == -105152.5 and scan["end_exclusive"] == 3547637.5
            and scan["matching_limit_seconds"] == 30, "scan range")
    total = sum(v["alignments"] for v in scan["results"].values())
    for method, step, offset in (("daily", 1, 0), ("offset", .5, .25)):
        grid = scan[method]
        require(grid["alignments"] == total == 247391 and grid["step_days"] == step
                and grid["offset_days"] == offset, "scan grid")
        for family in ("lunar_eclipse", "solar_eclipse"):
            entry = scan["results"][family]
            peaks = entry[method + "_maximum_error_seconds"]
            rows = geometry["direct_solution"][family]
            count = families[family]
            require(entry["source"] == entry["one_to_one"] == entry["discovered"] ==
                    peaks["count"] == rows["confirmed_under_limits"] == count, "scan inventory")
            require(entry["wide_misses"] + entry["close_misses"] + count == entry["alignments"]
                    and 0 <= peaks["maximum"] <= 30, "scan identity")


def verify(original, folder):
    evidence = {name: (EVIDENCE / name).read_bytes() for name in FILES}
    old, info, roots, latitude, horizons, geo, scan, solar = map(json.loads, evidence.values())
    require(old == review(original), "1.3 evidence")
    require(all(report.get(k) is False for k in FLAGS for report in (info, horizons, solar))
            and roots["accuracy_verified"] is False and roots["coverage_certified"] is False
            and roots.get("safe_to_import", False) is False
            and geo["absolute_accuracy_certified"] is False and geo["inventory_certified"] is False
            and scan["absolute_accuracy_certified"] is False and solar["scientific_signoff"] is None,
            "approval flags")
    require(info["source_sha256"] == SOURCES and info["comparison_sha256"] == PINS
            and info["original_sha256"] == old["supplement_sha256"], "source hashes")
    require(roots["source_sha256"] == latitude["source_sha256"] == horizons["source_sha256"]
            == SOURCES["chiron.jsonl"] and roots["rows_sha256"] == PINS["chiron.jsonl"]
            and digest(evidence[FILES[3]]) == PINS["latitude.json"]
            and horizons["findings_sha256"] == PINS["horizons.jsonl"], "Chiron hashes")
    require(geo["source_sha256"] == scan["source_sha256"] == SOURCES["eclipses.jsonl"]
            and geo["ledger_sha256"] == PINS["eclipses.jsonl"], "eclipse hashes")
    require(roots["input_sha256"]["de441"] == geo["kernel_sha256"] == scan["kernel_sha256"] ==
            solar["kernel_sha256"] == json.loads((EVIDENCE/"moon-recovery-1.3.0.json").read_bytes())["kernel_sha256"],
            "DE441")
    require(solar["raw_horizons_outside_limits"] == old["base_horizons_outside_limits"]
            == solar["independent_within_limits"] == 3 and
            solar["original_review_sha256"] == old["evidence_sha256"]["tt-release-solar-horizons-1.1.0.json"],
            "solar peaks")
    require(roots["within_limits"]["primary"] == roots["within_limits"]["hybrid"]
            == horizons["records"] == 1562 and horizons["failures"] == []
            and horizons["orbit"] == "JPL#171", "Chiron checks")
    check_inventory(scan, geo, info["families"])
    raw = gzip.decompress(exact(folder / NAME, RECONCILED)).splitlines()
    require(dict(json.loads(raw[0]), supplement_sha256=RECONCILED) == info, "header")
    require((folder / FILES[1]).read_bytes() == evidence[FILES[1]], "companion header")
    rows = list(map(json.loads, raw[1:]))
    ids = {"chiron": set(), "eclipses": set()}
    with gzip.open(original) as f:
        next(f)
        for before, after in zip(map(json.loads, f), rows, strict=True):
            family, index = compare(before, after)
            require(index not in ids[family], "duplicate identifier")
            ids[family].add(index)
    require(ids["chiron"] == set(range(36914)) and ids["eclipses"] == set(range(47837)), "index set")
    flagged = list(filter(original_failure, rows))
    changed = list(filter(kind_changed, rows))
    remaining = [r for r in rows if not r["reference_within_limits"]]
    require(Counter(r["family"] for r in flagged) == old["swiss_outside_limits_by_family"]
            and len(flagged) == info["original_holdouts"] == 1765, "old exceptions")
    require(Counter(r["family"] for r in rows) == info["families"] and
            Counter(r["family"] for r in rows if r["reference_within_limits"]) == info["within_swiss_limits"]
            and len(remaining) == 1769, "updated comparison")
    methods = Counter(r["reconciliation"]["method"] for r in flagged)
    require(methods == {"horizons_171": 1562, "de441_shadow": 203}
            and geo["original_flagged_resolved"] == 203, "review coverage")
    transitions = Counter(f'{r["original_reference_within_limits"]}_to_{r["reference_within_limits"]}'.lower()
                          for r in rows if r["body"] != "Chiron")
    require(transitions == geo["search_flag_transitions"], "comparison transition")
    ch = [r for r in flagged if r["body"] == "Chiron"]
    require(Counter(r["family"] for r in ch) == roots["families"] == horizons["passed_by_family"]
            and Counter(r["reconciliation"]["diagnosis"] for r in ch) == roots["diagnosis"],
            "Chiron dispositions")
    require(len(changed) == info["reclassifications"] == len(geo["kind_changes"]) == 11, "reclassifications")
    ledgers = {}
    for name, items in (("reconciled-1765.csv", flagged), ("solar-reclassifications.csv", changed)):
        ledgers[name] = digest(write_ledger(items))
        exact(folder / name, ledgers[name])
    require(ledgers["reconciled-1765.csv"] == info["holdouts_sha256"], "holdout digest")
    return {
        "release": "1.4.0", "supplement_sha256": RECONCILED, "original_sha256": info["original_sha256"],
        "numerical_verification": "pass", "time_scale": "TT", "records": len(rows),
        "evidence_sha256": {k: digest(v) for k, v in evidence.items()}, "csv_sha256": ledgers,
        "original_exceptions_checked": methods, "solar_kind_changes": len(changed),
        "original_exceptions_with_kind_change": sum(map(original_failure, changed)),
        "new_solar_contact_instants": geo["additional_contacts"],
        "chiron": {"orbit": horizons["orbit"], "diagnoses": roots["diagnosis"],
                   "max_angular_residual_arcsec": horizons["max_midpoint_arcsec"],
                   "solar_disk_sensitive": sorted(r["source_index"] for r in rows
                                                   if r["reconciliation"].get("solar_disk_sensitive"))},
        "eclipses": {"discovery_grids": 2, "alignments_per_grid": scan["daily"]["alignments"],
                     "direct_comparison": geo["direct_solution"], "swiss_transitions": transitions,
                     "nasa_type_differences": {k: v["kind_differences"] for k, v in geo["nasa"].items()}},
        "swiss_outside_limits_by_family": Counter(r["family"] for r in remaining),
        "swiss_outside_limits": len(remaining), "swiss_within_limits": len(rows)-len(remaining),
        "base_speed_peaks_outside_raw_horizons": solar["raw_horizons_outside_limits"],
        "scope": "Numerical agreement for declared TT models. Shared DE441 inputs and JPL Chiron fit.",
        "scientific_status": "review_required", "independent_scientific_signoff": None,
        **dict.fromkeys(FLAGS, False),
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("original", type=Path)
    cli.add_argument("folder", type=Path)
    cli.add_argument("--require-certified", action="store_true")
    args = cli.parse_args()
    result = verify(args.original, args.folder)
    content = json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n"
    if (EVIDENCE / REPORT).exists():
        require(content.encode() == (EVIDENCE / REPORT).read_bytes(), "review digest or counts")
    print(content, end="")
    if args.require_certified and not (result["independent_scientific_signoff"]
                                       and result["accuracy_verified"] and result["coverage_certified"]):
        raise SystemExit(2)
