# Common Public Attribution License Version 1.0 (CPAL-1.0).
# Original Developer: Cesare-ml (VirgoStars project).
# Copyright (c) 2026 Cesare-ml. All Rights Reserved.
# See LICENSE, Exhibits A/B and NOTICE. Distributed AS IS.
# Attribution: Powered by VirgoStars — https://www.virgostars.it/
"""Independent geocentric JPL Horizons replay of the VSE-TS01 Chiron holdouts."""
import argparse
from collections import defaultdict, Counter
import csv
import hashlib
import json
import math
from pathlib import Path
import subprocess
import time

SOURCE = "b75605f58acb22071b335a7a291d6607495d0687bc01523e72c0e546ab5eebe1"
SERVICE = "https://ssd.jpl.nasa.gov/api/horizons_file.api"
TARGET = {"Chiron":"2060;", "Sun":"10", "Moon":"301", "Mercury":"199", "Venus":"299",
          "Mars":"4", "Jupiter":"5", "Saturn":"6", "Uranus":"7", "Neptune":"8", "Pluto":"9"}
BARY = {"Mars", "Jupiter", "Saturn", "Uranus", "Neptune", "Pluto"}
DAY = 86400
NODES = {"true Node", "true Node Sud"}
TURNS = (2461516.1851444244, 2469007.303199768, 2469621.516714096)


def key(t):
    return f"{t:.8f}"


def dates(row):
    a, b = row["start_jd_tt"], row["end_jd_tt"]
    mid = (a+b)/2
    if row["family"] == "speed_peak":
        return [key(mid + s/DAY + i/2) for s in (-1800,0,1800) for i in range(-2,3)]
    seconds = 600 if row.get("body_b") in NODES else 120
    return [key(a-seconds/DAY), key(mid), key(b+seconds/DAY)]


def plan(rows):
    epochs = defaultdict(set)
    for row in rows.values():
        times = dates(row)
        epochs["Chiron"].update(times)
        partner = row.get("body_b")
        if row["family"] in ("latitude_synod_phase", "synod_phase"):
            partner = "Sun"
        if partner:
            epochs["Moon" if partner in NODES else partner].update(times)
    # Check first-turn ambiguity near both solar-disk passages and the later maximum.
    for t in TURNS:
        for i in range(-48,49):
            for name in ("Chiron","Sun"):
                epochs[name].add(key(t + i/96))
    return epochs


def payload(name, stamps, vectors=False):
    mode = ("TABLE_TYPE='VECTORS'\nVEC_TABLE='2'\nVEC_CORR='NONE'\nTIME_TYPE='TDB'\n"
            "REF_PLANE='FRAME'\nREF_SYSTEM='ICRF'\nOUT_UNITS='KM-S'" if vectors else
            "TABLE_TYPE='OBSERVER'\nQUANTITIES='20,31'\nTIME_TYPE='TT'\n"
            "CAL_FORMAT='JD'\nANG_FORMAT='DEG'\nAPPARENT='AIRLESS'\nEXTRA_PREC='YES'")
    lines = ["!$$SOF", "COMMAND='"+TARGET[name]+"'", "OBJ_DATA='YES'", "MAKE_EPHEM='YES'",
             "CENTER='500@399'", "CSV_FORMAT='YES'", "TLIST_TYPE='JD'", mode,
             "TLIST="+"\n".join("'"+t+"'" for t in stamps), "!$$EOF"]
    return ("\n".join(lines)+"\n").encode("ascii")


def parse(raw, name, stamps, vectors):
    envelope = json.loads(raw)
    if envelope.get("error"):
        raise ValueError(str(envelope["error"])[:240])
    if envelope.get("signature",{}).get("source") != "NASA/JPL Horizons API":
        raise ValueError("unrecognized response")
    header, data = envelope["result"].split("$$SOE")
    target = ("2060 Chiron (1977 UB)" if name=="Chiron" else
              f"{name}{' Barycenter' if name in BARY else ''} ({TARGET[name]})")
    required = ["Target body name: "+target, "Center body name: Earth (399)", "{source: DE441}"]
    if name == "Chiron":
        required += ["JPL#171", "2026-Jun-05", "6026 (1895-2026)"]
    required += ["JDTDB","ICRF","KM-S"] if vectors else ["JDTT","ObsEcLon","ObsEcLat"]
    required += ["Reference frame : ICRF","Output units    : KM-S"] if vectors else ["ObsEcLon,   ObsEcLat"]
    if not all(token in header for token in required):
        raise ValueError(f"{name} identity or conventions: {[s for s in required if s not in header]}")
    if data.count("$$EOE") != 1 or len(stamps) != len(set(stamps)):
        raise ValueError("unclosed response or duplicate epochs")
    records = csv.reader(data.split("$$EOE")[0].strip().splitlines())
    result = {}
    for stamp, record in zip(stamps, records, strict=True):
        if len(record) < (8 if vectors else 7):
            raise ValueError("short response row")
        if not math.isfinite(float(record[0])) or abs(float(record[0])-float(stamp)) > 1e-8:
            raise ValueError(f"wrong response epoch {record[0]} for {stamp}")
        values = tuple(float(record[i]) for i in (range(2,8) if vectors else (5,6,3)))
        if not all(map(math.isfinite, values)) or (not vectors and
                not (0 <= values[0] < 360 and abs(values[1]) <= 90 and values[2]>0)):
            raise ValueError("invalid observer values")
        result[stamp] = values
    return result


