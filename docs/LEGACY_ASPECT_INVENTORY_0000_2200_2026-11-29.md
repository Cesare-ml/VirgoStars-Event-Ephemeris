# Local inventory: legacy aspect files for astronomical years 0000–2200

The owner requested a first event-data MVP for years 0000–2200, including
conjunctions, sextiles, squares, trines and oppositions among planets, lunar
nodes, osculating apsides and Chiron. The historical generator uses
proleptic Gregorian astronomical year numbers: `0000` is 1 BCE, not a
historical year 0 CE. This document records an inventory of existing local
files, **not** a new dataset, scientific validation or complete coverage.

On 2026-11-29, `tools/audit_legacy_aspect_years.py` read the owner's local
`backend/out/y/6/tabella_aspetti_YYYY.json` files. The directory name `6`
corresponds to the six-degree orb configured by the local
`backend/routines/calcolo-aspetti-per-db.js`; verify generation settings and
provenance for each file independently before assuming all share them. Files
contain orb entry/exit times and zero or more exact times. This inventory
counts the requested five aspect types, not semisextiles or quincunxes.

The tool examined 2,198 files (2,888,974,418 bytes), and recorded each file's
SHA-256 in a local report. File names for years **0000, 1919 and 2018** were
absent. The files contain 4,562,501 selected aspect-window rows and 4,556,250
listed exact timestamps, including duplicates and events outside the file's
named year. These are source counts, **not** a unique or independently
verified event count. A further 179,252 selected rows have no exact timestamp;
an empty list may represent an orb interval without an exact crossing.

This absence refers specifically to the six-degree directory. Other orb
directories contain 2018 files, and adjacent six-degree files contain some
events from missing years. See [local recovery notes](LEGACY_ASPECT_RECOVERY_2018_2026-11-29.md).

The structural scan found no rows failing its required field/date checks,
no listed exact times outside their own entry/exit interval, 2,356 exact
timestamp occurrences outside the year named by their source file, and 187
occurrences also seen in the immediately preceding file. Repeated occurrence
counts are not automatically distinct duplicate events. A future import
must resolve cross-year duplicates and boundary events explicitly; it must
not discard intervals or fabricate exact events from an empty list.

Among files with selected aspect rows, Chiron appears in file-year ranges
0800–1626 and 1850–2200, excluding the missing 1919 and 2018 files. It did
not appear in years 0001–0799 or 1627–1849. This describes what was observed
in these files, not the actual coverage of the Chiron ephemeris or a proof
that each listed pair/year is complete. The Moon, Sun, Mercury, Venus, Mars,
Jupiter, Saturn, Uranus, Neptune, Pluto, `true Node`, `true Node Sud`,
`osc. Apogee`, and `osc. Perigee` appear in selected rows in every present
file. Pair-level occurrence ranges and source hashes are in the local report.

The legacy generator uses Swiss Ephemeris through the owner's separate
backend; this repository does not redistribute that code or a kernel. Its
source timestamps have no explicit offset; the backend's UTC interpretation,
time scale, ephemeris source/flags, fallback behavior, ΔT, error budget,
body identity and per-pair completeness require independent review. Directory
presence and SHA-256 only identify observed bytes; neither proves their
astronomical accuracy, legal release terms, provenance, or uninterrupted
coverage. No external backend files were modified or copied into the repository.

## Reproduce locally

Run from a checkout with Python 3.10+ and the owner's source directory:

```powershell
python tools/audit_legacy_aspect_years.py --directory <source-directory> `
  --start-year 0 --end-year 2200 --output <new-local-report.json>
python -m unittest discover -s tools -p test_audit_legacy_aspect_years.py -v
```

The tool refuses duplicate JSON keys, non-finite JSON numbers, unsafe or
oversized input files and an existing output file. It accepts year 0000 and
does not infer coverage from a missing or empty file. The 2.9 GB input is read
locally; output contains counts, ranges and hashes, not source event rows.
The local report used above has SHA-256
`4b624d793c1d0d3c036d9b67deabe8d8c1c3b7d54d75b96a9a03b99dc92d3aba`.

## Related historical P0 snapshot

The separately stored [PR #6](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/pull/6)
snapshot contains synods, stations and sign ingresses, not aspects. Its six
reconstructed files matched their manifest SHA-256 values after normalizing
Windows CRLF to the pinned LF CSV bytes. `p0-verify` independently decoded
all 761 compressed blocks, reporting 380,844 records and archive SHA-256
`c7746927f9132aea8fc338524d4bc6927010229e1589ff6f1bff5e4f8f6d8c2e`.
That structural check does not prove source parity or astronomical accuracy.
The original data and archive remain unchanged.

Six selected source conjunctions have since been compared with an independent
NASA/JPL Horizons request. See [the sampled residuals and limitations](LEGACY_ASPECT_HORIZONS_SAMPLES_2026-11-29.md);
these do not certify the full source dataset.
