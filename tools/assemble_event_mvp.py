#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Audit and assemble a TT event catalog from checkpointed scans."""

import argparse
from calendar import monthrange
from collections import Counter, defaultdict
from dataclasses import dataclass
import gzip
import hashlib
from itertools import chain
import json
import math
import os
from pathlib import Path
import subprocess
import tempfile
import zlib

from run_aspect_mvp import digest, write_json
from verify_aspect_mvp_dataset import (
    BODIES, FIRST_YEAR, LAST_YEAR, MAX_MANIFEST, Dataset, SHA, STATUS, TICKS, january1, parsed, pinned, year_label,
)

FORMAT = "VSE-TE01"
EXTENDED_FORMAT = "VSE-TE02"
RAW = FORMAT + "-raw"
EXTENDED_RAW = EXTENDED_FORMAT + "-raw"
PAD = 3
LATITUDE_PAD = 300
MAX_BYTES = 512 * 1024
SPEED_SCALE = 10**9
MAX_SPEED = 360 * SPEED_SCALE
MAX_ROWS = 10_000
INGRESS, STATION, LUNAR, SYNOD, APSIS, SPEED_PEAK, LATITUDE_SYNOD = range(7)
FAMILIES = ("ingress", "station", "lunar_phase", "synod_phase", "apsis_conjunction",
            "speed_peak", "latitude_synod_phase")
ROOT_WIDTH = 100
GRID_TOLERANCE = 200
SHORT_MOTION_PAIR = TICKS // 8  # Three hours, the coarsest search cadence.
MOTION_REFERENCE_MARGIN = 120 / 86_400
APSIS_SPEED_HALF_STEP_SECONDS = 60
MOTION_REFERENCE_SPEED_FLOOR = 1e-8  # Degrees per day.
JD_YEAR_ZERO = 1721059.5


def year_tick(year):
    return int(january1(year) - JD_YEAR_ZERO) * TICKS


def shard_name(year):
    return year_label(year) + ".json.gz"


def encoded(value):
    return (json.dumps(value, separators=(",", ":"), allow_nan=False) + "\n").encode()


def store_new(path, data, limit=MAX_BYTES):
    if not 0 < len(data) <= limit:
        raise ValueError(f"Oversized assembly output: {path}")
    if path.exists():
        if pinned(path, hashlib.sha256(data).hexdigest(), limit) != data:
            raise ValueError(f"Existing output differs from this assembly: {path}")
        return
    with tempfile.NamedTemporaryFile(dir=path.parent, suffix=".tmp", delete=False) as file:
        temporary = Path(file.name)
        file.write(data)
        file.flush()
        os.fsync(file.fileno())
    try:
        try:
            os.link(temporary, path)
        except FileExistsError:
            if pinned(path, hashlib.sha256(data).hexdigest(), limit) != data:
                raise ValueError(f"Existing output differs from this assembly: {path}")
    finally:
        temporary.unlink()


def inflate(data):
    decoder = zlib.decompressobj(wbits=31)
    unpacked = decoder.decompress(data, MAX_BYTES + 1)
    if len(unpacked) > MAX_BYTES or not decoder.eof or decoder.unused_data or decoder.unconsumed_tail:
        raise ValueError("invalid or oversized annual gzip")
    return parsed(unpacked)


def sorted_key(row):
    start, width, body, family, code = row[:5]
    return start, body, family, code, width


def valid_identity(body, family, code, *, raw, extended=False):
    if not 0 <= body < len(BODIES) or not 0 <= family < (len(FAMILIES) if extended else 5):
        return False
    if family == INGRESS:
        return 0 <= code < 24
    if family == STATION:
        return code in (0, 1)
    if family == LUNAR:
        return body == 1 and 0 <= code < 4
    if family == SYNOD:
        return ((2 <= body <= 9 and code in ((0, 2) if raw else (0, 1, 2, 3)))
                or (body in (10, 11) and code == 0))
    if family == APSIS:
        return body in (12, 13) and code == 0
    if family == SPEED_PEAK:
        return 0 <= body <= 9 and code in (0, 1)
    return 1 <= body <= 9 and 0 <= code < 4


