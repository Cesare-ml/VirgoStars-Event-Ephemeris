# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Build the separate TT research supplement from the two validated generation outputs."""
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path
import argparse

SOURCES = {
    "chiron.jsonl": "b75605f58acb22071b335a7a291d6607495d0687bc01523e72c0e546ab5eebe1",
    "eclipses.jsonl": "76d3ac04300f74aa850b5cda8621a941186b553a0a63fd099bef249f5ba68d43",
}
EXPECTED = dict(ingress=112, station=392, speed_peak=435, aspect=35179, synod_phase=784,
                latitude_synod_phase=12, solar_eclipse=23752, lunar_eclipse=24085)


def build(directory, output):
    rows = []
    for name, digest in SOURCES.items():
        raw = (directory / name).read_bytes()
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError(f"{name} requires review before repinning")
        rows.extend(map(json.loads, raw.splitlines()))
    rows.sort(key=lambda r: (r["start_jd_tt"], r["family"], r.get("body_b", "")))
    counts = Counter(r["family"] for r in rows)
    if counts != EXPECTED:
        raise ValueError("unexpected family totals")
    if any(type(r["reference_within_limits"]) is not bool for r in rows):
        raise ValueError("missing comparison")
    passing = Counter(r["family"] for r in rows if r["reference_within_limits"])
    header = dict(format="VSE-TS01", time_scale="TT", records=len(rows),
                  accuracy_verified=False, coverage_certified=False, safe_to_import=False,
                  license="CC-BY-4.0", attribution="VirgoStars https://www.virgostars.it/",
                  source_sha256=SOURCES, years_inclusive={"Chiron":[1900,2099], "eclipses":[-5000,5000]},
                  families=counts, within_swiss_limits=passing)
    with output.open("xb") as dest, gzip.GzipFile(filename="", mode="wb", fileobj=dest,
                                                 compresslevel=9, mtime=0) as writer:
        for record in [header, *rows]:
            line = json.dumps(record, sort_keys=True, separators=(",", ":"), allow_nan=False)
            writer.write((line + "\n").encode("ascii"))
    header["supplement_sha256"] = hashlib.sha256(output.read_bytes()).hexdigest()
    return header


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    print(json.dumps(build(args.directory, args.output), indent=2, sort_keys=True))
