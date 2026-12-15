#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Authenticate event shards for packaging or exercise an isolated wheel."""

import argparse
from collections import Counter
from pathlib import Path
import sys

from assemble_event_mvp import (
    APSIS, EXTENDED_FORMAT, FAMILIES, FORMAT, INGRESS, JD_YEAR_ZERO, LATITUDE_SYNOD,
    LUNAR, MAX_BYTES, MAX_MANIFEST, SPEED_PEAK, SPEED_SCALE, STATION, SYNOD,
    inflate, shard_name, validate_rows, year_tick,
)
from run_aspect_mvp import write_json
from verify_aspect_mvp_dataset import BODIES, FIRST_YEAR, LAST_YEAR, SHA, STATUS, TICKS, parsed, pinned


def catalog(directory, expected_sha, aspects_sha=None):
    raw = pinned(directory / "manifest.json", expected_sha, MAX_MANIFEST)
    manifest = parsed(raw)
    first, last = manifest["start_year"], manifest["end_year"]
    extended = manifest["format"] == EXTENDED_FORMAT
    if (manifest["format"] not in (FORMAT, EXTENDED_FORMAT) or manifest["time_scale"] != "TT"
            or any(manifest.get(flag) is not value for flag, value in STATUS.items())
            or type(first) is not int or type(last) is not int
            or not (FIRST_YEAR if extended else 0) <= first <= last <= (LAST_YEAR if extended else 2200)
            or not SHA.fullmatch(manifest["aspects_sha256"])
            or aspects_sha is not None and manifest["aspects_sha256"] != aspects_sha
            or [part["year"] for part in manifest["years"]] != list(range(first, last + 1))):
        raise ValueError("invalid event catalog identity, aspect link or range")
    return raw, manifest


def read_year(directory, part, format_name=FORMAT, *, first_year=0):
    year = part["year"]
    if type(year) is not int or type(part["count"]) is not int:
        raise ValueError("invalid event catalog year or count")
    source = pinned(directory / shard_name(year), part["sha256"], MAX_BYTES)
    data = inflate(source)
    if set(data) != {"year", "rows"} or data["year"] != year or len(data["rows"]) != part["count"]:
        raise ValueError("invalid event shard year or count")
    validate_rows(
        year, data["rows"], raw=False, extended=format_name == EXTENDED_FORMAT, first_year=first_year,
    )
    return source, data["rows"]


def project(year, row, reviewed=()):
    start, width, body, family, code = row[:5]
    origin = JD_YEAR_ZERO + year_tick(year) / TICKS
    data = {"body": BODIES[body], "family": FAMILIES[family], "start_jd_tt": origin + start / TICKS,
            "end_jd_tt": origin + (start + width) / TICKS}
    if family in (INGRESS, STATION):
        if family == INGRESS:
            data["sign_index"] = code % 12
            code //= 12
        data["motion_after"] = ("direct", "retrograde")[code]
    if family == LUNAR:
        data["phase"] = ("new_moon", "first_quarter", "full_moon", "last_quarter")[code]
        data["elongation_degrees"] = (0, 90, 180, 270)[code]
        data["cycle_stage"] = ("CRESC1", "CRESC2", "CAL1", "CAL2")[code]
    if family in (SYNOD, LATITUDE_SYNOD):
        data["phase"] = ("D1", "R2", "R3", "D4")[code]
    if family == LATITUDE_SYNOD:
        tick = year_tick(year) + start
        data.update(start_jd_tt=JD_YEAR_ZERO + tick / TICKS,
                    end_jd_tt=JD_YEAR_ZERO + (tick + width) / TICKS,
                    cycle_start_jd_tt=JD_YEAR_ZERO + row[5] / TICKS)
    if family == SPEED_PEAK:
        midpoint = (data["start_jd_tt"] + data["end_jd_tt"]) / 2
        failed = (data["body"], midpoint) in reviewed
        data.update(direction=("direct", "retrograde")[code], speed_degrees_per_day=row[5] / SPEED_SCALE,
                    solar_review_status="horizons_outside_limits" if failed else "unreviewed")
    if family == APSIS:
        data.update(series_start_jd_tt=JD_YEAR_ZERO + row[5] / TICKS, series_index=row[6], series_size=row[7])
    return data


