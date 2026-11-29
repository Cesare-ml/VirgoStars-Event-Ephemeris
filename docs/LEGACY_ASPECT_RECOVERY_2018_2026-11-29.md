# Local legacy aspect recovery: 2018 and adjacent years

The six-degree inventory's missing 2018 filename does not mean that the owner
has no data for that year. On 2026-11-29 we found existing files under other
orb directories and used the offline staging tool to preserve their exact
recorded timestamps and input provenance. Neither the generated candidates
nor the source files are included in this repository or a package. This is a
local recovery experiment, **not a complete or validated event dataset**.

| Local input relative to the owner's `backend/out/y` | SHA-256 |
|---|---|
| `8/tabella_aspetti_2018.json` | `c04ef1a01eb3f9556ab03921450bb115382c4bc359c1e96478d11029c8cad593` |
| `3/tabella_aspetti_2018.json` | `7117e0287ab40b16ae78953de761167744f57857ec16f101b4b0249445c4e7a6` |
| `6/tabella_aspetti_2017.json` | `98b5baa7dadba4f007a62d2a7ec7cc9231cb840caecb7af4f65eaf988a791df4` |
| `6/tabella_aspetti_1918.json` | `f5b29a23e79c9d06506450ed9618b1e6af260dc3878171a35ec1457f12f945b4` |
| `6/tabella_aspetti_1920.json` | `e5f702b85d60e142b18fbecac50f8a2b72520e84c2ab28357f113f74c6ad62f7` |

The 8-degree 2018 file contains 2,159 requested exact-time occurrences in
2018; the 3-degree file contains 1,930. Their union has 2,178 distinct exact
identities, and the adjacent 2017 file contributes one further event, giving
2,179 candidates. Their matching outputs are not independent astronomical
checks. The two adjacent 1918/1920 files yield only two 1919 candidates; they
do not constitute a complete 1919 dataset. The 0001 six-degree file yielded
no year-0000 candidate.

The staging script uses only the requested five aspects, selects the stated
proleptic Gregorian calendar year, and deduplicates by exact timestamp,
canonical pair and aspect. It records every source hash, orb label, row and
occurrence. It chooses the row from the largest orb label first; this is a
deterministic selection rule, **not** a claim of superior accuracy. Different
timestamps of a potentially identical physical event are not deduplicated.
Empty exact-time lists are not converted into events. Each row is labelled
`unreviewed`; consumers of the Rust reader see the candidate row ordinal,
while source-level provenance remains in the staged JSON itself.

```powershell
python tools/stage_legacy_aspects.py --year 2018 `
  --source 8 <orb8-2018.json> c04ef1a01eb3f9556ab03921450bb115382c4bc359c1e96478d11029c8cad593 `
  --source 6 <orb6-2017.json> 98b5baa7dadba4f007a62d2a7ec7cc9231cb840caecb7af4f65eaf988a791df4 `
  --source 3 <orb3-2018.json> 7117e0287ab40b16ae78953de761167744f57857ec16f101b4b0249445c4e7a6 `
  --output <new-local-candidates.json>
python -m unittest discover -s tools -p test_stage_legacy_aspects.py -v
```

The generated 2018 file SHA-256 is
`7848ba7e45d77c4953c50aad0aaa72894830249db935f4125dc26f79bac15c35`.
The 1919 boundary-only file SHA-256 is
`0649dd030743f5c409113d852373763529d06f750b91600eceb9a74b5da7ec47`.
The script verifies source bytes, rejects duplicate or malformed input and
never overwrites output. Neither hash certifies scientific validity.

## Additional 2018 source files

Two further files contain selected 2018 records:

| Local input relative to the owner's `backend/out/y` | SHA-256 |
|---|---|
| `2/tabella_aspetti_2018.json` | `b3375327d387d61e2c8009477c37ae4b25637c04db6c3c10909c58940fb11da2` |
| `1/tabella_aspetti_2018.json` | `c63ec04ed5058ae5a3fcebc4bcecb01bd639fa3d338aaac220f8d35b1d92d0e8` |

Adding both files to the preceding command using `--source 2 <orb2-2018.json>
<hash>` and `--source 1 <orb1-2018.json> <hash>` produces **2,191** exact
identities. The 2-degree input adds three identities and the 1-degree input
adds nine. None of those 12 matches the same pair and aspect within five
minutes in the preceding 2,179-candidate file. This proximity check does not
demonstrate completeness or eliminate other duplicates. Both files are from
the same legacy system and do not provide independent astronomical validation.
The new local candidate file SHA-256 is
`fc4df2d3a70c45caa8d24a957d14c89a48753c169d9a15ef20b0649be40e9c7b`.

## Three reference measurements

At the three recorded numeric times below, separate NASA/JPL Horizons Sun and
Moon observer requests used `CENTER=500@399`, `QUANTITIES=31`,
`APPARENT=AIRLESS`, `TIME_TYPE=UT`, Gregorian calendar and degree output.
Horizons reports apparent geocentric IAU76/80 ecliptic-of-date longitude,
including light-time, deflection and aberration. Assuming the legacy numbers
are UT for this diagnostic, the circular residual is Moon longitude minus
Sun longitude minus the aspect angle, in arcseconds:

| Recorded event | Numeric source time | Residual |
|---|---|---:|
| Opposition | 2018-01-02 02:24:05 | −0.15372″ |
| Conjunction | 2018-01-17 02:17:14 | −0.08640″ |
| Conjunction | 2018-06-13 19:43:14 | −0.02520″ |

The June event was present in the 8-degree file and absent from the 3-degree
file. Horizons response hashes are Sun
`6b227617122537d903f6bfae7c72af4444a08497b2928fb109dde87f5bdb5a03` and Moon
`0e564760514cca5b650bb5b2561f413dee8fee7368e83d7d947e162fb7a699e4`.
The original time scale and reference-frame details are not established;
the ephemeris inputs may overlap, and no tolerance was predeclared. These
measurements do not prove event-time accuracy, independence or completeness.
See also [the earlier reference measurements](LEGACY_ASPECT_HORIZONS_SAMPLES_2026-11-29.md).

## Limits of the existing local calculator

The owner's existing backend uses Swiss Ephemeris locally. On this machine,
the direct Chiron calculation for 0000-01-01 returned the engine error
`Chiron's ephemeris is restricted to JD 1967601.5 - JD 3419437.5`; 1919 and
2018 sample calls returned numeric positions. This is a point check of the
installed local model, not a proof of full coverage. The legacy six-hour
search and its handling of continuous oppositions also require review before
being used to regenerate an annual dataset. No Swiss Ephemeris code or kernels
are distributed here. The missing Chiron ranges, uncertainty of ancient
positions, timestamp conventions, near duplicates, and pair-by-pair event
completeness remain open work.
