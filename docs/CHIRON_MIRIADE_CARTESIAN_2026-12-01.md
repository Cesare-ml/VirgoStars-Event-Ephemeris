# Chiron: Miriade Cartesian and Keplerian input comparison

This diagnostic follows the [local state and force tests](CHIRON_675_CONTROLLED_FORCE_TEST_2026-12-01.md).
It does not establish a correct historical orbit, compute events, certify
coverage, or give an uncertainty interval. Both candidate representations
come from the same pinned MPC Chiron orbit snapshot and are propagated by
the same remote service; they are not independent orbit solutions.

## Method and input control

Miriade's [input documentation](https://ssp.imcce.fr/webservices/miriade/howto/ephemcc/)
describes `eq_state_vector` as a J2000 equatorial state in au and au/day, with
epoch JD TT, and says it takes precedence over `dynamical_parameters` when both
are present. The snapshot's ecliptic Cartesian position and velocity were
rotated to equatorial coordinates using obliquity 84381.448 arcseconds. The
new requests supplied both the unchanged Keplerian elements and that
`eq_state_vector`. The older Keplerian-only responses and new responses use
the same requested solar observer, DE431, JD TT epochs, rectangular ecliptic
J2000 and astrometric mode. Inputs and response metadata were checked and raw
bytes pinned by SHA-256. Responses were obtained in separate requests, and
the service's implementation and force set are not version-pinned here.

A request with the state vector alone returned the service's default Ceres,
so it was rejected by the identity check and was not used. At the fit epoch
we also submitted an intentionally **displaced test state** with +1 au in
equatorial x; the returned ecliptic x changed by 1.00001021 au. This supports
that the vector affected that request, rather than being ignored in favour of
the unchanged KEP elements. It does not prove which internal state or force
model was used at every historical epoch; Miriade did not echo the propagated
state. The displaced object is a control and is not an orbit estimate.

## Results

Signed differences below are CAR-input minus KEP-input longitude from the
same service. Quantities are heliocentric **astrometric ecliptic J2000**,
at the listed JD TT, in degrees. Astronomical year 0000 is 1 BCE. Position
distances compare the returned rectangular positions in au.

| Year | JD TT | CAR − KEP longitude | Position distance |
| --- | ---: | ---: | ---: |
| 2026 | 2461200.5 | −0.000000055° | 0.000001682 au |
| 2000 | 2451544.5 | +0.000000335° | 0.000001865 au |
| 1700 | 2341972.5 | −0.000036424° | 0.000005333 au |
| 0675 | 1967601.5 | +0.455300360° | 0.125792897 au |
| 0000 | 1721059.5 | −58.568693099° | 17.525192655 au |

The service's CAR and KEP returned positions differ by about 1.68e-6 au
already at the fit epoch; the two inputs were not identical after the
service's internal interpretation and astrometric processing. The two
results separate sharply backward in time, but the sparse samples do not
identify the cause or establish convergence or physical uncertainty. A
separate local same-integrator experiment found much smaller CAR/KEP
differences at 0675; it does not demonstrate which service is correct.

For context, the separately computed ASSIST CAR-input astrometric longitude
minus Miriade CAR-input longitude is **+5.215049663°** at the 0675 epoch.
That comparison still differs in planetary kernels, force implementation,
TT-to-TDB conversion and potentially other corrections. No corresponding
ASSIST astrometric result for year 0000 was used. Both models derive from one
current fit and cannot validate ancient Chiron from observations.

## Reproducibility

The project-generated [audit summary](evidence/chiron-miriade-cartesian-audit-2026-12-01.json)
records input hashes and false certification flags. It was generated twice
offline from identical pinned local input bytes, both producing SHA-256
`c44abdfb9780903d3c37cdb38d8a17303337b85264eb061f8ead283587191ce1`.
Raw MPC and Miriade responses, orbital inputs and kernels are not bundled.
The fetcher requires explicit local inputs and one explicit epoch and refuses
to overwrite output; the displaced-control option is limited to 2026.

```text
python tools/fetch_chiron_miriade_cartesian.py --help
python tools/audit_chiron_miriade_cartesian.py --help
python -m unittest discover -s tools -p '*chiron_miriade_cartesian.py' -v
```

Independent historical event checks, the source of model disagreement,
time-scale provenance and complete 0000–2200 aspect coverage remain open.