def read(directory, name, stamps, hashes, fetch=False, vectors=False):
    result = {}
    stamps = sorted(set(stamps))
    for pos in range(0,len(stamps),1500):
        batch = stamps[pos:pos+1500]
        body = payload(name,batch,vectors)
        tag = hashlib.sha256(body).hexdigest()
        filename = directory / f"{name}-{tag[:16]}.json"
        if not filename.exists() and fetch:
            print("request", name, "vectors" if vectors else "observer", len(batch), flush=True)
            out = subprocess.check_output(["curl","-fsS","--max-time","240","--retry","2",
                                           "-F","format=json","-F","input=@-;filename=epochs.txt",
                                           SERVICE],input=body)
            if len(out)>8*1024*1024:
                raise ValueError("oversized response")
            try:
                parse(out,name,batch,vectors)
            except Exception:
                (directory / "rejected.txt").write_bytes(out)
                raise
            filename.write_bytes(out)
            time.sleep(1)
        raw = filename.read_bytes()
        hashes[filename.name] = dict(input_sha256=tag,output_sha256=hashlib.sha256(raw).hexdigest(),
                                     epochs=len(batch))
        result.update(parse(raw,name,batch,vectors))
    return result


def source(path):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != SOURCE:
        raise ValueError("expected original Chiron generator output")
    rows = {i:r for i,r in enumerate(map(json.loads,raw.splitlines())) if r["reference_within_limits"] is False}
    if len(rows) != 1562:
        raise ValueError("holdout inventory")
    return rows


def acquire(rows, directory, fetch):
    import erfa
    from check_aspect_mvp_reference import tdb
    directory.mkdir(exist_ok=True)
    hashes = {}
    tables = {name:read(directory,name,epochs,hashes,fetch) for name,epochs in plan(rows).items()}
    lunar = {stamp for row in rows.values() if row.get("body_b") in NODES for stamp in dates(row)}
    retarded = {t:key(tdb(float(t),erfa) - tables["Moon"][t][2]*149597870.7/299792.458/DAY) for t in lunar}
    vectors = read(directory, "Moon", retarded.values(), hashes, fetch, True)
    tables["nodes"] = {t:vectors[e] for t,e in retarded.items()}
    return tables,hashes

def frame(t):
    """From nominal Horizons ecliptic of date to the catalog convention."""
    import erfa
    import numpy as np
    # Ecliptic coordinates of date use mean ecliptic plus nutation in longitude.
    d = float(t) - 2451545.
    args = (2451545., d)
    old = erfa.rz(-erfa.nut80(*args)[0], erfa.rx(erfa.obl80(*args),erfa.pmat76(*args)))
    new = erfa.rz(-erfa.nut00b(*args)[0], erfa.ecm06(*args))
    return new @ np.transpose(old)


def transform(t, values):
    import erfa
    lon,lat,_ = values
    v = erfa.s2c(math.radians(lon), math.radians(lat))
    return tuple(math.degrees(x) for x in erfa.c2s(frame(t) @ v))


def node(t, state):
    import erfa
    import numpy as np
    xyz, vel = np.split(np.asarray(state), 2)
    args = (2451545., float(t)-2451545.)
    h = erfa.ecm06(*args) @ np.cross(xyz,vel)
    if not math.hypot(*h[:2]):
        raise ValueError("degenerate node")
    return math.degrees(math.atan2(h[0],-h[1])+erfa.nut00b(*args)[0]) % 360


def delta(x):
    return (x+180.)%360.-180.


def peak(row, longitude):
    def derivative(xs):
        a,b,_,d,e = (delta(x-xs[2]) for x in xs)
        return (8*(d-b)-(e-a))/6, (16*(b+d)-(a+e))/3
    pairs = [derivative(longitude[i:i+5]) for i in (0,5,10)]
    speed = pairs[1][0]
    acc = [a for _,a in pairs]
    diff = abs(speed - row["speed_degrees_per_day"])
    ok = acc[0]>0>acc[-1] and speed>0 if row["direction"]=="direct" else acc[0]<0<acc[-1] and speed<0
    return dict(speed_error_deg_per_day=diff, acceleration_deg_per_day2=acc,
                within_limits=ok and diff<=0.0002)


