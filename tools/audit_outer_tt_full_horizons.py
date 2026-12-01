#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Offline audit of every preselected Uranus/Neptune TT bracket against Horizons."""
import argparse
import hashlib
import json
import math
from pathlib import Path

from audit_compact_overlaps import pinned
from audit_outer_tt_horizons import reference
from audit_outer_tt_scans import HASHES, audit as audit_scans, validate

MAX_BYTES = 2 * 1024 * 1024
CHUNK_SIZE = 40


def strict_json(raw):
    def object_pairs(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("duplicate JSON key")
            result[key] = value
        return result
    def reject_constant(value):
        raise ValueError(f"non-finite JSON value: {value}")
    return json.loads(raw, object_pairs_hook=object_pairs, parse_constant=reject_constant)


def load_scans(daily, halfday):
    docs = {name: strict_json(pinned(path, HASHES[name], MAX_BYTES))
            for name, path in (("daily", daily), ("halfday", halfday))}
    comparison = audit_scans(docs["daily"], docs["halfday"])
    if comparison["scan_candidate_count"] != 660:
        raise ValueError("unexpected full scan count")
    return validate(docs["daily"], 1)


def plan(candidates):
    if len(candidates) != 660:
        raise ValueError("expected exactly 660 candidates")
    samples = []
    for index, row in enumerate(candidates):
        jd = float(f"{(row['start_jd_tt'] + row['end_jd_tt']) / 2:.8f}")
        if not row['start_jd_tt'] <= jd <= row['end_jd_tt']:
            raise ValueError("rounded epoch outside bracket")
        samples.append({"candidate_index": index, "target_degrees": row["target_degrees"], "jd_tt": jd})
    if len({item['jd_tt'] for item in samples}) != len(samples):
        raise ValueError("duplicate epoch")
    return {"kind": "ALL_TT_CANDIDATES_HORIZONS_MIDPOINT_PLAN", "scan_sha256": HASHES,
            "time_scale": "TT", "chunk_size": CHUNK_SIZE, "samples": samples,
            "triage_arcsec": 1.0, "accuracy_verified": False,
            "coverage_certified": False, "safe_to_import": False}


def audit(expected_plan, responses):
    samples = expected_plan["samples"]
    if len(responses) != math.ceil(len(samples) / CHUNK_SIZE):
        raise ValueError("wrong response count")
    results, input_hashes = [], []
    for number, (uranus_raw, neptune_raw) in enumerate(responses):
        batch = samples[number * CHUNK_SIZE:(number + 1) * CHUNK_SIZE]
        decoded = []
        hashes = {}
        for body, raw, target in (("uranus", uranus_raw, "Uranus Barycenter (7)"),
                                  ("neptune", neptune_raw, "Neptune Barycenter (8)")):
            if len(raw) > MAX_BYTES:
                raise ValueError("reference too large")
            hashes[body] = hashlib.sha256(raw).hexdigest()
            payload = strict_json(raw)
            text = payload.get('result', '')
            if ("Atmos refraction: NO (AIRLESS)" not in text
                    or "Observer-centered IAU76/80 ecliptic-of-date" not in text
                    or "stellar aberrations" not in text
                    or "Terrestrial Time (\"TT\") output was requested" not in text):
                raise ValueError("unexpected Horizons correction, frame or time metadata")
            decoded.append(reference(payload, target))
        expected = {f"{item['jd_tt']:.8f}" for item in batch}
        if set(decoded[0]) != expected or set(decoded[1]) != expected:
            raise ValueError("reference epochs do not match predetermined batch")
        input_hashes.append(hashes)
        for item in batch:
            key = f"{item['jd_tt']:.8f}"
            residual = ((decoded[0][key] - decoded[1][key] - item['target_degrees'] + 540) % 360 - 180) * 3600
            results.append({**item, "horizons_residual_arcsec": residual})
    return {"kind": "ALL_TT_CANDIDATE_MIDPOINTS_HORIZONS_TRIAGE_NOT_EVENT_CERTIFICATION",
            "scan_sha256": HASHES, "reference_response_sha256": input_hashes,
            "sample_count": len(results), "triage_arcsec": expected_plan['triage_arcsec'],
            "max_absolute_residual_arcsec": max(abs(row['horizons_residual_arcsec']) for row in results),
            "above_triage": sum(abs(row['horizons_residual_arcsec']) > expected_plan['triage_arcsec'] for row in results),
            "samples": results, "accuracy_verified": False, "coverage_certified": False, "safe_to_import": False,
            "limitations": "Midpoints only; shared DE441; differing of-date conventions; no time uncertainty or missing-root coverage."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--daily", type=Path, required=True)
    parser.add_argument("--halfday", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--reference-dir", type=Path, help="directory of separately fetched numbered JSON responses; omit to emit plan")
    args = parser.parse_args()
    expected_plan = plan(load_scans(args.daily, args.halfday))
    if args.reference_dir:
        responses = []
        for i in range(math.ceil(len(expected_plan['samples']) / CHUNK_SIZE)):
            batch = []
            for body in ("uranus", "neptune"):
                with (args.reference_dir / f"{body}-{i:02}.json").open("rb") as source:
                    batch.append(source.read(MAX_BYTES + 1))
            responses.append(tuple(batch))
        result = audit(expected_plan, responses)
    else:
        result = expected_plan
    raw = (json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()
    with args.output.open("xb") as output:
        output.write(raw)
    print("SHA-256", hashlib.sha256(raw).hexdigest())


if __name__ == "__main__":
    main()
