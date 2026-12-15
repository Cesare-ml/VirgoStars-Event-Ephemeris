# Common Public Attribution License Version 1.0 (CPAL-1.0).
# Original Developer: Cesare-ml (VirgoStars project).
# Copyright (c) 2026 Cesare-ml. All Rights Reserved.
# See LICENSE, Exhibits A/B and NOTICE. Distributed AS IS.
# Attribution: Powered by VirgoStars — https://www.virgostars.it/
"""Reconcile the exact VSE-TS01 1.3.0 inventory. Retain the original Swiss screen."""
import argparse
from collections import Counter
import csv
import gzip
import hashlib
import io
import json
from pathlib import Path

from build_tt_supplement import EXPECTED, SOURCES

BASE = "afe15b5ec76166db4d2cc489f966526bf8e4925155d7341d962ea5ff2d1aba60"
PINS = {
    "chiron.jsonl": "f21c5eb07f50c209e911b4a842032524a8734ba6c63b6f106ec820dfbb05ac3a",
    "latitude.json": "a069c390ccad986f41e92509d261d10d1fe1d08937b2a66b6459b88cf1ddaae4",
    "horizons.jsonl": "5269d9e30843ebfed64652db7a9d840cdec620d94641e828911f41fedbd90c66",
    "eclipses.jsonl": "ff3dd5a53f74ad49a3c5ff586b12a4e05a51fdbe8d9147077c4274d6aa20c73c",
}
FIELDS = ("source", "source_index", "family", "body_b", "target_degrees", "phase", "start_jd_tt",
          "end_jd_tt", "method", "diagnosis", "original_kind", "kind", "reference_within_limits",
          "swiss_jd_tt", "swiss_delta_seconds", "original_swiss_failure_reasons", "swiss_failure_reasons", "midpoint_arcsec",
          "speed_error_deg_per_day", "maximum_error_seconds", "max_contact_error_seconds")
NAME = "vs-event-ephemeris-tt-supplement-1.4.0.jsonl.gz"


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(payload):
    return hashlib.sha256(payload).hexdigest()


def exact(path, sha):
    raw = path.read_bytes()
    require(digest(raw)==sha, "unpinned input: "+path.name)
    return raw


def canonical(obj):
    return (json.dumps(obj, sort_keys=True, separators=(",",":"), allow_nan=False)+"\n").encode()


def indexed(path, expected):
    records = {}
    for line in exact(path, PINS[path.name]).splitlines():
        r = json.loads(line)
        i = r["source_index"]
        require(type(i) is int and i in expected and i not in records, "foreign or duplicate index")
        records[i] = r
    require(records.keys() == expected, "incomplete comparison")
    return records


def chiron_check(row, comparison, obs):
    require(comparison["decision"]=="retain_primary_model" and comparison["family"]==row["family"]
            and comparison["start_jd_tt"]==row["start_jd_tt"] and comparison["end_jd_tt"]==row["end_jd_tt"]
            and comparison["primary_within_limits"] is True and comparison["swiss_within_limits"] is False
            and comparison["hybrid_within_limits"] is True and obs["within_limits"] is True, "Chiron control")
    require(row["start_jd_tt"] <= comparison["refined_jd_tt"] <= row["end_jd_tt"], "refined bracket")
    data = {"method":"horizons_171", "diagnosis":comparison["diagnosis"],
            "swiss_jd_tt":comparison["swiss_jd_tt"], "swiss_delta_seconds":comparison["swiss_delta_seconds"]}
    if row["family"]=="speed_peak":
        left,_,right = obs["acceleration_deg_per_day2"]
        direction = 1 if row["direction"]=="direct" else -1
        require(left*direction>0>right*direction and 0<=obs["speed_error_deg_per_day"]<=0.0002,
                "Horizon peak")
        data["speed_error_deg_per_day"] = obs["speed_error_deg_per_day"]
    else:
        left,mid,right = obs["residual_arcsec"]
        require(left*right<0 and abs(left-right)<180*3600 and obs["crossing"] is True
                and abs(mid)<=(5 if row.get("body_b") in ("true Node","true Node Sud") else 1),
                "Horizons comparison")
        if row["family"]=="ingress":
            require((left<right)==(row["motion_after"]=="direct"),"ingress sense")
        if row["family"]=="latitude_synod_phase":
            require((left<right)==(row["phase"]=="D1"),"latitude sense")
        data["midpoint_arcsec"] = mid
    return data


