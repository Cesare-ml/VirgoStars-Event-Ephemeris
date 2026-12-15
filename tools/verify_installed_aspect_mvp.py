#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Compare bundled data in an installed Python wheel with the independent audit."""

import argparse
from pathlib import Path
import sys

from audit_compact_overlaps import parsed, pinned
import virgostars_events
from virgostars_events import TtAspectDataset


def verify(audit):
    digest = audit["manifest_sha256"]
    if sys.base_prefix == sys.prefix or not Path(virgostars_events.__file__).resolve().is_relative_to(Path(sys.prefix).resolve()):
        raise ValueError("use an isolated wheel installation")
    try:
        TtAspectDataset.open_bundled(expected_sha256="0" * 64, allow_unreviewed=True)
    except ValueError as error:
        if "SHA-256" not in str(error):
            raise
    else:
        raise ValueError("installed package accepted the wrong manifest hash")
    with TtAspectDataset.open_bundled(expected_sha256=digest, allow_unreviewed=True) as dataset:
        result = dataset.verify_all()
        keys = ("start_year", "end_year", "years", "records", "solar_review", "near_tangency")
        if any(result[key] != audit[key] for key in keys):
            raise ValueError("installed wheel counts differ from the independent audit")
        if not audit["integration_queries"]:
            raise ValueError("missing integration queries")
        for sample in audit["integration_queries"]:
            lo, hi = sample["start"], sample["end"]
            query = dataset.between_tt_jd(lo, hi)
            rows = query["events"]
            if (len(rows) != sample["count"] or rows[0] != sample["first"] or rows[-1] != sample["last"]
                    or query["continuous_oppositions"] != [
                        ["true Node", "true Node Sud"], ["osc. Apogee", "osc. Perigee"],
                    ]):
                raise ValueError("installed wheel query differs from audited records or point conventions")
            expected = sample["first"]
            selected = dataset.between_tt_jd(lo, hi, body_a=expected["body_b"], body_b=expected["body_a"],
                                             target_degrees=expected["target_degrees"])
            if selected["events"][0] != expected:
                raise ValueError("installed wheel directed pair filter differs from the audit")
            filters = {"body_a": expected["body_a"], "body_b": expected["body_b"],
                       "target_degrees": expected["target_degrees"]}
            current = expected["start_jd_tt"]
            if dataset.previous_tt_jd(expected["end_jd_tt"], **filters)["events"] != [expected]:
                raise ValueError("previous aspect differs from audited row")
            if any(row["start_jd_tt"] <= current for row in dataset.next_tt_jd(current, **filters)["events"]):
                raise ValueError("next aspect did not advance")
        if audit["horizons_1993"] is not None:
            rows = dataset.between_tt_jd(2448988.5, 2449353.5, body_a="Uranus", body_b="Neptune",
                                         target_degrees=0)["events"]
            observed = [(row["start_jd_tt"], row["end_jd_tt"]) for row in rows if not row["near_tangency"]]
            expected = [(row["start_jd_tt"], row["end_jd_tt"]) for row in audit["horizons_1993"]]
            if observed != expected:
                raise ValueError("installed wheel does not preserve the 1993 reference brackets")
    print(f"PASS installed wheel: {audit['years']} years, {audit['records']} records")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit", type=Path, required=True)
    parser.add_argument("--audit-sha256", required=True)
    args = parser.parse_args()
    verify(parsed(pinned(args.audit, args.audit_sha256, 8 * 1024 * 1024)))
