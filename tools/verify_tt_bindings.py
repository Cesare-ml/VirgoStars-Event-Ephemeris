# Common Public Attribution License Version 1.0 (CPAL-1.0).
# Original Developer: Cesare-ml (VirgoStars project). Copyright (c) 2026 Cesare-ml.
# See LICENSE, Exhibits A/B and NOTICE. AS IS. Powered by VirgoStars.
"""Compare installed Python and Node TT responses for the 1.1.0 data release."""
import argparse
import json
from pathlib import Path
import subprocess

from verify_aspect_mvp_dataset import january1

MANIFEST = "793de04728c3f9a1bb9855af326e1a5292e6fb51e0023bd0c97ac42b7fa24377"
NODE = r"""
const path = require('node:path');
const fs = require('node:fs');
const { TtEventDataset } = require(path.resolve(process.argv[1], 'node_modules/vs-event-ephemeris'));
const { digest, probes } = JSON.parse(fs.readFileSync(0, 'utf8'));
const events = TtEventDataset.openBundled(digest, { allowUnreviewed: true });
const aspects = events.openAspects();
const methods = { between: 'betweenTtJd', next: 'nextTtJd', previous: 'previousTtJd' };
const results = probes.map(([kind, query, bounds, options]) => {
  const filter = Object.fromEntries(Object.entries(options).map(([key, value]) =>
    [key.replace(/_([a-z])/g, (_, c) => c.toUpperCase()), value]));
  try {
    return (kind === 'events' ? events : aspects)[methods[query]](...bounds, filter);
  } catch (error) {
    return { rejected: true };
  }
});
aspects.close();
events.close();
process.stdout.write(JSON.stringify(results));
"""


def cases():
    for year in (-5000, -4713, -3000, -1000, -1, 0, 1, 1919, 1993, 2018, 2024, 5000):
        at = january1(year)
        for kind, options in [
            ("events", {"family": "lunar_phase"}),
            ("events", {"family": "station", "body": "Mercury"}),
            ("events", {"family": "ingress", "body": "Moon"}),
            ("events", {"family": "synod_phase", "body": "Mars"}),
            ("events", {"family": "latitude_synod_phase", "body": "Venus"}),
            ("events", {"family": "apsis_conjunction"}),
            ("events", {"family": "speed_peak", "body": "Uranus"}),
            ("aspects", {"body_a": "Moon", "body_b": "Sun", "target_degrees": 0}),
            ("aspects", {"body_a": "true Node", "body_b": "true Node Sud"}),
        ]:
            for query, bounds in [("between", [at, at + 365]), ("next", [at]), ("previous", [at])]:
                yield (kind, query, bounds, options), False
    for kind in ("events", "aspects"):
        yield (kind, "next", [january1(5001)], {}), False
        yield (kind, "previous", [january1(-5000) - 1], {}), True
        yield (kind, "between", [0, 0], {}), True
    yield ("events", "next", [0], {"family": "unknown"}), True
    yield ("aspects", "previous", [0], {"body_a": "Moon"}), True


def verify(consumer):
    from virgostars_events import TtEventDataset
    probes, rejected = zip(*cases())
    outcome = subprocess.run(
        ["node", "-e", NODE, str(consumer.resolve())], check=True,
        input=json.dumps({"digest": MANIFEST, "probes": probes}),
        stdout=subprocess.PIPE, text=True, encoding="utf-8", timeout=180,
    )
    results = json.loads(outcome.stdout)
    with TtEventDataset.open_bundled(expected_sha256=MANIFEST, allow_unreviewed=True) as events:
        with events.open_aspects() as aspects:
            for probe, invalid, actual in zip(probes, rejected, results, strict=True):
                kind, method, bounds, options = probe
                reader = events if kind == "events" else aspects
                try:
                    expected = getattr(reader, method + "_tt_jd")(*bounds, **options)
                except (ValueError, TypeError):
                    if not invalid:
                        raise
                    expected = {"rejected": True}
                if invalid != (expected == {"rejected": True}) or actual != expected:
                    raise ValueError(f"TT parity failed for {probe}")
    print(f"PASS {len(probes)} Python/Node probes including {sum(rejected)} expected rejections")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("node_consumer", type=Path, help="trusted local npm install directory")
    verify(parser.parse_args().node_consumer)