def apply_eclipse(old, proof):
    solar = old["family"]=="solar_eclipse"
    require(old["family"]==proof["family"] and proof["original_kind"]==old["kind"]
            and proof["original_reference_within_limits"] is old["reference_within_limits"]
            and proof["decision"] in ("corrected","confirmed"), "wrong eclipse identity")
    new = old.copy()
    if solar:
        patch = proof["replacement"]
        require(set(patch)=={"kind","contacts_jd_tt","reference_within_limits"}, "unauthorized change")
        new.update(patch)
    require(new["kind"]==proof["kind"] and proof["kind_matches"] is True
            and proof["contact_keys_match"] is True and proof["central_matches"] is True
            and type(new["reference_within_limits"]) is bool
            and new["reference_within_limits"] is proof["reference_within_limits"], "eclipse attributes")
    contacts = new["contacts_jd_tt"]
    required = ["partial"] if solar else ["penumbral"]
    if solar:
        if new["kind"] != "partial":
            required.append("umbral")
        if new["central"]:
            required.append("central")
    else:
        if new["kind"]!="penumbral":
            required.append("partial")
        if new["kind"]=="total":
            required.append("total")
    require(set(contacts)=={p+"_"+end for p in required for end in ("begin","end")}, "phase set")
    lo, hi = new["start_jd_tt"]-1, new["start_jd_tt"]+1
    for p in required:
        a, b = contacts[p+"_begin"],contacts[p+"_end"]
        require(lo-2e-9<=a<=new["start_jd_tt"]<=b<=hi+2e-9 and a<b, "contact order")
        lo,hi = a,b
    errors = proof["contact_error_seconds"]
    require(errors.keys()==contacts.keys() and all(0<=v<=180 for v in errors.values())
            and max(errors.values())==proof["max_contact_error_seconds"]
            and 0<=proof["maximum_error_seconds"]<=30,"eclipse threshold")
    meta = {"method":"de441_shadow", "original_kind":old["kind"],
            "maximum_error_seconds":proof["maximum_error_seconds"],
            "max_contact_error_seconds":proof["max_contact_error_seconds"]}
    if proof.get("original_swiss_failure_reasons"):
        meta["original_swiss_failure_reasons"] = proof["original_swiss_failure_reasons"]
    if proof.get("swiss_failure_reasons"):
        meta["swiss_failure_reasons"]=proof["swiss_failure_reasons"]
    if proof.get("nasa_kind_matches") is not None:
        meta["nasa_kind_matches"]=proof["nasa_kind_matches"]
    return new,meta


