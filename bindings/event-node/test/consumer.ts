// SPDX-License-Identifier: CPAL-1.0
// Powered by VirgoStars — https://www.virgostars.it/
import { TtSupplement, VirgoStarsEvents, LegacyAspectArchive, LegacyAspectCollection, CompactAspectArchive, TtCandidateReport, Chiron675Report, TtAspectDataset, TtEventDataset,
  type SynodSnapshot, type TtOuterPair, type LegacyAspectResult, type LegacyAspectCollectionResult } from '../index';
const extension = new TtSupplement(new Uint8Array(), {allowUnreviewed:true});
const match = extension.query({family:'solar_eclipse', next:2460400}).events[0];
if (match.family === 'solar_eclipse') console.log(match.contacts_jd_tt.partial_begin);
extension.close();
const reader = new VirgoStarsEvents('events.p0', '0'.repeat(64));
const result: SynodSnapshot = reader.getSynodsAtMicros(0n);
const id: string | null = result.synods.Moon.source_id;
console.log(id);
reader.close();
const aspects = new LegacyAspectArchive('aspects.json', '0'.repeat(64), { assumeUtcPosix: true });
const matches: LegacyAspectResult = aspects.getAspectsBetweenMicros(0n, 1n,
  { bodyA: 'Mars', bodyB: 'Venus', aspect: 'trine' });
console.log(matches.coverage_reviewed);
// @ts-expect-error body filters must be supplied together.
aspects.getAspectsBetweenMicros(0n, 1n, { bodyA: 'Mars' });
// @ts-expect-error only the five supported aspects are accepted.
aspects.getAspectsBetweenMicros(0n, 1n, { aspect: 'unknown' });
aspects.close();
const collection = new LegacyAspectCollection([{ path:'a.json', sha256:'0'.repeat(64) }], { assumeUtcPosix:true });
const grouped: LegacyAspectCollectionResult = collection.getAspectsBetweenMicros(0n, 1n, { bodyA:'Sun', bodyB:'Moon' });
const classified = collection.classifyPairBetweenMicros(0n, 1n, { bodyA:'true Node', bodyB:'true Node Sud', aspect:'opposition', convention:'legacy_derived_opposites' });
const compact = new CompactAspectArchive('a.vsa', '0'.repeat(64), {assumeUtcPosix:true});
const compactEvents: string[] = compact.getAspectsBetweenMicros(0n, 1n).events.map(event => event.source_sha256);
void compactEvents;
if (classified.classification === 'declared_continuous_opposition') { const start: string = classified.start_us; void start; }
const digest: string = grouped.events[0].sources[0].sha256;
console.log(digest);
// @ts-expect-error collection body filters must be supplied together.
collection.getAspectsBetweenMicros(0n, 1n, { bodyA:'Sun' });
// @ts-expect-error collection timestamps must be bigint.
collection.getAspectsBetweenMicros(0, 1);
collection.close();
const tt = new TtCandidateReport('report.json', '0'.repeat(64), {allowUnreviewed:true});
const screen = tt.betweenTtJd(2033492.4, 2033492.5, 120).candidates[0].solar_screen;
const outerPair: TtOuterPair = tt.betweenTtJd(2033492.4, 2033492.5).pair; void outerPair;
if (screen.status === 'unavailable') { const noEvidence: null = screen.evidence_sha256; void noEvidence; }
else { const midpoint: 'candidate_midpoint' = screen.scope; const guard: 30 = screen.limb_guard_arcsec; void midpoint; void guard; }
// @ts-expect-error only documented directed angles are accepted.
tt.betweenTtJd(2033492.4, 2033492.5, 45);
tt.close();
const chiron = new Chiron675Report('report.json','0'.repeat(64),{allowUnreviewed:true});
const chironRows = chiron.betweenTtJd(1967598.5,1967601.5,{model:'ASTORB',body:'Moon',targetDegrees:60});
const unreviewed: false = chironRows.coverage_certified; void unreviewed;
// @ts-expect-error unsupported Chiron partner is rejected by the contract.
chiron.betweenTtJd(1967598.5,1967601.5,{body:'Jupiter'});
chiron.close();
const dataset = TtAspectDataset.openBundled('0'.repeat(64), { allowUnreviewed: true });
const aspectRows = dataset.betweenTtJd(2448988.5, 2449353.5, { bodyA: 'Uranus', bodyB: 'Neptune', targetDegrees: 0 });
const range: number = aspectRows.events[0].start_jd_tt; void range;
// @ts-expect-error body filters must be supplied together.
dataset.betweenTtJd(2448988.5, 2449353.5, { bodyA: 'Uranus' });
// @ts-expect-error Chiron is outside the aspect MVP.
dataset.betweenTtJd(2448988.5, 2449353.5, { bodyA: 'Uranus', bodyB: 'Chiron' });
dataset.close();

const catalog = TtEventDataset.openBundled('0'.repeat(64), { allowUnreviewed: true });
const windows = catalog.betweenTtJd(2460310.5, 2460676.5, { body: 'osc. Apogee', family: 'apsis_conjunction' });
const conjunction = windows.events[0];
if (conjunction.family === 'apsis_conjunction') {
  const size: number = conjunction.series_size; void size;
}
const linkedAspects: TtAspectDataset = catalog.openAspects();
const previous = linkedAspects.previousTtJd(2460310.5, { bodyA: 'Sun', bodyB: 'Mars' });
const future = catalog.nextTtJd(2460310.5, { family: 'speed_peak' });
for (const event of future.events) {
  if (event.family === 'speed_peak') {
    const status: 'horizons_outside_limits' | 'unreviewed' = event.solar_review_status;
    void status;
  }
}
void previous;
// @ts-expect-error a directed pair requires both bodies.
linkedAspects.nextTtJd(2460310.5, { bodyA: 'Sun' });
// @ts-expect-error unknown family
catalog.previousTtJd(2460310.5, { family: 'unknown' });
linkedAspects.close();
// @ts-expect-error the filter accepts an event family.
catalog.betweenTtJd(2460310.5, 2460676.5, { family: 'conjunction' });
catalog.close();
