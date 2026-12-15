# Common Public Attribution License Version 1.0 (CPAL-1.0).
# Original Developer: Cesare-ml (VirgoStars project).
# Copyright (c) 2026 Cesare-ml. All Rights Reserved.
# See LICENSE, Exhibits A/B and NOTICE. Distributed AS IS.
# Attribution: Powered by VirgoStars — https://www.virgostars.it/
"""Reconcile eclipse rows with direct TT positions, preserving the original comparisons."""

import argparse
from bisect import bisect_left
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
from hashlib import file_digest, sha256
import json
import math
import os
from pathlib import Path
import subprocess
import tempfile

import eclipse_nasa as nasa
import generate_eclipses as original

TOOLS = Path(__file__).resolve().parent
RECEIPT = json.loads((TOOLS.parent / "docs/evidence/eclipse-global-tt-v1.json").read_bytes())
DAY = 86400
SOLAR = "solar_eclipse"
LUNAR = "lunar_eclipse"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def nearest(times, jd):
    i = bisect_left(times, jd - 1)
    return i if i < len(times) and times[i] <= jd + 1 else None


def catalogs(rows, swiss, directory):
    """Match external inventories separately, keeping all reference-only events."""
    references = {}
    nasa_tags = {}
    probes = []
    for family, code in ((SOLAR, "SE"), (LUNAR, "LE")):
        table, digest = nasa.samples(directory, code)
        require(digest == RECEIPT["nasa"][family]["pages_digest"], "different NASA tables")
        other = [r for r in swiss if r["family"] == family]
        dates = [r["start_jd_tt"] for r in other]
        maxima = [t for t, _ in table]
        ours = []
        for i, row in enumerate(rows):
            if row["family"] != family:
                continue
            t = row["start_jd_tt"]
            ours.append(t)
            j = nearest(dates, t)
            if j is not None:
                references[i] = other[j]
            k = nearest(maxima, t)
            if k is not None:
                nasa_tags[i] = table[k][1]
        for name, times in (("swiss", dates), ("nasa", maxima)):
            probes.extend((name, family, t) for t in times if nearest(ours, t) is None)
    return references, nasa_tags, probes


def residuals(row, reference):
    """Same inclusive limits as the 1.3.0 release."""
    if reference is None:
        return ["absent"], None, {}
    a, b = row["contacts_jd_tt"], reference["contacts_jd_tt"]
    peak = abs(row["start_jd_tt"] - reference["start_jd_tt"]) * DAY
    differences = {k: abs(a[k] - b[k]) * DAY for k in a if k in b}
    require(all(math.isfinite(x) for x in [peak, *differences.values()]), "non-finite time")
    checks = {
        "kind": row["kind"] == reference["kind"],
        "central": row.get("central") == reference.get("central"),
        "contacts": a.keys() == b.keys(),
        "maximum_over_30_seconds": peak <= 30,
        "contact_over_180_seconds": max(differences.values(), default=0) <= 180,
    }
    return [k for k, passed in checks.items() if not passed], peak, differences


def adjudicate(i, old, updated, control, swiss, nasa_kind):
    solar = old["family"] == SOLAR
    require(all(old[k] == updated[k] for k in ("family", "body", "start_jd_tt", "end_jd_tt"))
            and old.get("central") == updated.get("central"), "change outside correction scope")
    direct = dict(kind=control["kind"], start_jd_tt=control["maximum"],
                  contacts_jd_tt=control["contacts"])
    if solar:
        direct["central"] = control["central"]
    failures, peak, deltas = residuals(updated, direct)
    before, _, previous = residuals(old, direct)
    base, _, _ = residuals(old, swiss)
    after, _, _ = residuals(updated, swiss)
    require(bool(base) != old["reference_within_limits"], "original search status changed")
    require(bool(after) != updated["reference_within_limits"], "new search status inconsistent")
    require(deltas and not failures, f"unresolved direct comparison at {i}: {failures}")
    for key, value in control["contacts"].items():
        require((value < control["maximum"] if key.endswith("_begin") else value > control["maximum"]),
                "contact fails to enclose independent maximum")
    evidence = dict(
        source_index=i, family=old["family"], decision="corrected" if solar else "confirmed",
        method="de441_direct_shadow_v1", original_kind=old["kind"], kind=updated["kind"],
        original_reference_within_limits=old["reference_within_limits"],
        reference_within_limits=updated["reference_within_limits"],
        original_swiss_failure_reasons=base, swiss_failure_reasons=after,
        nasa_kind_matches=None if nasa_kind is None else nasa_kind == updated["kind"],
        original_direct_failure_reasons=before, original_max_contact_error_seconds=max(previous.values()),
        kind_matches="kind" not in failures, central_matches="central" not in failures,
        contact_keys_match="contacts" not in failures, maximum_error_seconds=peak,
        max_contact_error_seconds=max(deltas.values()), contact_error_seconds=deltas,
        phase_margin_km=control["margins"])
    if solar:
        evidence["central"] = updated["central"]
        evidence["replacement"] = {k: updated[k] for k in
                                   ("kind", "contacts_jd_tt", "reference_within_limits")}
        if updated["kind"] != old["kind"] and updated["central"]:
            evidence["apex_km"] = control["classification"]
    else:
        evidence["magnitude_error"] = {
            k: abs(control[k] - old[k]) for k in ("umbral_magnitude", "penumbral_magnitude")}
    return evidence


