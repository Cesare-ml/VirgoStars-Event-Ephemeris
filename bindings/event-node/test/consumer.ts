// SPDX-License-Identifier: CPAL-1.0
// Powered by VirgoStars — https://www.virgostars.it/
import { VirgoStarsEvents, type SynodSnapshot } from '../index';
const reader = new VirgoStarsEvents('events.p0', '0'.repeat(64));
const result: SynodSnapshot = reader.getSynodsAtMicros(0n);
const id: string | null = result.synods.Moon.source_id;
console.log(id);
reader.close();