def validate_rows(year, rows, *, raw, extended=False, first_year=0):
    origin = year_tick(year)
    limit = year_tick(year + 1) - origin
    previous = None
    if not isinstance(rows, list) or not 0 < len(rows) <= MAX_ROWS:
        raise ValueError(f"{year}: invalid event record count")
    for row in rows:
        if not isinstance(row, list) or len(row) not in (5, 6, 8):
            raise ValueError(f"{year}: invalid event record length")
        if any(type(value) is not int for value in row):
            raise ValueError(f"{year}: invalid event record field")
        start, span, body, family, code = row[:5]
        key = sorted_key(row)
        if (not 0 <= start < limit or not 0 <= span <= ROOT_WIDTH or start + span > limit
                or not valid_identity(body, family, code, raw=raw, extended=extended)
                or previous is not None and key <= previous):
            raise ValueError(f"{year}: invalid, unordered or duplicate event record")
        previous = key
        if not raw and family == APSIS:
            if len(row) != 8:
                raise ValueError(f"{year}: solar apsis event is missing series metadata")
            anchor, index, size = row[5:]
            if not (year_tick(min(first_year, 0) - PAD) <= anchor <= origin + start and 1 <= index <= size <= 100
                    and (index == 1) == (anchor == origin + start)):
                raise ValueError(f"{year}: invalid apsis series metadata")
        elif family == SPEED_PEAK:
            if len(row) != 6 or not 0 < abs(row[5]) <= MAX_SPEED or (row[5] < 0) != (code == 1):
                raise ValueError(f"{year}: invalid signed longitude peak speed")
        elif not raw and family == LATITUDE_SYNOD:
            if (len(row) != 6 or not year_tick(min(first_year, 0) - LATITUDE_PAD) <= row[5] <= origin + start
                    or (row[5] == origin + start) != (code == 0)):
                raise ValueError(f"{year}: invalid latitude synod anchor")
        elif len(row) != 5:
            raise ValueError(f"{year}: unexpected metadata on event")


@dataclass(frozen=True)
class RawDataset:
    directory: Path
    digest: str
    run: dict
    entries: list
    run_sha256: str

    @classmethod
    def open(cls, directory, expected, step):
        manifest = parsed(pinned(directory / "manifest.json", expected, MAX_MANIFEST))
        if set(manifest) != {"format", "run_sha256", "years"} or manifest["format"] not in (RAW, EXTENDED_RAW):
            raise ValueError(f"invalid raw event manifest: {directory}")
        run = parsed(pinned(directory / "run.json", manifest["run_sha256"], 16 * 1024))
        first, last = run["start_year"], run["end_year"]
        extended = manifest["format"] == EXTENDED_RAW
        pad = LATITUDE_PAD if extended else PAD
        if (type(first) is not int or type(last) is not int or not (FIRST_YEAR if extended else 0) <= first <= last <= (LAST_YEAR if extended else 2200)
                or run["format"] != manifest["format"] or run["time_scale"] != "TT" or run["pad_years"] != pad
                or run["step_centiseconds"] != step):
            raise ValueError(f"invalid raw event run: {directory}")
        entries = manifest["years"]
        if [part["year"] for part in entries] != list(range(first - pad, last + pad + 1)):
            raise ValueError(f"invalid raw event year coverage: {directory}")
        for part in entries:
            if (set(part) != {"year", "sha256", "count"} or type(part["year"]) is not int
                    or type(part["count"]) is not int or not 0 < part["count"] <= MAX_ROWS
                    or not SHA.fullmatch(part["sha256"])):
                raise ValueError(f"invalid raw event year entry: {directory}")
        return cls(directory, expected, run, entries, manifest["run_sha256"])

    def rows(self, part):
        year = part["year"]
        source = self.directory / shard_name(year)
        decoded = inflate(pinned(source, part["sha256"], MAX_BYTES))
        if (set(decoded) != {"format", "year", "run_sha256", "rows"} or decoded["format"] != self.run["format"]
                or decoded["year"] != year or decoded["run_sha256"] != self.run_sha256
                or len(decoded["rows"]) != part["count"]):
            raise ValueError(f"raw event shard identity mismatch: {source}")
        validate_rows(year, decoded["rows"], raw=True, extended=self.run["format"] == EXTENDED_RAW)
        return decoded["rows"]


def groups(rows, *, angular=False):
    result = defaultdict(list)
    for row in rows:
        start, width, body, family, code = row[:5]
        if angular and not LUNAR <= family <= APSIS:
            continue
        if angular and family == SYNOD and body in (2, 3):
            code = 0  # Old VSE-TT01 has no inferior/superior label.
        result[(body, family, code)].append((start, start + width))
    return result


