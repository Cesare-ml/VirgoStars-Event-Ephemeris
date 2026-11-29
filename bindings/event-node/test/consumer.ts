// SPDX-License-Identifier: CPAL-1.0
// Powered by VirgoStars — https://www.virgostars.it/
import { VirgoStarsEvents, LegacyAspectArchive, type SynodSnapshot, type LegacyAspectResult } from '../index';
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
