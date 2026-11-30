// SPDX-License-Identifier: CPAL-1.0
// Powered by VirgoStars — https://www.virgostars.it/
import { VirgoStarsEvents, LegacyAspectArchive, LegacyAspectCollection, CompactAspectArchive, type SynodSnapshot,
  type LegacyAspectResult, type LegacyAspectCollectionResult } from '../index';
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
