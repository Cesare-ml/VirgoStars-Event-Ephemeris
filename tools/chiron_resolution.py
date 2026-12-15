# Common Public Attribution License Version 1.0 (CPAL-1.0).
# Original Developer: Cesare-ml (VirgoStars project). Copyright (c) 2026 Cesare-ml.
# See LICENSE, Exhibits A/B and NOTICE. AS IS. Powered by VirgoStars.
"""Offline reconciliation of all 1.3.0 Swiss Chiron holdouts, using local providers."""
import argparse
import collections
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

import erfa
import numpy as np

HERE = Path(__file__).resolve().parent
CORE_HASH = "0d3bd7c5c4e279c5e9410c09aa811dc2204a85c641449a836574fe1f892f7e52"
AU_KM = 149597870.7


def canonical(obj):
    return json.dumps(obj, sort_keys=True, allow_nan=False, separators=(",", ":")) + "\n"


def formatted(obj):
    return (json.dumps(obj, sort_keys=True, allow_nan=False, indent=2) + "\n").encode()


def probe(args, latitude=False):
    if erfa.__version__ != "2.0.1.5":
        raise RuntimeError("expected pyerfa 2.0.1.5")
    times = np.arange(2415017.5, 2488073, 0.25)
    offsets = erfa.dtdb(2451545, times - 2451545, 0, 0, 0, 0).astype("<f8")
    cmd = ["node", HERE / "chiron_resolution.cjs", args.source, args.engine.resolve(),
           args.kernel.resolve(), args.spk.resolve(), args.swiss.resolve()]
    if latitude:
        cmd.append("--latitude")
    return json.loads(subprocess.check_output(cmd, input=offsets.tobytes()))


def raw_states(args, data):
    if hashlib.sha256(args.core.read_bytes()).hexdigest() != CORE_HASH:
        raise RuntimeError("unexpected external Rust core")
    payload = "".join(f"{r['geometric']['tdb']} {r['geometric']['emitted']}\n" for r in data)
    with tempfile.TemporaryDirectory() as temp:
        probe_path = Path(temp) / "chiron_resolution_state.exe"
        subprocess.run(["rustc", "--edition=2021", "-O", "-L", "dependency=" + str(args.core.parent),
                        "--extern", "virgostars_ephemeris_core=" + str(args.core),
                        HERE / "chiron_resolution_state.rs", "-o", probe_path], check=True)
        result = subprocess.check_output([probe_path, args.kernel, args.spk], input=payload.encode())
    vectors = np.array([json.loads(line) for line in result.splitlines()])
    if vectors.shape != (len(data), 2, 3) or not np.isfinite(vectors).all():
        raise ValueError("unexpected geometric state shape or missing epoch")
    return vectors


def spherical(v):
    x, y, z = np.moveaxis(v, -1, 0)
    return np.column_stack((np.arctan2(y, x), np.arctan2(z, np.hypot(x, y))))


def reconcile(data, vectors):
    # Rotate both heliocentric positions with exactly the same Earth, Sun,
    # emission epoch and ecliptic matrix. This is a geometric perturbation
    # diagnostic, not a second application of aberration or solar deflection.
    times = np.array([r["result"]["original_jd_tt"] for r in data])
    rotation = erfa.ecm06(2451545, times - 2451545)
    origin, spk = vectors[:, 0], vectors[:, 1]
    swiss = np.array([r["geometric"]["swiss"] for r in data]) * AU_KM
    rotate = lambda vector: np.einsum("ijk,ik->ij", rotation, vector + origin)
    diff = spherical(rotate(swiss)) - spherical(rotate(spk))
    shift = np.rad2deg(np.arctan2(np.sin(diff), np.cos(diff))) * 3600
    distance = np.linalg.norm(swiss - spk, axis=1)
    for i, record in enumerate(data):
        row = record["result"]
        k = int(row["family"] == "latitude_synod_phase")
        row["orbit_projection_arcsec"] = float(shift[i, k])
        row["orbit_separation_km"] = float(distance[i])
        row["remaining_arcsec"] = row["chiron_delta_arcsec"] - row["orbit_projection_arcsec"]
        if not (row["start_jd_tt"] <= row["refined_jd_tt"] <= row["end_jd_tt"] and
                row["primary_within_limits"] and not row["swiss_within_limits"]):
            raise ValueError("primary or original reference outcome changed")
        row["decision"] = "retain_primary_model"
        if row["swiss_de441_within_limits"]:
            row["diagnosis"] = "swiss_kernel_sensitive"
        elif row["family"] == "speed_peak":
            row["diagnosis"] = "acceleration_model_sensitive"
        elif row["hybrid_within_limits"]:
            row["diagnosis"] = "chiron_state_sensitive"
        else:
            row["diagnosis"] = "unattributed"
        yield row


def summary(rows, payload, data):
    def distribution(field):
        values = np.abs([r[field] for r in rows])
        return {"max": float(values.max()), "median": float(np.median(values)),
                "rms": float(np.sqrt(np.mean(values ** 2)))}
    return {
        "source_sha256": data["hashes"][0],
        "rows_sha256": hashlib.sha256(payload).hexdigest(),
        "core_sha256": CORE_HASH, "input_sha256": dict(zip(
            ["catalog", "de441", "chiron_spk", "engine_native", "engine_js", "swiss_native",
             "seas_18", "semo_18", "sepl_18"], data["hashes"], strict=True)),
        "rows": len(rows),
        "families": collections.Counter(r["family"] for r in rows),
        "diagnosis": collections.Counter(r["diagnosis"] for r in rows),
        "within_limits": {m: sum(r[m + "_within_limits"] for r in rows)
                          for m in ("primary", "swiss", "swiss_de441", "hybrid")},
        "absolute_offsets": {k: distribution(k) for k in (
            "swiss_delta_seconds", "swiss_de441_delta_seconds", "hybrid_delta_seconds",
            "chiron_delta_arcsec", "orbit_projection_arcsec", "orbit_separation_km", "remaining_arcsec")},
        "angular_rows_no_swiss_crossing": sum(r.get("swiss_crossing") is False for r in rows),
        "deflection_sensitivity": data["controls"],
        "accuracy_verified": False, "coverage_certified": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "engine", "kernel", "spk", "swiss", "core", "out"):
        parser.add_argument("--" + name, type=Path, required=True)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--only-latitude", action="store_true")
    mode.add_argument("--only-holdouts", action="store_true")
    args = parser.parse_args()
    args.out.mkdir(exist_ok=True)
    outputs = {}
    if not args.only_latitude:
        data = probe(args)
        rows = list(reconcile(data["data"], raw_states(args, data["data"])))
        payload = "".join(map(canonical, rows)).encode()
        outputs["chiron.jsonl"] = payload
        outputs["chiron-resolution.json"] = formatted(summary(rows, payload, data))
    if not args.only_holdouts:
        outputs["latitude.json"] = formatted(probe(args, True))
    for name in outputs:
        if (args.out / name).exists():
            raise FileExistsError(args.out / name)
    for name, payload in outputs.items():
        with (args.out / name).open("xb") as f:
            f.write(payload)


if __name__ == "__main__":
    main()
