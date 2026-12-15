# Common Public Attribution License Version 1.0 (CPAL-1.0).
# Original Developer: Cesare-ml (VirgoStars project).
# Copyright (c) 2026 Cesare-ml. All Rights Reserved.
# See LICENSE, Exhibits A/B and NOTICE. Distributed AS IS.
# Attribution: Powered by VirgoStars — https://www.virgostars.it/
"""Read-only inventory of historical Moon anomalies and separate TT samples."""

import argparse
from collections import Counter
import csv
from datetime import date, datetime, timedelta
import hashlib
import io
import json
from pathlib import Path

# Independently pinned normalized inputs from PR #6, manifest-publication.json.
SOURCE = {
    "sinodi.csv": (7985997, "ff0f2b5ea64b8d3028b87d2eec3e136e7bf2b6e1ae08939c8ca1aa30707fa670"),
    "ingresso_segni.csv": (1585011, "47a8ba35c82ad97a3da00eae698344d57938662e624067dfee3b432bd38a6569"),
}
EVENTS_SHA = "793de04728c3f9a1bb9855af326e1a5292e6fb51e0023bd0c97ac42b7fa24377"
PHASES = ("new_moon", "first_quarter", "full_moon", "last_quarter")


def moon_rows(directory, name):
    size, digest = SOURCE[name]
    with (directory / name).open("rb") as file:
        raw = file.read(size + 1)
    if len(raw) != size or hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError(f"unrecognized snapshot file: {name}")
    rows = []
    for row in csv.DictReader(io.StringIO(raw.decode("utf-8"))):
        if row.get("elemento", row.get("elemento_celeste")) != "Moon":
            continue
        stamp = row["dataora_utc"]
        if not stamp.endswith("+00"):
            raise ValueError("expected normalized UTC")
        instant = datetime.fromisoformat(stamp + ":00")
        rows.append((instant, int(row["id"]), int(row["segno"]) if "segno" in row else None))
    # Ingress CSV is grouped by sign, not by instant.
    rows.sort()
    if any(a[0] == b[0] for a, b in zip(rows, rows[1:])):
        raise ValueError("duplicate Moon instant")
    return rows


def anchor(row):
    at, identifier, sign = row
    result = {"utc": at.isoformat().replace("+00:00", "Z"), "source_id": identifier}
    if sign is not None:
        result["sign_index"] = sign
    return result


def gaps(rows):
    return [(a, b) for a, b in zip(rows, rows[1:]) if b[0] - a[0] > timedelta(days=45)]


def tt_counts(reader, family, start_year, end_year):
    """Count bracket starts in [start_year, end_year), by TT calendar label."""
    labels = PHASES if family == "lunar_phase" else range(12)
    field = "phase" if family == "lunar_phase" else "sign_index"
    counts = Counter(dict.fromkeys(labels, 0))
    for year in range(start_year, end_year, 20):
        # Gregorian TT calendar labels, with no UTC conversion.
        start = date(year, 1, 1).toordinal() + 1721424.5
        end = date(min(year + 20, end_year), 1, 1).toordinal() + 1721424.5
        page = reader.between_tt_jd(start, end, body="Moon", family=family)
        if (page["manifest_sha256"] != EVENTS_SHA or page["time_scale"] != "TT"
                or any(page[key] is not False for key in
                       ("accuracy_verified", "coverage_certified", "safe_to_import"))):
            raise ValueError("unexpected TT catalog identity or status")
        for event in page["events"]:
            if (event["body"] != "Moon" or event["family"] != family
                    or not start <= event["start_jd_tt"] < end or event[field] not in counts):
                raise ValueError("unexpected TT event")
            counts[event[field]] += 1
    return {"start_year_tt": start_year, "end_year_tt_exclusive": end_year,
            "family": family, "count": sum(counts.values()), "by_" + field: dict(counts)}


def audit(directory, reader):
    synods = moon_rows(directory, "sinodi.csv")
    ingresses = moon_rows(directory, "ingresso_segni.csv")
    pairs = gaps(synods)
    [(before, after)] = gaps(ingresses)
    tail = [row for row in ingresses if row[0] >= after[0]]
    return {
        "coverage_certified": False, "safe_to_import": False,
        "source_utc": {
            "snapshot": "2026-11-10",
            "csv_sha256": {name: digest for name, (_, digest) in SOURCE.items()},
            "moon_synods": len(synods), "moon_ingresses": len(ingresses),
            "synod_gaps_over_45_days": [[anchor(a), anchor(b)] for a, b in pairs],
            "ingress_gap_over_45_days": [anchor(before), anchor(after)],
            "tail_last": anchor(tail[-1]), "tail_by_sign_index": dict(Counter(r[2] for r in tail)),
        },
        "tt_manifest_sha256": EVENTS_SHA,
        "tt_bracket_starts_in_interior_years": [
            *(tt_counts(reader, "lunar_phase", a[0].year + 1, b[0].year) for a, b in pairs),
            tt_counts(reader, "ingress", before[0].year + 1, after[0].year),
            tt_counts(reader, "ingress", after[0].year + 1, tail[-1][0].year),
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot_csv", type=Path)
    parser.add_argument("tt_event_mvp", type=Path)
    parser.add_argument("--allow-unreviewed", required=True, action="store_true")
    args = parser.parse_args()
    from virgostars_events import TtEventDataset
    with TtEventDataset.open(args.tt_event_mvp, expected_sha256=EVENTS_SHA,
                             allow_unreviewed=args.allow_unreviewed) as reader:
        print(json.dumps(audit(args.snapshot_csv, reader), indent=2))


if __name__ == "__main__":
    main()
