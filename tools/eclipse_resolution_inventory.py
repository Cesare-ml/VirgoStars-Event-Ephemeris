# Common Public Attribution License Version 1.0 (CPAL-1.0).
# Original Developer: Cesare-ml (VirgoStars project).
# Copyright (c) 2026 Cesare-ml. All Rights Reserved.
# See LICENSE, Exhibits A/B and NOTICE. Distributed AS IS.
# Attribution: Powered by VirgoStars — https://www.virgostars.it/
"""Discover solar and lunar alignments on two independent grids, then compare the inventory."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest, sha256
import json
from pathlib import Path
import subprocess

from eclipse_resolution import DAY, LUNAR, RECEIPT, SOLAR, TOOLS, require
from generate_eclipses import KERNEL_SHA, january1, summary

PARTITIONS = 16
BEGIN = january1(-5000)
END = january1(5001)


def scan(args, mode):
    def run(i):
        start = january1(-5000 + 10001*i//PARTITIONS)
        end = january1(-5000 + 10001*(i+1)//PARTITIONS)
        block = json.loads(subprocess.check_output(
            ["node", TOOLS/"eclipse_resolution_inventory.cjs", args.backend, args.kernel,
             str(start), str(end), mode]))
        require(all(start <= row[0] < end for row in block["events"]), "invalid partition")
        return block
    with ThreadPoolExecutor(args.jobs) as pool:
        chunks = list(pool.map(run, range(PARTITIONS)))
    candidates = [row for c in chunks for row in c["events"]]
    require(candidates[0][0] - BEGIN < 20 and END - candidates[-1][0] < 20, "boundary gap")
    gaps = [b[0]-a[0] for a, b in zip(candidates, candidates[1:])]
    require(min(gaps) > 10 and max(gaps) < 20 and
            all(a[1] != b[1] for a, b in zip(candidates, candidates[1:])),
            "unexpected alignment sequence")
    info = dict(step_days=1 if mode == "daily" else 0.5,
                offset_days=0 if mode == "daily" else 0.25,
                vector_pairs=sum(c["calls"] for c in chunks),
                minimum_solar_distance_km=min(c["minDistance"] for c in chunks),
                maximum_lunar_distance_km=max(c["maxMoon"] for c in chunks),
                alignments=len(candidates),
                shortest_interval_days=min(gaps), longest_interval_days=max(gaps))
    return candidates, info


def detected(row):
    require(len(row) in (3, 4) and (len(row) == 4) == (row[2] <= 11500), "missing limb check")
    return len(row) == 4 and row[3] > 0


def reconcile(daily, offset, source):
    require(len(daily) == len(offset), "grids disagree on the number of alignments")
    require(all(a[1] == b[1] and detected(a) == detected(b) and abs(a[0]-b[0])*DAY <= 30
                for a, b in zip(daily, offset)), "different grid solutions")
    result = {}
    for family in (SOLAR, LUNAR):
        all_rows = [r for r in daily if r[1] == (family == SOLAR)]
        present = [r for r in all_rows if detected(r)]
        absent = [r for r in all_rows if len(r) == 4 and not detected(r)]
        expected = [r["start_jd_tt"] for r in source if r["family"] == family]
        require(len(expected) == len(present), f"{family}: count discrepancy")
        errors = [abs(r[0]-t)*DAY for r, t in zip(present, expected)]
        second = [r[0] for r in offset if r[1] == (family == SOLAR) and detected(r)]
        errors2 = [abs(t-u)*DAY for t, u in zip(second, expected)]
        require(max(errors+errors2) <= 30, f"{family}: unmatched maximum")
        result[family] = dict(
            alignments=len(all_rows), wide_misses=len(all_rows)-len(present)-len(absent),
            close_misses=len(absent), closest_miss_km=-max(r[3] for r in absent),
            smallest_positive_overlap_km=min(r[3] for r in present),
            discovered=len(present), source=len(expected), one_to_one=len(errors),
            daily_maximum_error_seconds=summary(errors), offset_maximum_error_seconds=summary(errors2))
    require(sum(v["source"] for v in result.values()) == len(source), "unexpected source family")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "kernel", "backend", "report"):
        parser.add_argument("--"+name, type=Path, required=True)
    parser.add_argument("--jobs", type=int, default=8, choices=range(1, 65))
    args = parser.parse_args()
    require(not args.report.exists(), "use a new report path")
    args.kernel = args.kernel.resolve()
    with args.kernel.open("rb") as file:
        require(args.kernel.name == "de441.eph" and file_digest(file, "sha256").hexdigest()
                == KERNEL_SHA, "wrong classic DE441 file")

    # The worker receives only provider details and calendar bounds. Neither
    # source dates nor comparison catalogs are read until both searches end.
    daily, coarse = scan(args, "daily")
    offset, fine = scan(args, "offset")
    data = args.source.read_bytes()
    require(sha256(data).hexdigest() == RECEIPT["jsonl_sha256"], "wrong original eclipse archive")
    rows = list(map(json.loads, data.splitlines()))
    result = reconcile(daily, offset, rows)
    receipt = dict(profile="eclipse_resolution_inventory_v1", time_scale="TT",
                   source_sha256=RECEIPT["jsonl_sha256"], kernel_sha256=KERNEL_SHA,
                   swiss=RECEIPT["swiss"], start_inclusive=BEGIN, end_exclusive=END,
                   partitions=PARTITIONS, daily=coarse, offset=fine,
                   largest_alignment_difference_seconds=max(abs(a[0]-b[0])*DAY
                                                            for a, b in zip(daily, offset)),
                   matching_limit_seconds=30, results=result,
                   scope="Two discrete searches under the same geometry and DE441 kernel",
                   absolute_accuracy_certified=False)
    with args.report.open("xb") as file:
        file.write((json.dumps(receipt, indent=2, allow_nan=False)+"\n").encode())
    print(json.dumps(result))


if __name__ == "__main__":
    main()