def stage(directory, expected_sha, aspects_sha, stage_to, report):
    raw, manifest = catalog(directory, expected_sha, aspects_sha)
    stage_to.mkdir()
    (stage_to / "manifest.json").write_bytes(raw)
    first, last = manifest["start_year"], manifest["end_year"]
    # Independently match the published Horizons samples by Julian midpoint.
    # The reader uses integer on-disk fields instead.
    review = parsed((Path(__file__).resolve().parents[1] / "docs" / "evidence" /
                     "tt-release-solar-horizons-1.1.0.json").read_bytes())
    reviewed = {(sample["body"], sample["midpoint_jd_tt"]) for sample in review["samples"]
                if not sample["within_limits"] and sample["family"] == "speed_peak"
                and review["event_manifest_sha256"] == expected_sha}
    found = set()
    examples = {}
    families = FAMILIES if manifest["format"] == EXTENDED_FORMAT else FAMILIES[:5]
    counts = Counter(dict.fromkeys(families, 0))
    query_years = {first, (first + last) // 2, last}
    for part in manifest["years"]:
        year = part["year"]
        source, rows = read_year(directory, part, manifest["format"], first_year=first)
        (stage_to / shard_name(year)).write_bytes(source)
        counts.update(FAMILIES[row[3]] for row in rows)
        for row in rows:
            if reviewed and row[3] == SPEED_PEAK:
                peak = project(year, row, reviewed)
                if peak["solar_review_status"] == "horizons_outside_limits":
                    key = (peak["body"], (peak["start_jd_tt"] + peak["end_jd_tt"]) / 2)
                    found.add(key)
                    examples[key] = peak
            if year in query_years:
                code = row[4] if row[3] in (SPEED_PEAK, LATITUDE_SYNOD) else 0
                examples.setdefault((year, row[3], code), project(year, row, reviewed))
            if row[3] == APSIS and row[6] > 1:
                examples.setdefault(("intermediate", row[2]), project(year, row))
    if found != reviewed:
        raise ValueError("published solar comparison refers to missing speed peaks")
    cases = [{"start": row["start_jd_tt"], "end": row["start_jd_tt"] + 1 / TICKS, "event": row}
             for row in examples.values()]
    write_json(report, {
        "manifest_sha256": expected_sha, "aspects_sha256": aspects_sha, "time_scale": "TT", **STATUS,
        "years": len(manifest["years"]), "start_year": first, "end_year": last,
        "records": sum(counts.values()), "families": dict(counts), "queries": cases,
    })


def verify_wheel(audit):
    import virgostars_events
    from virgostars_events import TtEventDataset

    if sys.base_prefix == sys.prefix or not Path(virgostars_events.__file__).resolve().is_relative_to(Path(sys.prefix).resolve()):
        raise ValueError("use an isolated wheel installation")
    try:
        TtEventDataset.open_bundled(expected_sha256="0" * 64, allow_unreviewed=True)
    except ValueError as error:
        if "SHA-256" not in str(error):
            raise
    else:
        raise ValueError("installed wheel accepted the wrong event manifest hash")
    with TtEventDataset.open_bundled(expected_sha256=audit["manifest_sha256"], allow_unreviewed=True) as catalog_reader:
        observed = catalog_reader.verify_all()
        if any(observed[key] != value for key, value in audit.items() if key != "queries"):
            raise ValueError("installed wheel event catalog differs from the integration audit")
        for sample in audit["queries"]:
            event = sample["event"]
            query = catalog_reader.between_tt_jd(
                sample["start"], sample["end"], body=event["body"], family=event["family"])
            if event not in query["events"]:
                raise ValueError("installed wheel lost a filtered TT event candidate")
            filters = {"body": event["body"], "family": event["family"]}
            before = sample["start"] - 1 / TICKS
            if before >= JD_YEAR_ZERO + year_tick(audit["start_year"]) / TICKS:
                if catalog_reader.next_tt_jd(before, **filters)["events"] != [event]:
                    raise ValueError("next event differs from audited row")
            if catalog_reader.previous_tt_jd(sample["end"], **filters)["events"] != [event]:
                raise ValueError("previous event differs from audited row")
        with catalog_reader.open_aspects() as reader:
            if reader.verify_all()["manifest_sha256"] != audit["aspects_sha256"]:
                raise ValueError("installed wheel did not open the linked aspect dataset")
    print(f"PASS installed wheel TT events: {audit['years']} years, {audit['records']} events")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    staging = modes.add_parser("stage")
    for option in ("dataset", "stage-to", "report"):
        staging.add_argument("--" + option, type=Path, required=True)
    for option in ("sha256", "aspects-sha256"):
        staging.add_argument("--" + option, required=True)
    wheel = modes.add_parser("wheel")
    wheel.add_argument("--audit", type=Path, required=True)
    wheel.add_argument("--audit-sha256", required=True)
    args = parser.parse_args()
    if args.mode == "stage":
        stage(args.dataset, args.sha256, args.aspects_sha256, args.stage_to, args.report)
    else:
        verify_wheel(parsed(pinned(args.audit, args.audit_sha256, MAX_BYTES)))


if __name__ == "__main__":
    main()
