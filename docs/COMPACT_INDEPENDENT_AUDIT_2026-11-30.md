# Independent compact audit and source-overlap diagnostics

`tools/audit_compact_overlaps.py` is a standard-library-only, offline
VSE-AS02 auditor independent of the Rust reader and encoder. It requires
separately supplied trusted SHA-256 values for the archive and the unreviewed
source inventory. It decodes every chunk with a bounded output size, checks
gzip framing, uncompressed checksums, timestamps against the index, record
IDs and strict global order, and compares each source count and the total
exact-key group count against the pinned manifest. An unchanged external
file digest proves identity, not astronomical validity. Source counts and
group counts do not compare every event to the original files; the separate
Rust owner parity test performs the recorded-occurrence comparison.

The diagnostic examines **all pairs of occurrences within one hour** that
have the same canonical body pair and aspect but different source hashes.
Its disjoint time buckets are exactly zero, (0, 30 seconds], (30 seconds,
5 minutes] and (5 minutes, 1 hour]. It also counts consecutive cross-source
occurrences by pair/aspect at greater separations, which are not presumed to
be the same event. It has a 20-million-comparison guard and fails rather than
silently truncate. These are candidate overlaps, not automatic physical-event
deduplication; no source event is changed or removed.

For the previously authenticated local inventory on Windows, the auditor
checked **2,258 chunks**, **2,548 sources**, **4,623,698 occurrences**, and
**4,623,508 exact-key groups**. Within one hour it found:

| Different-source pair | Exact timestamp | Nonzero separation up to one hour |
| --- | ---: | ---: |
| historical + historical | 187 | 0 |
| historical + recovered | 3 | 0 |
| recovered + recovered | 0 | 0 |

These counts concern pairs of source occurrences, not certified distinct
physical events. Historical source years do not imply complete coverage,
and absence of a close candidate does not establish that either source found
every root, or that their time scales, point definitions or corrections
agree. The source time strings are assumed UTC/POSIX only for this diagnostic;
their actual historical scale remains unverified.

The compact archive SHA-256 was
`727161904c2014c00e7d222225535b5fc6d51bc9ffbb797ecf7119d704179fee`
and the source-manifest SHA-256 was
`e7b31889d0eea965df55a60a7c882c86c298b6e437de6e6536acdcce1bb00fcb`.
The locally retained output SHA-256 was
`b25ce31a83a0b52cb2659e13370ab30db86ed62672d326b4ced55f7d0e3cd509`.
No source data or third-party ephemeris is included in this repository.

```powershell
python tools/audit_compact_overlaps.py --archive <local-as02-file> `
  --sha256 <trusted-archive-sha256> --manifest <local-manifest.json> `
  --manifest-sha256 <trusted-manifest-sha256> --output <new-report.json>
python -m unittest discover -s tools -p test_audit_compact_overlaps.py -v
```

## Chiron metadata check

The saved Miriade year-0000 observer responses identified ASTORB and MPCORB
respectively and reported orbital-period metadata of 18,475.0362746 and
322.7068004. IMCCE's [ephemcc documentation](https://ssp.imcce.fr/webservices/miriade/howto/ephemcc/)
specifies the period in days, while the independently published
[NIMAv18 Chiron orbit](https://lesia.obspm.fr/lucky-star/obj.php?p=1459)
lists 50.70 years at its stated 2025 epoch. These are different orbit
solutions and epochs; that comparison is an anomaly check, not an acceptance
test for an ancient position. The saved MPCORB response's 322.7 days is
inconsistent with the order of magnitude of the cited solution if interpreted
literally under the documented unit. Its cause is unknown. This does not
identify whether the actual trajectory, metadata, or a service convention is
responsible; in particular it does not justify replacing either old orbit
or claiming an accuracy interval.

The saved ASTORB and MPCORB response SHA-256 values were respectively
`7884b6fec6a4301ffb6ca609303cc0eaa2997c8679254e7d363b9295a8cf7466`
and `a95be89b7c5add46037205d8af59ce7f733afade75a3035b6c44e522080b6cce`.
Chiron before 675, the first three days of 675, and historical
time-scale/geometry provenance remain unresolved; no dataset release is
approved on the basis of this diagnostic.

A later paired-state and Ceres-control investigation is documented in
[the period metadata diagnostic](MIRIADE_PERIOD_DIAGNOSTIC_2026-11-30.md).
