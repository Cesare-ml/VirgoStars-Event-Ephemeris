#!/usr/bin/env python3
# SPDX-License-Identifier: CPAL-1.0
# Copyright (c) 2026 Cesare-ml. Powered by VirgoStars; see LICENSE and NOTICE.
"""Cross-check a preselected TT sample with the independent planetary implementation."""

import argparse
import hashlib
import json
import math
from pathlib import Path
import subprocess

from audit_compact_overlaps import parsed, pinned
from verify_aspect_mvp_dataset import BODIES, STATUS, TARGETS, january1, new_json

J2000 = 2451545.0
SECONDS = 86400
GM = (398600.435507 + 4902.800118) * SECONDS ** 2  # DE440/441 Earth+Moon, km³/day².
# Numerical agreement screens chosen before running the reference sample.
LIMITS = {"physical": (1.0, 120), "lunar_point": (5.0, 600)}
LUNAR_FRAME = "Vondrak equator and direct obliquity of date with IAU 2006/2000A nutation"
DIRECT_OBLIQUITY_FRAME = "Vondrak equator and separately fitted Vondrak obliquity of date"
POLE_FIT_FRAME = "Vondrak fitted equator and ecliptic poles of date"
# Vondrak, Capitaine & Wallace (2011), Eq. 10 and Table 3.
# Period in Julian centuries, cosine and sine amplitudes in arcseconds.
OBLIQUITY_TERMS = (
    (409.90, 753.872780, -1704.720302),
    (396.15, -247.805823, -862.308358),
    (537.22, 379.471484, 447.832178),
    (402.90, -53.880558, -889.571909),
    (417.15, -90.109153, 190.402846),
    (288.92, -353.600190, -56.564991),
    (4043.00, -63.115353, -296.222622),
    (306.00, -28.248187, -75.859952),
    (277.00, 17.703387, 67.473503),
    (203.00, 38.911307, 3.014055),
)


def direct_obliquity(jd):
    """Return the separately fitted epsilon_A in radians."""
    t = (jd - J2000) / 36525.0
    secular = 84028.206305 + 0.3624445 * t - 0.000040397 * t**2 - 0.000000110 * t**3
    periodic = math.fsum(c * math.cos(math.tau * t / period) + s * math.sin(math.tau * t / period)
                         for period, c, s in OBLIQUITY_TERMS)
    return math.radians((secular + periodic) / 3600)


def lunar_reference_axes(jd, erfa, np):
    # The independent epsilon_A series and the angle between the two fitted
    # poles are different conventions. A small pole tilt is amplified by the
    # low inclination when finding the intersection with the lunar plane.
    eps = direct_obliquity(jd)
    sine, cosine = math.sin(eps), math.cos(eps)
    to_ecliptic = np.array(((1, 0, 0), (0, cosine, sine), (0, -sine, cosine)))
    return to_ecliptic @ erfa.ltpb(erfa.epj(J2000, jd - J2000))


def tdb(jd, erfa):
    offset = jd - J2000
    return jd + float(erfa.dtdb(J2000, offset, 0.0, 0.0, 0.0, 0.0)) / SECONDS


def lunar_points(jd, state, erfa, np):
    # Rotate the inertial state into the ecliptic at reception. Rotation
    # derivatives would contaminate the osculating plane.
    axes = lunar_reference_axes(jd, erfa, np)
    position, velocity = [axes @ np.asarray(vector, dtype=float) for vector in state]
    momentum = np.cross(position, velocity)
    eccentricity = np.cross(velocity, momentum) / GM - position / np.linalg.norm(position)
    dpsi, _ = erfa.nut06a(J2000, jd - J2000)
    node = math.degrees(math.atan2(momentum[0], -momentum[1]) + dpsi) % 360
    apogee = math.degrees(math.atan2(-eccentricity[1], -eccentricity[0]) + dpsi) % 360
    if not math.hypot(*momentum[:2]) or not math.hypot(*eccentricity[:2]) or not math.isfinite(node + apogee):
        raise ValueError("degenerate independent lunar state")
    return {10: node, 11: (node + 180) % 360, 12: apogee, 13: (apogee + 180) % 360}


def measure(sample, limits, values):
    target = sample["target_degrees"]
    residuals = [((a - b - target + 180) % 360 - 180) for a, b in values]
    before, mid, after = residuals
    changes_sign = abs(before - after) < 180 and (before <= 0 <= after or after <= 0 <= before) and before != after
    arcsec = mid * 3600
    angular_limit, time_limit = limits
    return {"midpoint_residual_arcsec": arcsec,
            "reference_endpoint_residuals_arcsec": [before * 3600, after * 3600],
            "reference_sign_change_within_margin": changes_sign,
            "angular_limit_arcsec": angular_limit, "max_margin_seconds": time_limit,
            "within_limits": abs(arcsec) <= angular_limit and changes_sign}


