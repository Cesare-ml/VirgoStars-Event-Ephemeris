# C1: conventions for newly generated aspect candidates

This document defines the **development convention** for new candidate data.
It does not retroactively describe the legacy files, certify a provider or
coverage, or assert that existing package APIs implement C1. A reviewed data
release still needs the required per-body evidence, uncertainties and a
representable versioned format.

## Time, interval and calendar

Use **Julian Date TT** as the authoritative instant for astronomical
calculation and preserve a lower/upper TT bracket, not a rounded invented
timestamp. The requested calendar interval is astronomical Gregorian years
0000 through 2200: `[JD 1721059.5 TT, JD 2524958.5 TT)`. Year 0000 is 1 BCE.
The numeric root bracket must be at most one second wide for this candidate
workflow; this is a numerical resolution requirement, not an assertion that
the physical event time is accurate to one second.

UTC is a separate representation, not a synonym for TT or UT1. Convert TT
to UTC only with a versioned, applicable leap-second history and declare its
coverage. Before UTC existed, or beyond a known leap-second table, do not
fabricate UTC: retain TT and, if civil/rotation time is requested, report a
separate UT1/ΔT model and its uncertainty. The local legacy strings remain
**offset-free, unknown-scale source evidence**; they must not be silently
relabelled TT, UTC or UT1. Reconciliation must preserve their original bytes
and source identity.

The existing VSE-AS02 record stores an explicitly assumed UTC/POSIX timestamp
and cannot encode a TT interval or its conversion uncertainty. C1 TT brackets
must not be inserted into that format as if they were verified UTC instants.

## Body identity and coordinates

For new DE441-based candidates, use the Earth's center as observer and
geocentric apparent longitude in the true ecliptic and equinox of date.
The C1 reference orientation uses [Vondrák et al. 2011](https://doi.org/10.1051/0004-6361/201117274)
long-term precession/obliquity, IAU 2000B nutation and IAU 2006 frame bias.
For planetary directions apply one-way light-time, annual aberration and
solar gravitational deflection where applicable; omit atmospheric refraction,
topocentric parallax and diurnal aberration. Mathematical lunar points are
handled separately below. These model choices are explicit conventions,
not an assertion that their historical error is below one second.

Angular aspects are **longitude** relationships in this plane, not angular
distances on the sky. Record the provider, version, kernel hash, frame model,
time conversion, and applied corrections for each generated collection.
The local Swiss 2.09.03 source headers declare Vondrák/IAU 2000B/IAU 2006 as
defaults, but the executed native binary has not been independently attested
to that source. A provider with different frame conventions is a comparison,
not automatically C1-equivalent. In particular, do not assume that an IAU
2006 precession implementation reproduces Vondrák across the whole interval.

For this DE441 convention, Sun, Moon, Mercury and Venus refer to their
available DE441 body/center states; Mars, Jupiter, Saturn, Uranus, Neptune
and Pluto refer explicitly to their **system barycenters**. Do not silently
call these outer-planet centers. If a separate center ephemeris is used, it is
a different declared target and must be compared separately. In 1993 the
Uranus/Neptune center-versus-barycenter choice shifts the conjunction times
by seconds to tens of seconds, as shown in [the reference study](OUTER_CONJUNCTION_RECOVERY_1993_2026-11-30.md).

Chiron is its own small-body center with an explicitly identified orbit fit,
epoch, force model and uncertainty, not a DE441 planet. Its orbit cannot be
claimed valid before 675 merely because an integrator returns a number.
The true ascending lunar node and the osculating lunar apoapsis are distinct
mathematical points whose input state and transformation must be recorded;
the south node and osculating periapsis use their respective exact opposite
directions under the project's declared legacy point convention. These are
not physical illuminated bodies, and their correction pipeline need not be
identical to a planet's. Never manufacture a discrete root for the continuous
node-pair or apsis-pair opposition.

## Provisional solar-disk quarantine

For a physical target, a midpoint whose apparent center projects inside the
nominal solar disk, within a 30″ heuristic band of its limb, or whose foreground/
background relationship is indeterminate is **not eligible for approval from
an angular residual threshold alone**. Mark the candidate for model and
visibility review; do not silently substitute a different deflection formula.
The guard band is a conservative screening choice, not a measured uncertainty.
The [three-implementation comparison](OUTER_TT_PLANETARY_CROSSCHECK_2026-12-01.md)
shows why: a 0.853″ residual at an occulted midpoint can still correspond to
a numerical root more than six minutes from the original bracket.

A midpoint outside the guard does not establish that the full root interval
stays clear, nor does it certify an event. Review needs a provider-specific
whole-bracket geometry check, applicable corrections, and a justified
event-time tolerance before a dataset is promoted. Mathematical lunar points
require their own convention; this physical-target screening cannot simply be
applied to them.

## Aspect identity and provenance

For each unordered pair of distinct bodies, compare both orientations of
60°, 90° and 120°, and the single orientations 0° and 180°. Store the actual
oriented target along with the canonical unordered pair. Retain every
retrograde recrossing, and preserve the original source locator if several
sources describe the same candidate. Do not deduplicate merely because times
are near, infer a missing root from an empty year, or treat an orb interval as
an exact crossing. A continuous opposition is an interval/property, not an
unbounded list of discrete events.

Each candidate must retain its TT bracket, target identity, provider/model,
source hash and numerical method. The numerical bracket and angular
cross-check are not substitutes for physical model uncertainty or a reviewed
completeness claim. Independent reference comparisons must use matched
targets, centers, time scales and corrections, with a stated tolerance chosen
before inspecting results. If a matching reference or uncertainty is absent,
the status remains unknown and the affected data is not an approved release.

## First use and present limitations

The [Uranus–Neptune TT experiment](OUTER_TT_RECOVERY_2026-12-01.md) applies
the DE441 system-barycenter convention with an explicitly selected local
provider. It compares daily and half-day grids and tests a preselected sample
against Horizons in TT. A finite grid can still miss a tangency or multiple
crossings, a reference sample cannot certify all events, and the two
implementations share DE441. This is not a production provider or a published
dataset. Chiron pre-675, the other pairs and historical conversion remain
unresolved.
