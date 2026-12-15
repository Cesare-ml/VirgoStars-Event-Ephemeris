# Changelog

This file tracks *shipped* repository milestones; future ideas are in [ROADMAP](docs/ROADMAP.md).

## [1.2.0](docs/RELEASE_1.2.0.md) — 2026-12-15

- Find the next or previous recorded TT event or aspect in Rust, Python and Node.
- Expose the three known JPL speed discrepancies on the corresponding rows.
- Reject invalid UTC offset minutes in Python.
- Add Rust candidate searches for major aspects, configurable orbs, longitude
  speed extrema and latitude events. Detect late provider errors.
- Add a candidate VSEPH 1.0 decoder, read-only SQL diagnostics, an offline
  export workflow and compression measurements. Preserve the TT data and
  review flags from 1.1.0.

## [1.1.0](docs/TT_RELEASE_1.1.0.md) — 2026-12-02

Extended both TT catalogs to astronomical years −5000 through 5000.
Added longitudinal speed peaks and latitude synod phases.

## [1.0.0](docs/TT_EVENT_MVP.md) — 2026-12-01

Distributed the TT catalogs for years 0000 through 2200.

## Initial design — 2026-11-10

- Created independent project charter and documented its scope.
- Adopted CPAL-1.0 for original source code with VirgoStars attribution in Exhibits A/B.
- Added architecture, draft file-format/API specifications, backend compatibility mapping, data provenance, validation and agent workflow documentation.
- **No code, binary dataset, package, or release shipped yet.**