def summarize(rows, revised, ledger, swiss, directory, probes, data):
    changes = []
    direct = {}
    for family in (SOLAR, LUNAR):
        group = [r for r in ledger if r["family"] == family]
        contact = [v for r in group for v in r["contact_error_seconds"].values()]
        direct[family] = dict(
            records=len(group), confirmed_under_limits=len(group),
            original_direct_disagreements=sum(bool(r["original_direct_failure_reasons"]) for r in group),
            maximum_seconds=original.summary([r["maximum_error_seconds"] for r in group]),
            contact_seconds=original.summary(contact),
            smallest_abs_phase_margin_km=min(abs(v) for r in group for v in r["phase_margin_km"].values()),
            magnitude_abs_error=None if family == SOLAR else original.summary(
                [v for r in group for v in r["magnitude_error"].values()]))
    shifts = {}
    for phase in ("partial", "umbral", "central"):
        differences = [abs(t - old["contacts_jd_tt"][k]) * DAY
                       for old, new in zip(rows, revised) if old["family"] == SOLAR
                       for k, t in new["contacts_jd_tt"].items()
                       if k.startswith(phase) and k in old["contacts_jd_tt"]]
        shifts[phase] = dict(seconds=original.summary(differences),
                             over_1_second=sum(v > 1 for v in differences),
                             over_30_seconds=sum(v > 30 for v in differences))
    for r in ledger:
        if r["original_kind"] != r["kind"]:
            changes.append({k: r[k] for k in ("source_index", "original_kind", "kind",
                                             "nasa_kind_matches", "reference_within_limits")})
    transitions = Counter(f"{str(r['original_reference_within_limits']).lower()}_to_"
                          f"{str(r['reference_within_limits']).lower()}" for r in ledger)
    return dict(
        profile="eclipse_resolution_v1", time_scale="TT", source_sha256=RECEIPT["jsonl_sha256"],
        ledger_sha256=sha256(data).hexdigest(), kernel_sha256=original.KERNEL_SHA,
        ephemeris_core_git_tree=original.CORE_TREE, swiss=RECEIPT["swiss"],
        limits=RECEIPT["limits"], original_records=len(rows), retained_records=len(revised),
        original_flagged=sum(not x["reference_within_limits"] for x in rows),
        original_flagged_resolved=sum(not x["original_reference_within_limits"] for x in ledger),
        replacement_records=sum("replacement" in x for x in ledger),
        contact_shifts=shifts, additional_contacts=sum(len(b["contacts_jd_tt"])-len(a["contacts_jd_tt"])
                                                      for a, b in zip(rows, revised)),
        kind_changes=changes, direct_solution=direct, search_flag_transitions=dict(sorted(transitions.items())),
        swiss_comparison=original.compare(revised, swiss),
        nasa=nasa.compare_nasa(revised, swiss, directory), reference_only=probes,
        scope="Direct geometry at listed TT eclipses, same DE441 kernel",
        inventory_certified=False, absolute_accuracy_certified=False)


def direct_solution(inputs, args):
    def calculate(queries):
        reply = subprocess.check_output(
            ["node", TOOLS/"eclipse_resolution.cjs", args.backend, args.kernel],
            input=json.dumps(queries).encode())
        results = json.loads(reply)
        require(len(results) == len(queries), "missing direct solutions")
        return results
    step = (len(inputs) + args.jobs - 1) // args.jobs
    batches = [inputs[i:i+step] for i in range(0, len(inputs), step)]
    with ThreadPoolExecutor(args.jobs) as pool:
        return [r for batch in pool.map(calculate, batches) for r in batch]