def annotated(generated, results, original):
    def load(name):
        return list(map(json.loads,exact(generated/name,SOURCES[name]).splitlines()))
    chiron,eclipses = load("chiron.jsonl"),load("eclipses.jsonl")
    combined = sorted(chiron+eclipses,key=lambda r:(r["start_jd_tt"],r["family"],r.get("body_b","")))
    raw = gzip.decompress(exact(original,BASE)).splitlines()
    require(len(raw)==len(combined)+1 and all(json.loads(a)==b for a,b in zip(raw[1:],combined,strict=True)),
            "source differs from the original release")
    flagged = {i for i,r in enumerate(chiron) if r["reference_within_limits"] is False}
    primary = indexed(results/"chiron.jsonl", flagged)
    observer = indexed(results/"horizons.jsonl", flagged)
    turns = json.loads(exact(results/"latitude.json",PINS["latitude.json"]))["turns"]
    sensitive = {r["source_index"]:r for r in turns if r["primary"]["separation_deg"]<0.27}
    require(set(sensitive)=={23521,27594},"unexpected solar-disk controls")
    rows = []
    for i,old in enumerate(chiron):
        method = chiron_check(old,primary[i],observer[i]) if i in flagged else {"method":"swiss"}
        if i in sensitive:
            turn=sensitive[i]
            require(turn["original"]==old and old["family"]=="latitude_synod_phase","latitude identity")
            method["solar_disk_sensitive"]=True
            method["fine_grid_rate_jd_tt"]=turn["primary"]["reported_rate_root_jd_tt"]
            method["fine_grid_position_extremum"]=turn["primary"]["position_extremum"]
        rows.append(dict(old, source_index=i, original_reference_within_limits=old["reference_within_limits"],
                         reconciliation=method))
    proofs = indexed(results/"eclipses.jsonl",set(range(len(eclipses))))
    for i,old in enumerate(eclipses):
        new,method = apply_eclipse(old,proofs[i])
        rows.append(dict(new, source_index=i, original_reference_within_limits=old["reference_within_limits"],
                         reconciliation=method))
    rows.sort(key=lambda r:(r["start_jd_tt"],r["family"],r.get("body_b","")))
    require(Counter(r["family"] for r in rows)==EXPECTED, "family inventory")
    return rows


def write_ledger(rows):
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream,fieldnames=FIELDS,lineterminator="\n",extrasaction="ignore")
    writer.writeheader()
    for r in rows:
        rec = r["reconciliation"]
        source = "chiron" if r["body"]=="Chiron" else "eclipses"
        writer.writerow({**r,**rec,"source":source,
                         "original_swiss_failure_reasons":"|".join(rec.get("original_swiss_failure_reasons",[])),
                         "swiss_failure_reasons":"|".join(rec.get("swiss_failure_reasons",[]))})
    return stream.getvalue().encode()


def build(generated, results, original, output):
    rows = annotated(generated,results,original)
    failures = [r for r in rows if not r["original_reference_within_limits"]]
    require(len(failures)==1765 and sum(r["body"]=="Chiron" for r in failures)==1562, "holdout count")
    ledger = write_ledger(failures)
    changes = [r for r in rows if r.get("kind")!=r["reconciliation"].get("original_kind")]
    require(len(changes)==11, "unexpected reclassifications")
    info = dict(format="VSE-TS01", time_scale="TT", records=len(rows),
                accuracy_verified=False, coverage_certified=False, safe_to_import=False,
                license="CC-BY-4.0", attribution="VirgoStars https://www.virgostars.it/",
                source_sha256=SOURCES, years_inclusive={"Chiron":[1900,2099], "eclipses":[-5000,5000]},
                families=EXPECTED, within_swiss_limits=Counter(r["family"] for r in rows if r["reference_within_limits"]),
                revision="1.4.0", original_sha256=BASE, comparison_sha256=PINS,
                original_holdouts=len(failures), holdouts_sha256=digest(ledger),
                reclassifications=len(changes), checks=Counter(r["reconciliation"]["method"] for r in rows))
    output.mkdir(exist_ok=True)
    asset = output/NAME
    with asset.open("xb") as file, gzip.GzipFile(filename="",mode="wb",fileobj=file,mtime=0,compresslevel=9) as f:
        f.write(canonical(info))
        for row in rows:
            f.write(canonical(row))
    (output/"reconciled-1765.csv").write_bytes(ledger)
    (output/"solar-reclassifications.csv").write_bytes(write_ledger(changes))
    info["supplement_sha256"]=digest(asset.read_bytes())
    (output/"tt-supplement-1.4.0.json").write_bytes((json.dumps(info,indent=2,sort_keys=True)+"\n").encode())
    return info


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("generated","results","original","output"):
        cli.add_argument(name, type=Path)
    print(json.dumps(build(**vars(cli.parse_args())),indent=2))
