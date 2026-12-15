# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Check the modelled replacement windows against P0, USNO and a second implementation."""
import argparse
from datetime import date
import hashlib
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryFile

from audit_moon_gaps import EVENTS_SHA, gaps, moon_rows, PHASES
from virgostars_events import TtEventDataset

KERNEL = "476096486def4e41bfceb29aa27f50784da0bce318902bcf7b88caad058cd4da"
PHASE_WINDOWS = [(2421960., 2422344., 13), (2458135., 2458489., 12)]
ARIES = 3487699.
P0 = "c7746927f9132aea8fc338524d4bc6927010229e1589ff6f1bff5e4f8f6d8c2e"


def jd(year):
    return date(year, 1, 1).toordinal() + 1721424.5


def usno(folder, year):
    source = (folder / f"usno-{year}.json").read_bytes()
    data = json.loads(source)
    result = []
    for row in data["phasedata"]:
        y, m, d = (row[k] for k in ("year", "month", "day"))
        if y != year:
            raise ValueError("unexpected USNO year")
        hour, minute = map(int, row["time"].split(":"))
        # NASA Espenak/Meeus 1900-1920 polynomial. The modern approximation uses
        # TT-UTC in place of TT-UT1 to compare against minute-resolution times.
        t = y + (m - .5) / 12 - 1900
        dt = (-2.79 + 1.494119*t - .0598939*t**2 + .0061966*t**3 - .000197*t**4
              if year == 1919 else 21.20 + .84493*(t-20) - .0761*(t-20)**2 + .0020936*(t-20)**3
              if year == 1920 else 69.184)
        result.append((date(y, m, d).toordinal() + 1721424.5
                       + ((hour*60+minute)*60 + dt)/86400, row["phase"].lower().replace(" ", "_")))
    if (year != 1920 and len(result) != 50) or len(result) != data["numphases"]:
        raise ValueError("incomplete USNO data")
    return result, hashlib.sha256(source).hexdigest()


def check(reader, sources, folder, stream):
    with (sources / "virgostars-events-20261110.vseph-p0").open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != P0:
            raise ValueError("unrecognized historical archive")
    synods = gaps(moon_rows(sources, "sinodi.csv"))
    original = moon_rows(sources, "ingresso_segni.csv")
    [(left, right)] = gaps(original)
    tail = [a for a in original if a >= right]
    if len(tail) != 2181 or any(row[2] != 0 for row in tail):
        raise ValueError("unexpected historical sign tail")
    if ([(a[1], b[1]) for a, b in synods] != [(44934, 44935), (46146, 46147)]
            or (left[1], right[1]) != (24421, 2676)):
        raise ValueError("changed historical anchors")
    def fetch(a, b, family):
        page = reader.between_tt_jd(a, b, family=family, body="Moon")
        view = reader.moon_recovery(start_jd_tt=a, end_jd_tt=b, family=family)
        if (page["events"] != view["events"] or view["source_p0_sha256"] != P0
                or view["coverage_certified"] is not False):
            raise ValueError("recovery view mismatch")
        if page["manifest_sha256"] != EVENTS_SHA:
            raise ValueError("catalog identity")
        return page["events"]

    reports = []
    for start, end, cycles in PHASE_WINDOWS:
        events = fetch(start, end, "lunar_phase")
        if [row["phase"] for row in events] != list(PHASES) * cycles:
            raise ValueError("missing or reordered lunar phases")
        year = 1919 if cycles == 13 else 2018
        sample, digest = usno(folder, year)
        # Compare the complete year including both boundary cycles.
        all_rows = reader.between_tt_jd(jd(year), jd(year+1), family="lunar_phase", body="Moon")["events"]
        errors = []
        for (tt, name), row in zip(sample, all_rows, strict=True):
            if name != row["phase"]:
                raise ValueError("USNO phase mismatch")
            errors.append(abs((row["start_jd_tt"] + row["end_jd_tt"])/2 - tt)*86400)
        if max(errors) > 60:
            raise ValueError(f"USNO discrepancy exceeds 60 s: {max(errors)}")
        if year == 1919:
            extra, extra_sha = usno(folder, 1920)
            sample += extra
        recovery_errors = []
        for r in events:
            mid = (r["start_jd_tt"] + r["end_jd_tt"])/2
            recovery_errors.append(min(abs(tt-mid)*86400 for tt,name in sample if name == r["phase"]))
            print(r["start_jd_tt"], r["end_jd_tt"], r["elongation_degrees"], 1, file=stream)
        if max(recovery_errors) > 60:
            raise ValueError("USNO recovery mismatch")
        reports.append(dict(year=year, recovery_max_seconds=max(recovery_errors), recovered_cycles=cycles, recovered_phases=len(events),
                            usno_count=len(errors), usno_sha256=digest, max_seconds=max(errors)))
    reports[0]["usno_1920_sha256"] = extra_sha
    before = reader.previous_tt_jd(jd(2100), body="Moon", family="ingress")["events"][0]
    if before["sign_index"] != 5:
        raise ValueError("unexpected start boundary")
    index, last, overlap, count = 6, before["start_jd_tt"], 0, 0
    shortest, longest = 10., 0.
    for year in range(2100, 5000, 20):
        for row in fetch(jd(year), jd(year+20), "ingress"):
            start = row["start_jd_tt"]
            if row["sign_index"] != index or row["motion_after"] != "direct" or not 1.5 < start-last < 3.:
                raise ValueError(f"Moon discontinuity near {start}")
            shortest, longest = min(shortest, start-last), max(longest, start-last)
            if start >= ARIES and index == 0:
                # Proximity check only. No UTC to TT clock offset is assumed.
                stamp = tail[overlap][0]
                label = stamp.toordinal()+1721424.5 + (stamp.hour*3600+stamp.minute*60+stamp.second)/86400
                if abs(label-start) >= 1:
                    raise ValueError("Aries counterpart outside one calendar day")
                overlap += 1
            print(start, row["end_jd_tt"], 30*index, 0, file=stream)
            count, last, index = count+1, start, (index+1) % 12
    if overlap != 2181 or not 0 < jd(5000) - last < 3:
        raise ValueError("Aries tail or final boundary")
    return dict(synods=reports, ingresses=dict(total=count, aries_counterparts=overlap,
                missing_sign_transitions=count-overlap, min_interval_days=shortest, max_interval_days=longest))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("sources", "catalog", "usno", "reference", "kernel", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    with args.kernel.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != KERNEL:
            raise ValueError("unrecognized DE441")
    with TemporaryFile("w+", encoding="ascii") as stream, TtEventDataset.open(
        args.catalog, expected_sha256=EVENTS_SHA, allow_unreviewed=True
    ) as reader:
        report = check(reader, args.sources, args.usno, stream)
        stream.seek(0)
        ref = json.loads(subprocess.check_output([args.reference, args.kernel], stdin=stream))
    if ref["count"] != [report["ingresses"]["total"], 100] or ref["outside_limits"] != [0, 0]:
        raise ValueError(f"unverified cross-check: {ref}")
    report.update(format="VSE-MR01", time_scale="TT", reference=ref, kernel_sha256=KERNEL,
                  tt_manifest_sha256=EVENTS_SHA, source_p0_sha256=P0, coverage_certified=False,
                  accuracy_verified=False, safe_to_import=False,
                  reference_order=["ingress", "lunar_phase"], max_allowed_arcsec=1.0,
                  crossing_margin_seconds=120, usno_max_allowed_seconds=60)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
