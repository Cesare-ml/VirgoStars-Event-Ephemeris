# Offline Moon gap audit, 2026-12-15

See [1.3.0 TT recovery](MOON_RECOVERY.md) for the later versioned reconstruction
and per-event validation. This inventory documents the original source.

The audit compares two separate inventories for [issue 7](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/issues/7)
and [issue 8](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/issues/8).
It leaves the historical source unchanged. Both issues remain open.

## Reproduce

Run from the repository with the 1.2.0 Python reader, the authorized
normalized CSV directory from [PR 6](https://github.com/Cesare-ml/VirgoStars-Event-Ephemeris/pull/6)
and the [public 1.1.0 event catalog](TT_RELEASE_1.1.0.md).

```powershell
python tools/audit_moon_gaps.py $csvDirectory $eventMvpDirectory --allow-unreviewed
python -m unittest discover -s tools -p test_audit_moon_gaps.py
```

The [tool](../tools/audit_moon_gaps.py) pins both CSV sizes and SHA-256
values from the 2026-11-10 snapshot manifest and the TT manifest SHA-256.
The native Rust reader checks each queried TT shard. No online provider,
database or time-scale conversion is involved.

## Historical normalized source, UTC

Sorting 37,054 Moon synod anchors and 34,267 Moon ingresses by time
reveals these adjacent pairs separated by more than 45 days. This
threshold is a diagnostic filter. Shorter gaps may also exist.

| Family | Earlier UTC anchor and ID | Following UTC anchor and ID |
| --- | --- | --- |
| Synod | 1918-12-03T15:18:52Z · 44934 | 1920-01-21T05:26:29Z · 44935 |
| Synod | 2017-12-18T06:30:25Z · 46146 | 2019-01-06T01:28:11Z · 46147 |
| Ingress | 2099-12-31T11:17:04Z · 24421 · Virgo | 4836-11-22T09:01:42Z · 2676 · Aries |

From ID 2676 through 4999-12-20T07:33:49Z (ID 4856), all 2,181 Moon
ingresses have sign index 0. No continuous Moon sign can be inferred
across this gap or tail. The [synod guard](MOON_SYNOD_SOURCE_GAPS.md)
preserves recorded phases and avoids extending a single phase across
an anomalous interval.

## TT catalog, years strictly inside the endpoint years

The windows exclude both endpoint years and count bracket starts in full
proleptic Gregorian TT years. The ranges below include both listed years.

| TT year | New moon | First quarter | Full moon | Last quarter |
| --- | ---: | ---: | ---: | ---: |
| 1919 | 13 | 13 | 12 | 12 |
| 2018 | 12 | 12 | 13 | 13 |

| TT years | Moon ingresses | Per sign for indices 0 and 6–11 | Per sign for indices 1–5 |
| --- | ---: | ---: | ---: |
| 2100–4835 | 438,907 | 36,576 | 36,575 |
| 4837–4998 | 25,987 | 2,166 | 2,165 |

The counts describe the separate model-derived TT catalog. The two
inventories use different clocks and conventions. In particular, stored
extras from the 2017 synod extend into 2018. These counts cannot be used as
missing-row totals or converted directly to replacement UTC timestamps.
The legacy generator's cause, independent scientific verification and
a versioned repair remain unresolved. No coverage window has been certified.