def plan(audit, erfa, *, direct_obliquity=False):
    if (audit.get("kind") != "VSE-TT01_STRUCTURAL_AUDIT" or audit.get("time_scale") != "TT"
            or any(audit.get(k) is not v for k, v in STATUS.items())
            or not 1 <= len(audit["sample_plan"]) <= 3640):
        raise ValueError("invalid structural audit or reference sample count")
    requests, epochs = [], []
    for sample in audit["sample_plan"]:
        a, b = [BODIES.index(sample[key]) for key in ("body_a", "body_b")]
        start, end = [sample[key] for key in ("start_jd_tt", "end_jd_tt")]
        year = sample["year"]
        if (sample["near_tangency"] is not False or sample["solar_review"] is not False
                or not a < b or sample["target_degrees"] not in TARGETS
                or not audit["start_year"] <= year <= audit["end_year"]
                or not january1(year) <= start <= end <= january1(year + 1)
                or not start < january1(year + 1) or (end - start) * SECONDS > 1.0001):
            raise ValueError("invalid planned bracket")
        kind = "physical" if b < 10 else "lunar_point"
        margin = LIMITS[kind][1] / SECONDS
        points = (start - margin, (start + end) / 2, end + margin)
        requests.append({"a": a, "b": b, "tdb": [tdb(jd, erfa) for jd in points],
                         "direct_obliquity": direct_obliquity})
        epochs.append((kind, points))
    return requests, epochs


def compare(audit, result, requests, epochs, erfa, np):
    details = []
    for expected, (kind, times), samples, source in zip(
        requests, epochs, result["samples"], audit["sample_plan"], strict=True
    ):
        if len(samples) != 3:
            raise ValueError("reference omitted an epoch")
        a, b = expected["a"], expected["b"]
        positions = []
        flags = []
        for jd, expected_tdb, observed in zip(times, expected["tdb"], samples, strict=True):
            physical = {int(key): lon for key, lon in observed["planets"].items()}
            if (not math.isclose(observed["tdb"], expected_tdb, rel_tol=0, abs_tol=0)
                    or observed["direct_obliquity"] is not expected["direct_obliquity"]
                    or set(physical) != {index for index in (a, b) if index < 10}
                    or any(not 0 <= lon < 360 for lon in physical.values()) or type(observed["solar"]) is not bool):
                raise ValueError("reference epoch or target does not match the sample")
            flags.append(observed["solar"])
            if kind == "lunar_point":
                physical.update(lunar_points(jd, observed["moon"], erfa, np))
            positions.append((physical[a], physical[b]))
        detail = measure(source, LIMITS[kind], positions)
        detail.update(source, reference_kind=kind, reference_solar_review=any(flags))
        details.append(detail)
    return details


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("audit", "reference-module", "kernel", "report"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--audit-sha256", required=True)
    parser.add_argument("--kernel-sha256", required=True)
    parser.add_argument("--direct-obliquity", action="store_true", help="use the matched direct Vondrak fit")
    args = parser.parse_args()
    import erfa
    import numpy as np

    audit = parsed(pinned(args.audit, args.audit_sha256, 8 * 1024 * 1024))
    requests, epochs = plan(audit, erfa, direct_obliquity=args.direct_obliquity)
    with args.kernel.open("rb") as file:
        kernel_sha = hashlib.file_digest(file, "sha256").hexdigest()
    if kernel_sha != args.kernel_sha256 or kernel_sha != audit["kernel_sha256"]:
        raise ValueError("reference and generated DE441 hashes must agree")
    helper = Path(__file__).with_name("probe_aspect_mvp_reference.cjs").resolve()
    probe = subprocess.run(
        ["node", str(helper), str(args.reference_module.resolve()), str(args.kernel.resolve())],
        input=json.dumps(requests, allow_nan=False), capture_output=True, text=True, check=False, timeout=300,
    )
    if probe.returncode:
        raise SystemExit(f"Could not run the reference addon: {probe.stderr.strip()}")
    result = json.loads(probe.stdout)
    details = compare(audit, result, requests, epochs, erfa, np)
    solar = sum(row["reference_solar_review"] for row in details)
    differing = sum(not row["within_limits"] and not row["reference_solar_review"] for row in details)
    report = {
        "kind": "VSE-TT01_INDEPENDENT_IMPLEMENTATION_SAMPLE",
        "audit_sha256": args.audit_sha256, "manifest_sha256": audit["manifest_sha256"],
        "kernel_sha256": kernel_sha, "reference_module_sha256": result["module_sha256"],
        "reference_native_sha256": result["native_sha256"], "erfa_version": erfa.__version__,
        "time_scale": "TT", **STATUS, "sample_count": len(details), "outside_limits": differing,
        "lunar_reference_frame": LUNAR_FRAME,
        "physical_reference_frame": DIRECT_OBLIQUITY_FRAME if args.direct_obliquity else POLE_FIT_FRAME,
        "solar_review": solar, "samples": details,
    }
    digest = new_json(args.report, report)
    print(f"{len(details)} reference samples, {differing} discrepancies and {solar} solar reviews. SHA-256: {digest}")
    if differing or solar:
        raise SystemExit("independent reference samples require review")


if __name__ == "__main__":
    main()