def assess(row, tables, rotate=True):
    times = dates(row)
    name = row.get("body_b")
    family = row["family"]
    def coord(body,t):
        vals = tables[body][t]
        return transform(t,vals) if rotate else vals[:2]
    chiron = [coord("Chiron",t) for t in times]
    if family=="speed_peak":
        return peak(row,[x[0] for x in chiron])
    def error(t,c):
        if family=="ingress":
            sign = row["sign_index"] + int(row["motion_after"]=="retrograde")
            return delta(c[0] - sign*30)
        if family=="latitude_synod_phase":
            return c[1]-coord("Sun",t)[1]
        if family=="synod_phase":
            return delta(coord("Sun",t)[0]-c[0]-(180 if row["phase"]=="R3" else 0))
        if family!="aspect":
            raise ValueError("unexpected holdout")
        partner = (node(t,tables["nodes"][t]) + int(name=="true Node Sud")*180
                   if name in NODES else coord(name,t)[0])
        return delta(partner-c[0]-row["target_degrees"])
    left,mid,right = [3600*error(t,c) for t,c in zip(times,chiron,strict=True)]
    crosses = left*right < 0 and abs(right-left) < 180*3600
    if family=="ingress":
        crosses &= (right>left)==(row["motion_after"]=="direct")
    if family=="latitude_synod_phase":
        crosses &= (right>left)==(row["phase"]=="D1")
    return dict(residual_arcsec=[left,mid,right],crossing=crosses,
                within_limits=crosses and abs(mid)<=(5 if name in NODES else 1))


def diagnostics(tables):
    out=[]
    for jd in TURNS:
        stamps = [key(jd+i/96) for i in range(-48,49)]
        vals = [transform(t,tables["Chiron"][t])[1] for t in stamps]
        extrema = [dict(jd_tt=float(stamps[i]),kind="maximum" if vals[i]>vals[i+1] else "minimum")
                   for i in range(1,len(vals)-1) if (vals[i]-vals[i-1])*(vals[i+1]-vals[i])<0]
        out.append(dict(probe_jd_tt=jd, extrema=extrema, latitude_span_arcsec=(max(vals)-min(vals))*3600))
    return out


def evaluate(rows, tables, hashes):
    import erfa
    findings = []
    for index,row in rows.items():
        native = assess(row,tables,True)
        # A true node is derived directly in the target frame, so no mixed-frame comparison.
        direct = None if row.get("body_b") in NODES else assess(row,tables,False)["within_limits"]
        findings.append(dict(source_index=index, direct_iau76_80_within_limits=direct,**native))
    table_bytes = json.dumps(tables, allow_nan=False, sort_keys=True, separators=(",",":")).encode()
    report = dict(source_sha256=SOURCE, source="NASA/JPL Horizons", orbit="JPL#171",
                  canonical_table_sha256=hashlib.sha256(table_bytes).hexdigest(),
                  direct_frame_failures=sum(r["direct_iau76_80_within_limits"] is False for r in findings),
                  direct_frame_not_applicable=sum(r["direct_iau76_80_within_limits"] is None for r in findings),
                  time_scale="TT", erfa=erfa.__version__, responses=hashes, records=len(findings),
                  sensitivity=diagnostics(tables), failures=[r["source_index"] for r in findings if not r["within_limits"]],
                  passed_by_family=Counter(rows[r["source_index"]]["family"] for r in findings if r["within_limits"]),
                  max_midpoint_arcsec=max(abs(r["residual_arcsec"][1]) for r in findings if "residual_arcsec" in r),
                  accuracy_verified=False, coverage_certified=False, safe_to_import=False)
    return findings,report


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("original",type=Path)
    cli.add_argument("cache",type=Path)
    cli.add_argument("output",type=Path)
    cli.add_argument("report",type=Path)
    cli.add_argument("--fetch",action="store_true")
    args = cli.parse_args()
    rows = source(args.original)
    tables,hashes = acquire(rows,args.cache,args.fetch)
    findings,report = evaluate(rows,tables,hashes)
    content = "".join(json.dumps(r,sort_keys=True,allow_nan=False,separators=(",",":"))+"\n" for r in findings)
    report["findings_sha256"] = hashlib.sha256(content.encode()).hexdigest()
    args.output.write_bytes(content.encode())
    args.report.write_bytes((json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n").encode())
    print(report["passed_by_family"],"failed",len(report["failures"]),"maximum",report["max_midpoint_arcsec"])
    print(report["sensitivity"])
    if report["failures"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
