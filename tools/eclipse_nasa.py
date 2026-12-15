# Common Public Attribution License Version 1.0 (CPAL-1.0).
# Original Developer: Cesare-ml (VirgoStars project).
# Copyright (c) 2026 Cesare-ml. All Rights Reserved.
# See LICENSE, Exhibits A/B and NOTICE. Distributed AS IS.
# Attribution: Powered by VirgoStars — https://www.virgostars.it/
"""Optional independent eclipse audit against NASA GSFC century tables."""

from bisect import bisect_left
from hashlib import sha256
from pathlib import Path
import re

KINDS = {"N": "penumbral", "T": "total", "P": "partial", "H": "hybrid", "A": "annular"}
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def names(profile):
    for year in range(-1999, 3001, 100):
        period = (f"{year:04d}-{year+99:04d}" if year > 0
                  else f"-{-year:04d}--{-year-99:04d}")
        yield f"{profile}{period}.html"


def epoch(year, month, day, clock):
    """NASA calendar switches from Julian to Gregorian on 1582-10-15."""
    h, m, s = map(int, clock.split(":"))
    a = (14 - month) // 12
    y, mo = year + 4800 - a, month + 12*a - 3
    days = day + (153*mo + 2)//5 + 365*y + y//4
    if (year, month, day) >= (1582, 10, 15):
        days += y//400 - y//100 - 32045
    else:
        days -= 32083
    return days - 0.5 + (h * 3600 + m * 60 + s) / 86400


def samples(directory, profile):
    combined, rows = sha256(), []
    for name in names(profile):
        raw = (directory/name).read_bytes()
        combined.update(sha256(raw).digest())
        for line in raw.decode("latin-1").splitlines():
            if "5MC" + profile + "map/" not in line:
                continue
            fields = re.sub("<[^>]+>", "", line).split()
            if not fields or not re.fullmatch(r"\d{5}", fields[0]):
                continue
            if int(fields[0]) != len(rows) + 1:
                raise ValueError(f"{name}: discontinuous NASA catalog numbers")
            jd = epoch(int(fields[1]), MONTHS.index(fields[2]) + 1, int(fields[3]), fields[4])
            rows.append((jd, KINDS[fields[8][0]]))
    if len(rows) != {"LE": 12064, "SE": 11898}[profile] or rows != sorted(rows):
        raise ValueError(f"{profile}: incomplete NASA catalog, {len(rows)} rows")
    return rows, combined.hexdigest()


def compare_nasa(rows, reference, directory):
    from generate_eclipses import summary
    report = {}
    for family, profile in [("lunar_eclipse", "LE"), ("solar_eclipse", "SE")]:
        table, digest = samples(directory, profile)
        times = [r[0] for r in table]
        first = epoch(-1999, 1, 1, "00:00:00")
        end = epoch(3001, 1, 1, "00:00:00")
        local = [r for r in rows if r["family"] == family and first <= r["start_jd_tt"] < end]
        ref = [r["start_jd_tt"] for r in reference if r["family"] == family]
        matched, missed, different = [], [], 0
        for row in local:
            when = row["start_jd_tt"]
            pos = bisect_left(times, when - 1)
            if pos == len(times) or times[pos] > when + 1:
                continue
            jd, kind = table[pos]
            seconds = abs(jd - when) * 86400
            different += int(kind != row["kind"])
            matched.append(seconds)
            i = bisect_left(ref, when - 1)
            if i >= len(ref) or ref[i] > when + 1:
                missed.append((seconds, kind != row["kind"]))
        report[family] = dict(source=f"https://eclipse.gsfc.nasa.gov/{profile}cat5/{profile}catalog.html",
            pages_digest=digest, local_records=len(local), nasa_records=len(table),
            matched=len(matched), kind_differences=different,
            maxima_seconds=summary(matched),
            swiss_unmatched_found_in_nasa=len(missed),
            swiss_unmatched_kind_differences=sum(diff for _, diff in missed),
            swiss_unmatched_maximum_seconds=summary([s for s, _ in missed]))
    return report


if __name__ == "__main__":
    import argparse
    from urllib.request import urlopen
    parser = argparse.ArgumentParser(description="Cache public GSFC tables for a local comparison")
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    args.directory.mkdir(exist_ok=True)
    for code in ("LE", "SE"):
        for filename in names(code):
            path = args.directory / filename
            if not path.exists():
                with urlopen(f"https://eclipse.gsfc.nasa.gov/{code}cat5/{filename}", timeout=60) as res:
                    content = res.read(1024 * 1024)
                if not 20000 < len(content) < 1024 * 1024:
                    raise ValueError(f"{filename}: unexpected page size")
                with path.open("xb") as file:
                    file.write(content)
        samples(args.directory, code)