def solar_replacements(rows, exe, args):
    inputs = "".join(f"{i},{r['start_jd_tt']}\n" for i, r in enumerate(rows) if r["family"] == SOLAR)
    result = subprocess.check_output([exe, args.kernel, str(args.jobs)], input=inputs, text=True)
    by_index = {}
    for fields in csv.reader(result.splitlines()):
        i = int(fields.pop(0))
        require(i not in by_index and 0 <= i < len(rows) and rows[i]["family"] == SOLAR,
                "unexpected solar index")
        by_index[i] = original.event(fields)
    return [by_index[i] if r["family"] == SOLAR else r.copy() for i, r in enumerate(rows)]


def check_extras(extras, exe, args):
    inputs = "".join(f"{int(family == SOLAR)},{t}\n" for _, family, t in extras)
    first = subprocess.check_output([exe, args.kernel, "1", "probe"], input=inputs, text=True)
    direct = direct_solution([(t, family == SOLAR) for _, family, t in extras], args)
    report = []
    for (name, family, t), result, margin in zip(extras, direct, first.splitlines(), strict=True):
        phase = "partial" if family == SOLAR else "penumbral"
        other = result["margins"][phase]
        require(result["kind"] == "none" and float(margin) < 0 and other < 0,
                "new possible eclipse requires investigation")
        report.append(dict(source=name, family=family, near_jd_tt=round(t),
                           first_party_margin_km=float(margin), direct_margin_km=other))
    return report


def build_executable(args, root):
    source = "crates/ephemeris-core/src"
    def git(*command):
        return subprocess.check_output(["git", "-C", args.engine, *command], text=True).strip()
    require(git("rev-parse", "HEAD:" + source) == original.CORE_TREE and
            not git("status", "--porcelain", "--", source), "unverified provider")
    lib = root/"libvirgostars_ephemeris_core.rlib"
    exe = root/("resolve.exe" if os.name == "nt" else "resolve")
    flags = ["rustc", "--edition", "2021", "-C", "opt-level=3"]
    subprocess.run([*flags, "--crate-name", "virgostars_ephemeris_core", "--crate-type",
                    "rlib", "-C", "codegen-units=8", "-o", lib,
                    args.engine/source/"lib.rs"], check=True)
    subprocess.run([*flags, "--extern", f"virgostars_ephemeris_core={lib}",
                    TOOLS/"eclipse_resolution.rs", "-o", exe], check=True)
    return exe


def reconcile(rows, revised, controls, swiss, directory, extras):
    refs, tags, _ = catalogs(rows, swiss, directory)
    require(original.compare(rows, swiss) == RECEIPT["swiss_comparison"], "wrong original search")
    original.compare(revised, swiss, annotate=True)
    ledger = [adjudicate(i, a, b, d, refs.get(i), tags.get(i))
              for i, (a, b, d) in enumerate(zip(rows, revised, controls, strict=True))]
    data = original.encode(ledger)
    return data, summarize(rows, revised, ledger, swiss, directory, extras, data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "engine", "kernel", "backend", "nasa", "output", "report"):
        parser.add_argument("--"+name, type=Path, required=True)
    parser.add_argument("--jobs", type=int, default=8, choices=range(1, 65))
    args = parser.parse_args()
    require(not args.output.resolve().is_relative_to(TOOLS.parent) and
            not args.output.exists() and not args.report.exists(), "choose fresh destinations")
    data = args.source.read_bytes()
    require(sha256(data).hexdigest() == RECEIPT["jsonl_sha256"], "wrong original eclipse archive")
    rows = list(map(json.loads, data.splitlines()))
    args.kernel = args.kernel.resolve()
    with args.kernel.open("rb") as file:
        require(args.kernel.name == "de441.eph" and file_digest(file, "sha256").hexdigest()
                == original.KERNEL_SHA, "wrong classic DE441 file")
    reference = json.loads(subprocess.check_output(
        ["node", TOOLS/"eclipse_reference.cjs", args.backend, args.kernel]))
    swiss = reference.pop("events")
    require(reference == RECEIPT["swiss"], "unverified comparison software")
    _, _, missing = catalogs(rows, swiss, args.nasa)
    with tempfile.TemporaryDirectory() as work:
        exe = build_executable(args, Path(work))
        revised = solar_replacements(rows, exe, args)
        extras = check_extras(missing, exe, args)
    controls = direct_solution([(r["start_jd_tt"], r["family"] == SOLAR) for r in rows], args)
    ledger, report = reconcile(rows, revised, controls, swiss, args.nasa, extras)
    with args.output.open("xb") as file:
        file.write(ledger)
    with args.report.open("xb") as file:
        file.write((json.dumps(report, indent=2, allow_nan=False)+"\n").encode())
    print(report["ledger_sha256"])


if __name__ == "__main__":
    main()