def compare(left, right):
    for key in sorted(left.keys() | right.keys()):
        first, second = left[key], right[key]
        i = j = 0
        while i < len(first) and j < len(second):
            a, b = first[i]
            c, d = second[j]
            if a <= d + GRID_TOLERANCE and c <= b + GRID_TOLERANCE:
                i += 1
                j += 1
            elif b < c:
                yield key, "left_only", first[i]
                i += 1
            else:
                yield key, "right_only", second[j]
                j += 1
        for label, remainder in (("left_only", first[i:]), ("right_only", second[j:])):
            for span in remainder:
                yield key, label, span


def source_angular(rows):
    for start, width, a, body, flags in rows:
        if a != 0 or flags & 16:
            continue
        code = flags & 7
        if body == 1 and code % 2 == 0:
            yield [start, width, body, LUNAR, (4 - code // 2) % 4]
        if body in (2, 3) and code == 0:
            yield [start, width, body, SYNOD, 0]
        if 4 <= body <= 9 and code in (0, 4):
            yield [start, width, body, SYNOD, code // 2]
        if body >= 10 and code == 0:
            yield [start, width, body, SYNOD if body <= 11 else APSIS, 0]


def four_month_cutoff(year, tick):
    day, fraction = divmod(tick, TICKS)
    month = 1
    while day >= monthrange(year, month)[1]:
        day -= monthrange(year, month)[1]
        month += 1
    y, m = divmod(year * 12 + month - 1 + 4, 12)
    last = monthrange(y, m + 1)[1]
    return year_tick(y) + TICKS * (sum(monthrange(y, n)[1] for n in range(1, m + 1))
                                   + min(day, last - 1)) + fraction


def label_series(records):
    """For each lunar apsis, keep all roots in each four-calendar-month series."""
    for stream in records.values():
        pos = 0
        while pos < len(stream):
            year, first = stream[pos]
            cutoff = four_month_cutoff(year, first[0])
            first_tick = year_tick(year) + first[0]
            end = pos + 1
            while end < len(stream) and event_tick(stream[end]) <= cutoff:
                end += 1
            for index in range(pos, end):
                stream[index][1].extend((first_tick, index - pos + 1, end - pos))
            pos = end


def event_tick(event):
    return year_tick(event[0]) + event[1][0]


def attach_planetary_stations(by_year, transitions, first, last):
    findings = []
    additional_reversals = Counter()
    for body, stream in transitions.items():
        anchors = [index for index, (_, row) in enumerate(stream) if row[3:] == [SYNOD, 0]]
        for a, b in zip(anchors, anchors[1:]):
            if stream[b][0] < first or stream[a][0] > last:
                continue
            candidates = stream[a + 1:b]
            codes = [row[4] if row[3] == SYNOD else 1 if row[4] == 1 else 3 for _, row in candidates]
            # The VirgoStars phase refers to the retrograde interval that
            # contains R3. Separate reversals stay in the station family.
            if codes.count(2) != 1 or not 1 <= codes.index(2) < len(codes) - 1:
                selected = None
            else:
                r3 = codes.index(2)
                selected = (r3 - 1, r3 + 1) if codes[r3 - 1:r3 + 2] == [1, 2, 3] else None
            if selected is None:
                findings.append({"body": BODIES[body], "d1_jd_tt": JD_YEAR_ZERO + event_tick(stream[a]) / TICKS,
                                 "observed_phase_codes": codes})
                continue
            if len(codes) > 3:
                additional_reversals[BODIES[body]] += len(codes) - 3
            for index in selected:
                year, row = candidates[index]
                if first <= year <= last:
                    by_year[year].append([*row[:3], SYNOD, codes[index]])
    return findings, additional_reversals


def attach_latitude_synods(by_year, streams, first, last):
    """Use the first latitude turn of the correct sign in each solar half-cycle."""
    findings = []

    def store(event, anchor):
        year, row = event
        if first <= year <= last:
            by_year[year].append([*row, anchor])

    def finding(event, reason):
        year, row = event
        if first <= year <= last:
            findings.append({"body": BODIES[row[2]], "year": year,
                             "jd_tt": JD_YEAR_ZERO + event_tick(event) / TICKS,
                             "phase": ("D1", "R2", "R3", "D4")[row[4]], "reason": reason})

    for stream in streams.values():
        half = turn = anchor = None
        for event in stream:
            _, row = event
            code = row[4]
            if code in (1, 3):
                if half is not None and code == half[1][4] + 1 and turn is None:
                    turn = event
                continue
            if half is not None:
                if half[1][4] == code:
                    finding(event, "nonalternating_crossings")
                elif turn is None:
                    finding(half, "absent_latitude_turn")
                elif anchor is not None:
                    store(turn, anchor)
            if code == 0:
                anchor = event_tick(event)
            if anchor is None:
                finding(event, "absent_d1_anchor")
            else:
                store(event, anchor)
            half, turn = event, None
        if half is not None:
            finding(half, "unclosed_half_cycle")
    return findings


def short_motion_pairs(motions, latitudes, max_gap=SHORT_MOTION_PAIR):
    """Select clusters of two adjacent opposite turns within the given interval."""
    for streams, family in ((motions, STATION), (latitudes, LATITUDE_SYNOD)):
        for stream in streams.values():
            turns = (event for event in stream if event[1][3] == family
                     and (family != LATITUDE_SYNOD or event[1][4] in (1, 3)))
            cluster = []
            for event in chain(turns, (None,)):
                if event is None or (cluster and event_tick(event) - event_tick(cluster[-1]) > max_gap):
                    if len(cluster) == 2:
                        first, last = cluster
                        if first[1][4] != last[1][4]:
                            yield first, last, family
                    cluster = []
                if event is not None:
                    cluster.append(event)


def motion_reference(requests, reference, kernel, identity):
    """Check all requested sample epochs, targets and the reference identity."""
    probe = Path(__file__).with_name("probe_aspect_mvp_reference.cjs")
    samples = []
    for index in range(0, len(requests), 1024):
        chunk = requests[index:index + 1024]
        process = subprocess.run(["node", str(probe), str(reference), str(kernel)],
                                 input=json.dumps(chunk), text=True, capture_output=True, timeout=300)
        if process.returncode:
            raise ValueError(f"Independent motion comparison failed: {process.stderr.strip()}")
        answer = json.loads(process.stdout)
        if any(answer.get(key) != value for key, value in identity.items()):
            raise ValueError("Independent motion reference used a different binary")
        for expected, observations in zip(chunk, answer["samples"], strict=True):
            physical = {str(expected[key]) for key in ("a", "b") if expected[key] < 10}
            if ([row["tdb"] for row in observations] != expected["tdb"]
                    or any(row["direct_obliquity"] is not True
                           or set(row["planets"]) != physical for row in observations)):
                raise ValueError("Independent motion reference used a different epoch or frame")
            samples.append(observations)
    return samples


def review_short_apsis_pairs(stations, reference, kernel, identity, rejected):
    """Compare sub-minute reversals with speeds derived from independent lunar positions."""
    import erfa
    import numpy as np
    from check_aspect_mvp_reference import SECONDS, lunar_points, tdb

    apogee, perigee = 12, 13
    half_step = APSIS_SPEED_HALF_STEP_SECONDS / SECONDS
    pairs, epochs, requests = [], [], []
    for first, last, _ in short_motion_pairs({apogee: stations.get(apogee, [])}, {},
                                             APSIS_SPEED_HALF_STEP_SECONDS * (TICKS // SECONDS)):
        if any((year, *row[:5]) in rejected for year, row in (first, last)):
            continue
        left, right = JD_YEAR_ZERO + event_tick(first) / TICKS, JD_YEAR_ZERO + event_tick(last) / TICKS
        for tt in (left - MOTION_REFERENCE_MARGIN, left, (left + right) / 2, right,
                   right + MOTION_REFERENCE_MARGIN):
            sample = (tt - half_step, tt, tt + half_step)
            epochs.append(sample)
            requests.append({"a": 0, "b": apogee, "tdb": [tdb(jd, erfa) for jd in sample],
                             "direct_obliquity": True})
        pairs.append((first, last))

    observations = motion_reference(requests, reference, kernel, identity)
    speeds = []
    for tt, records in zip(epochs, observations, strict=True):
        before = lunar_points(tt[0], records[0]["moon"], erfa, np)[apogee]
        after = lunar_points(tt[2], records[2]["moon"], erfa, np)[apogee]
        speeds.append(((after - before + 180) % 360 - 180) / (tt[2] - tt[0]))
    candidate_years = {event[0] for pair in pairs for event in pair}
    antipodes = {(year, *row[:5]) for year, row in stations.get(perigee, []) if year in candidate_years}
    findings = []
    for index, (first, last) in enumerate(pairs):
        rates = speeds[index * 5:(index + 1) * 5]
        if not one_direction(rates) or (rates[0] < 0) != (first[1][4] == 0):
            continue
        for year, row in (first, last):
            mirror = (year, *row[:2], perigee, *row[3:5])
            if mirror not in antipodes:
                raise ValueError("Missing antipodal perigee in short apsis pair")
            rejected.update(((year, *row[:5]), mirror))
        findings.append({"turns": [{"year": year, "row": row[:5]} for year, row in (first, last)],
                         "reference_speeds_degrees_per_day": rates})
    return {"pairs_checked": len(pairs), "pairs_excluded": findings}


def review_motion_pairs(stations, latitudes, reference, kernel, start_year, end_year):
    """Review short reversals where the output has numerical or optical ambiguity."""
    import erfa
    from check_aspect_mvp_reference import tdb

    lower = JD_YEAR_ZERO + year_tick(start_year) / TICKS
    upper = JD_YEAR_ZERO + year_tick(end_year + 1) / TICKS - 1 / TICKS
    pairs, requests = [], []
    rejected = set()
    unresolved = []
    for first, last, _ in short_motion_pairs(stations, latitudes, ROOT_WIDTH):
        if (start_year <= first[0] <= last[0] <= end_year
                and event_tick(last) <= event_tick(first) + first[1][1]):
            rejected.update((year, *row[:5]) for year, row in (first, last))
            unresolved.append([{"year": year, "row": row[:5]} for year, row in (first, last)])
    for first, last, family in short_motion_pairs(stations, latitudes):
        if (not start_year <= first[0] <= last[0] <= end_year
                or any((year, *row[:5]) in rejected for year, row in (first, last))):
            continue
        body = first[1][2]
        if body >= 10:
            continue
        left, right = JD_YEAR_ZERO + event_tick(first) / TICKS, JD_YEAR_ZERO + event_tick(last) / TICKS
        epochs = (max(lower, left - MOTION_REFERENCE_MARGIN), left, (left + right) / 2, right,
                  min(upper, right + MOTION_REFERENCE_MARGIN))
        pairs.append((first, last, family))
        requests.append({"a": 0, "b": body, "tdb": [tdb(jd, erfa) for jd in epochs],
                         "direct_obliquity": True, "review_motion": True})
    native = reference.parent / "native" / "virgostars_ephemeris.node"
    identity = {"module_sha256": digest(reference), "native_sha256": digest(native)}
    judged = [[row["motion"] for row in sample]
              for sample in motion_reference(requests, reference, kernel, identity)]

    findings = []
    for (first, last, family), samples in zip(pairs, judged, strict=True):
        field = "latitude_speed" if family == LATITUDE_SYNOD else "longitude_speed"
        rates = [row[field] for row in samples]
        if (not all(row["solar_projection"]["status"] == "inside_apparent_disk" for row in samples)
                or not one_direction(rates)):
            continue
        rejected.update((year, *row[:5]) for year, row in (first, last))
        findings.append({"body": BODIES[first[1][2]], "family": FAMILIES[family],
                         "turns": [{"year": year, "row": row[:5]} for year, row in (first, last)],
                         "reference_speeds_degrees_per_day": rates,
                         "limb_offsets_arcsec": [row["solar_projection"]["limb_offset_arcsec"] for row in samples]})
    apsides = review_short_apsis_pairs(stations, reference, kernel, identity, rejected)
    return rejected, {
        "reference": identity, "pairs_checked": len(pairs), "roots_excluded": len(rejected),
        "pairs_excluded": findings, "unresolved_pairs": unresolved, "apsis_review": apsides,
    }


def one_direction(rates):
    floor = MOTION_REFERENCE_SPEED_FLOOR
    return (len(rates) == 5 and all(math.isfinite(rate) for rate in rates)
            and (all(rate > floor for rate in rates) or all(rate < -floor for rate in rates)))


def collect(scans, aspects, reference=None, kernel=None):
    preferred = scans[-1]
    first, last = preferred.run["start_year"], preferred.run["end_year"]
    motions = defaultdict(list)
    latitudes = defaultdict(list)
    series = defaultdict(list)
    by_year = {}
    counts = Counter()
    by_comparison = defaultdict(Counter)
    examples = []
    moon = None
    for parts in zip(*(scan.entries for scan in scans), strict=True):
        year = parts[-1]["year"]
        grids = [scan.rows(part) for scan, part in zip(scans, parts, strict=True)]
        rhs = grids[-1]
        grouped = [groups(rows) for rows in grids]
        labels = ("grid_3h_90min", "grid_90min_45min", "grid_45min_22m30s")
        audits = [(labels[i], compare(grouped[i], grouped[i + 1])) for i in range(len(grids) - 1)]
        if first <= year <= last:
            part = aspects.manifest["years"][year - aspects.run["start_year"]]
            audits.append(("aspect_source", compare(groups(source_angular(aspects.rows(part)), angular=True),
                                                   groups(rhs, angular=True))))
            by_year[year] = [row for row in rhs if row[3] != LATITUDE_SYNOD]
        for name, result in audits:
            for (body, family, code), side, (start, end) in result:
                counts[name] += 1
                by_comparison[name][f"{BODIES[body]}/{FAMILIES[family]}/{side}"] += 1
                if sum(example["check"] == name for example in examples) < 100:
                    examples.append({"check": name, "year": year, "body": BODIES[body],
                                     "family": FAMILIES[family], "code": code, "side": side,
                                     "start_jd_tt": JD_YEAR_ZERO + (year_tick(year) + start) / TICKS,
                                     "end_jd_tt": JD_YEAR_ZERO + (year_tick(year) + end) / TICKS})
        for row in rhs:
            _, _, body, kind, code = row[:5]
            if kind == LATITUDE_SYNOD:
                latitudes[body].append((year, row))
            if (kind == STATION or kind == SYNOD) and 2 <= body <= 9:
                motions[body].append((year, row))
            if kind == APSIS:
                series[body].append((year, row))
            if kind == LUNAR:
                if moon is not None and code != (moon + 1) % 4 and first <= year <= last:
                    counts["lunar_order"] += 1
                moon = code
    motion_review = None
    if reference is not None:
        stations = defaultdict(list)
        for year, rows in by_year.items():
            for row in rows:
                if row[3] == STATION:
                    stations[row[2]].append((year, row))
        rejected, motion_review = review_motion_pairs(stations, latitudes, reference, kernel, first, last)
        for streams in (motions, latitudes):
            for body, stream in streams.items():
                streams[body] = [(year, row) for year, row in stream if (year, *row[:5]) not in rejected]
        for year, rows in by_year.items():
            by_year[year] = [row for row in rows if row[3] != STATION or (year, *row[:5]) not in rejected]
    label_series(series)
    cycles, secondary = attach_planetary_stations(by_year, motions, first, last)
    latitude_findings = attach_latitude_synods(by_year, latitudes, first, last)
    return by_year, counts, by_comparison, examples, cycles, secondary, latitude_findings, motion_review


def source_identity(run):
    result = {key: val for key, val in run.items() if key not in ("step_centiseconds", "generator_sha256", "reused_manifest_sha256")}
    result["algorithms"] = {key: sha for key, sha in run["generator_sha256"].items()
                            if key != "generate_event_mvp.cjs"}
    return result


def assemble(scans, aspects, output, reference=None, kernel=None):
    preferred = scans[-1]
    if any(source_identity(scan.run) != source_identity(preferred.run) for scan in scans[:-1]):
        raise ValueError("TT event grids have different source identities")
    first, last = preferred.run["start_year"], preferred.run["end_year"]
    if not aspects.run["start_year"] <= first <= last <= aspects.run["end_year"]:
        raise ValueError("aspect dataset does not cover the requested event years")
    provider = aspects.run["provider"]
    if any(provider.get(key) != value for key, value in preferred.run["provider"].items()):
        raise ValueError("aspect and event production providers differ")
    extended = preferred.run["format"] == EXTENDED_RAW
    format_name = EXTENDED_FORMAT if extended else FORMAT
    if extended and (reference is None or kernel is None or digest(kernel) != provider["kernel_sha256"]):
        raise ValueError("VSE-TE02 needs the independent reference module and matching DE441 kernel")
    by_year, issues, by_comparison, examples, cycles, secondary, latitude_findings, motion_review = collect(
        scans, aspects, reference, kernel)
    if extended:
        issues["latitude_cycles"] = len(latitude_findings)
        provider = {**provider, "motion_review_sha256": hashlib.sha256(encoded(motion_review)).hexdigest()}
    output.mkdir(parents=True, exist_ok=True)
    records = Counter()
    by_body = defaultdict(Counter)
    repeated_series = Counter()
    years = []
    for year, rows in by_year.items():
        rows.sort(key=sorted_key)
        validate_rows(year, rows, raw=False, extended=extended, first_year=first)
        for row in rows:
            name = FAMILIES[row[3]]
            records[name] += 1
            by_body[BODIES[row[2]]][name] += 1
            if row[3] == APSIS and row[6] == 1 and row[7] > 1:
                repeated_series[BODIES[row[2]]] += 1
        raw = encoded({"year": year, "rows": rows})
        file = output / shard_name(year)
        store_new(file, gzip.compress(raw, compresslevel=6, mtime=0))
        years.append({"year": year, "sha256": digest(file), "count": len(rows)})
    manifest = {
        "format": format_name, "time_scale": "TT", **STATUS, "start_year": first, "end_year": last,
        "aspects_sha256": aspects.digest, "event_grid_sha256": [scan.digest for scan in scans],
        "provider": provider, "years": years,
    }
    file = output / "manifest.json"
    store_new(file, encoded(manifest), MAX_MANIFEST)
    return {
        "kind": format_name + "_ASSEMBLY", "time_scale": "TT", **STATUS,
        "start_year": first, "end_year": last, "years": len(years),
        "manifest_sha256": digest(file), "aspects_sha256": aspects.digest,
        "event_grid_sha256": manifest["event_grid_sha256"],
        "records": sum(records.values()), "families": dict(records), "bodies": dict(by_body),
        "repeated_apsis_series": dict(repeated_series),
        "findings": {**issues, "synod_cycles": len(cycles)}, "examples": examples,
        "comparison_details": dict(by_comparison),
        "secondary_reversals_in_synod_cycles": dict(secondary), "synod_cycle_examples": cycles[:100],
        "latitude_cycle_examples": latitude_findings[:100], "motion_review": motion_review,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("coarse", "fine", "aspects", "output", "report"):
        parser.add_argument("--" + name, type=Path, required=True)
    for name in ("coarse-sha256", "fine-sha256", "aspects-sha256"):
        parser.add_argument("--" + name, required=True)
    parser.add_argument("--reference-module", type=Path)
    parser.add_argument("--kernel", type=Path)
    parser.add_argument("--confirmation", type=Path)
    parser.add_argument("--confirmation-sha256")
    parser.add_argument("--refined", type=Path)
    parser.add_argument("--refined-sha256")
    args = parser.parse_args()
    if bool(args.confirmation) != bool(args.confirmation_sha256):
        parser.error("--confirmation and --confirmation-sha256 must be supplied together")
    if bool(args.refined) != bool(args.refined_sha256) or args.refined and not args.confirmation:
        parser.error("--refined requires its hash and the 45-minute confirmation scan")
    coarse = RawDataset.open(args.coarse, args.coarse_sha256, TICKS // 8)
    fine = RawDataset.open(args.fine, args.fine_sha256, TICKS // 16)
    scans = [coarse, fine]
    if args.confirmation:
        scans.append(RawDataset.open(args.confirmation, args.confirmation_sha256, TICKS // 32))
    if args.refined:
        scans.append(RawDataset.open(args.refined, args.refined_sha256, TICKS // 64))
    aspects = Dataset.open(args.aspects, args.aspects_sha256, allow_partial=True)
    if bool(args.reference_module) != bool(args.kernel):
        parser.error("--reference-module and --kernel must be supplied together")
    reference = args.reference_module.resolve() if args.reference_module else None
    kernel = args.kernel.resolve() if args.kernel else None
    report = assemble(scans, aspects, args.output, reference, kernel)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    write_json(args.report, report)
    print(f"{report['years']} years, {report['records']} events. Manifest SHA-256 {report['manifest_sha256']}")
    print(f"Families {report['families']}. Findings {report['findings']}.")
    return 2 if any(report["findings"].values()) else 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, TypeError, KeyError) as error:
        raise SystemExit(f"Event dataset assembly failed: {error}")
