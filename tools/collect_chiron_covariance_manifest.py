#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Create a local, hash-pinned manifest of unreviewed covariance responses."""
import argparse
import hashlib
import json
from pathlib import Path

from audit_chiron_covariance import EPOCHS, PLAN_SHA256, json_document, read_pinned, response


def collect(saved_plan, roots, allow_partial):
    labels = [s["label"] for s in saved_plan["samples"]]
    expected = ["nominal"] + [f"axis{i}_{sign}" for i in range(6) for sign in ("plus", "minus")]
    if labels != expected:
        raise ValueError("invalid plan labels")
    entries, missing = [], {}
    for year, epoch in EPOCHS.items():
        if not roots[year].is_dir():
            raise ValueError("response directory not found")
        missing[year] = []
        for label in labels:
            path = roots[year] / (label + ".json")
            if not path.is_file():
                missing[year].append(label)
                continue
            with path.open("rb") as f:
                raw = f.read(1_048_577)
            if len(raw) > 1_048_576:
                raise ValueError("oversized response")
            response(raw, label, epoch)
            entries.append({"year": year, "label": label, "sha256": hashlib.sha256(raw).hexdigest()})
        if len(missing[year]) < len(labels) and "nominal" in missing[year]:
            raise ValueError("nominal response required")
    if any(missing.values()) and not allow_partial:
        raise ValueError("missing responses; pass --allow-partial to record them explicitly")
    return {"kind": "LOCAL_CHIRON_COVARIANCE_RESPONSES_NOT_VALIDATION", "plan_sha256": PLAN_SHA256,
            "incomplete": any(missing.values()), "missing_labels": missing, "responses": entries}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--plan", type=Path, required=True)
    for year in EPOCHS:
        p.add_argument("--responses-" + year, type=Path, required=True)
    p.add_argument("--allow-partial", action="store_true")
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    saved_plan = json_document(read_pinned(args.plan, PLAN_SHA256, 1_048_576))
    roots = {year: getattr(args, "responses_" + year) for year in EPOCHS}
    result = collect(saved_plan, roots, args.allow_partial)
    raw = (json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()
    with args.output.open("xb") as f:
        f.write(raw)
    print("manifest SHA-256", hashlib.sha256(raw).hexdigest())
    print("missing", json.dumps(result["missing_labels"], sort_keys=True))


if __name__ == "__main__":
    main()
