// SPDX-License-Identifier: CPAL-1.0
// Powered by VirgoStars — https://www.virgostars.it/
'use strict';
const { NativeReader, NativeAspectReader, NativeAspectCollectionReader, NativeCompactAspectReader, NativeTtCandidateReport } = require('./native/virgostars_events.node');

class VirgoStarsEvents {
  #reader;
  constructor(path, expectedSha256) {
    if (typeof path !== 'string' || !path) throw new TypeError('path must be a nonempty string');
    if (typeof expectedSha256 !== 'string' || !/^[0-9a-fA-F]{64}$/.test(expectedSha256)) {
      throw new TypeError('expectedSha256 must contain 64 hexadecimal characters');
    }
    this.#reader = new NativeReader(path, expectedSha256.toLowerCase());
  }
  getSynodsAtMicros(instant) {
    if (!this.#reader) throw new Error('reader is closed');
    if (typeof instant !== 'bigint') throw new TypeError('instant must be a bigint of POSIX UTC microseconds');
    return JSON.parse(this.#reader.getSynodsAtUs(instant.toString()));
  }
  close() { this.#reader = null; }
}
const ASPECTS = ['conjunction', 'sextile', 'square', 'trine', 'opposition'];
const MIN_I64 = -(2n ** 63n);
const MAX_I64 = 2n ** 63n - 1n;
const cmpText = (a, b) => Buffer.compare(Buffer.from(a, 'utf8'), Buffer.from(b, 'utf8'));

/** One caller-supplied recorded aspect file; no scientific coverage is certified. */
class LegacyAspectArchive {
  #reader;
  #sha256;
  constructor(path, expectedSha256, options) {
    if (typeof path !== 'string' || !path) throw new TypeError('path must be a nonempty string');
    if (typeof expectedSha256 !== 'string' || !/^[0-9a-fA-F]{64}$/.test(expectedSha256)) {
      throw new TypeError('expectedSha256 must contain 64 hexadecimal characters');
    }
    if (!options || options.assumeUtcPosix !== true) throw new TypeError('explicit assumeUtcPosix: true is required');
    this.#sha256 = expectedSha256.toLowerCase();
    this.#reader = new NativeAspectReader(path, this.#sha256, true);
  }
  getAspectsBetweenMicros(start, end, options = {}) {
    if (!this.#reader) throw new Error('reader is closed');
    if (typeof start !== 'bigint' || typeof end !== 'bigint') throw new TypeError('bounds must be bigint microseconds');
    if (start < MIN_I64 || end > MAX_I64 || start >= end) throw new RangeError('invalid i64 half-open interval');
    if (!options || typeof options !== 'object') throw new TypeError('options must be an object');
    const { bodyA, bodyB, aspect } = options;
    if ((bodyA === undefined) !== (bodyB === undefined)) throw new TypeError('supply both bodies or neither');
    if (bodyA !== undefined && (typeof bodyA !== 'string' || typeof bodyB !== 'string' ||
        !bodyA || !bodyB || bodyA.trim() !== bodyA || bodyB.trim() !== bodyB || bodyA === bodyB)) {
      throw new TypeError('body names must be distinct nonempty strings');
    }
    if (aspect !== undefined && !ASPECTS.includes(aspect)) throw new TypeError('unknown aspect type');
    const result = JSON.parse(this.#reader.betweenUs(start.toString(), end.toString(), bodyA, bodyB, aspect));
    if (!result || result.sha256 !== this.#sha256 || result.coverage_reviewed !== false ||
        result.time_interpretation !== 'assumed_utc_posix' || !Array.isArray(result.events) || result.events.length > 10000) {
      throw new Error('invalid native aspect response or coverage metadata');
    }
    const pair = bodyA === undefined ? null : [bodyA, bodyB].sort(cmpText);
    let previous = null;
    for (const event of result.events) {
      if (!event || typeof event.timestamp_us !== 'string' || !/^-?(0|[1-9][0-9]*)$/.test(event.timestamp_us) ||
          typeof event.body_a !== 'string' || typeof event.body_b !== 'string' || cmpText(event.body_a, event.body_b) >= 0 ||
          !ASPECTS.includes(event.aspect) || !Number.isSafeInteger(event.source_row) || event.source_row < 0 ||
          !Number.isSafeInteger(event.source_occurrence) || event.source_occurrence < 0) throw new Error('invalid native aspect event');
      const timestamp = BigInt(event.timestamp_us);
      if (timestamp.toString() !== event.timestamp_us || timestamp < start || timestamp >= end ||
          (pair && (event.body_a !== pair[0] || event.body_b !== pair[1])) ||
          (aspect !== undefined && event.aspect !== aspect)) throw new Error('native aspect event violates query');
      const key = [timestamp, event.body_a, event.body_b, ASPECTS.indexOf(event.aspect)];
      if (previous) {
        const order = key[0] < previous[0] ? -1 : key[0] > previous[0] ? 1 :
          cmpText(key[1], previous[1]) || cmpText(key[2], previous[2]) || key[3] - previous[3];
        if (order <= 0) throw new Error('native aspect events are duplicated or out of time order');
      }
      previous = key;
    }
    return result;
  }
  close() { this.#reader = null; }
}
/** A caller-supplied collection of recorded files; no scientific coverage is certified. */
class LegacyAspectCollection {
  #reader;
  #hashes;
  constructor(sources, options) {
    if (!options || options.assumeUtcPosix !== true) throw new TypeError('explicit assumeUtcPosix: true is required');
    if (!Array.isArray(sources) || sources.length < 1 || sources.length > 4096) throw new TypeError('collection requires 1 to 4096 sources');
    const hashes = new Set();
    const checked = sources.map((source) => {
      if (!source || typeof source.path !== 'string' || !source.path || typeof source.sha256 !== 'string' ||
          !/^[0-9a-fA-F]{64}$/.test(source.sha256)) throw new TypeError('each source needs a path and 64-character sha256');
      const sha256 = source.sha256.toLowerCase();
      if (hashes.has(sha256)) throw new TypeError('duplicate collection source digest');
      hashes.add(sha256);
      return { path: source.path, sha256 };
    });
    this.#hashes = [...hashes].sort(cmpText);
    this.#reader = new NativeAspectCollectionReader(checked, true);
  }
  classifyPairBetweenMicros(start, end, options) {
    if (!this.#reader) throw new Error('reader is closed');
    if (typeof start !== 'bigint' || typeof end !== 'bigint') throw new TypeError('bounds must be bigint microseconds');
    if (start < MIN_I64 || end > MAX_I64 || start >= end) throw new RangeError('invalid i64 half-open interval');
    if (!options || options.convention !== 'legacy_derived_opposites') throw new TypeError('explicit legacy_derived_opposites convention is required');
    const { bodyA, bodyB, aspect } = options;
    if (typeof bodyA !== 'string' || typeof bodyB !== 'string' || !bodyA || !bodyB ||
        bodyA.trim() !== bodyA || bodyB.trim() !== bodyB || bodyA === bodyB) throw new TypeError('body names must be distinct nonempty strings');
    if (!ASPECTS.includes(aspect)) throw new TypeError('unknown aspect type');
    const declared = this.#reader.declaredOpposition(bodyA, bodyB, start.toString(), end.toString());
    if (typeof declared !== 'boolean') throw new Error('invalid native relationship classification');
    if (aspect === 'opposition' && declared) return {
      classification:'declared_continuous_opposition', body_a:bodyA, body_b:bodyB,
      start_us:start.toString(), end_us:end.toString(), time_interpretation:'assumed_utc_posix', coverage_reviewed:false
    };
    return { classification:'recorded_events', result:this.getAspectsBetweenMicros(start, end, {bodyA,bodyB,aspect}) };
  }
  getAspectsBetweenMicros(start, end, options = {}) {
    if (!this.#reader) throw new Error('reader is closed');
    if (typeof start !== 'bigint' || typeof end !== 'bigint') throw new TypeError('bounds must be bigint microseconds');
    if (start < MIN_I64 || end > MAX_I64 || start >= end) throw new RangeError('invalid i64 half-open interval');
    if (!options || typeof options !== 'object') throw new TypeError('options must be an object');
    const { bodyA, bodyB, aspect } = options;
    if ((bodyA === undefined) !== (bodyB === undefined)) throw new TypeError('supply both bodies or neither');
    if (bodyA !== undefined && (typeof bodyA !== 'string' || typeof bodyB !== 'string' ||
        !bodyA || !bodyB || bodyA.trim() !== bodyA || bodyB.trim() !== bodyB || bodyA === bodyB)) {
      throw new TypeError('body names must be distinct nonempty strings');
    }
    if (aspect !== undefined && !ASPECTS.includes(aspect)) throw new TypeError('unknown aspect type');
    const result = JSON.parse(this.#reader.betweenUs(start.toString(), end.toString(), bodyA, bodyB, aspect));
    if (!result || !Array.isArray(result.source_sha256) || result.source_sha256.length !== this.#hashes.length ||
        result.source_sha256.some((hash, i) => hash !== this.#hashes[i]) || result.coverage_reviewed !== false ||
        result.time_interpretation !== 'assumed_utc_posix' || !Array.isArray(result.events) || result.events.length > 10000) {
      throw new Error('invalid native collection response or coverage metadata');
    }
    const pair = bodyA === undefined ? null : [bodyA, bodyB].sort(cmpText);
    const known = new Set(this.#hashes);
    let previous = null;
    for (const event of result.events) {
      if (!event || typeof event.timestamp_us !== 'string' || !/^-?(0|[1-9][0-9]*)$/.test(event.timestamp_us) ||
          typeof event.body_a !== 'string' || typeof event.body_b !== 'string' || cmpText(event.body_a, event.body_b) >= 0 ||
          !ASPECTS.includes(event.aspect)) throw new Error('invalid native aspect event');
      const timestamp = BigInt(event.timestamp_us);
      if (timestamp.toString() !== event.timestamp_us || timestamp < start || timestamp >= end ||
          (pair && (event.body_a !== pair[0] || event.body_b !== pair[1])) ||
          (aspect !== undefined && event.aspect !== aspect)) throw new Error('native aspect event violates query');
      const key = [timestamp, event.body_a, event.body_b, ASPECTS.indexOf(event.aspect)];
      if (previous) {
        const order = key[0] < previous[0] ? -1 : key[0] > previous[0] ? 1 :
          cmpText(key[1], previous[1]) || cmpText(key[2], previous[2]) || key[3] - previous[3];
        if (order <= 0) throw new Error('native aspect events are duplicated or out of time order');
      }
      previous = key;
      if (!Array.isArray(event.sources) || event.sources.length < 1 || event.sources.length > this.#hashes.length) {
        throw new Error('invalid native aspect provenance');
      }
      let previousHash = null;
      for (const source of event.sources) {
        if (!source || typeof source.sha256 !== 'string' || !known.has(source.sha256) ||
            !Number.isSafeInteger(source.source_row) || source.source_row < 0 ||
            !Number.isSafeInteger(source.source_occurrence) || source.source_occurrence < 0 ||
            (previousHash !== null && cmpText(source.sha256, previousHash) <= 0)) {
          throw new Error('invalid native aspect provenance');
        }
        previousHash = source.sha256;
      }
    }
    return result;
  }
  close() { this.#reader = null; }
}
/** Experimental caller-supplied compact archive; no scientific coverage is certified. */
class CompactAspectArchive {
  #reader;
  #sha256;
  constructor(path, expectedSha256, options) {
    if(typeof path!=='string'||!path)throw new TypeError('path must be a nonempty string');
    if(typeof expectedSha256!=='string'||!/^[0-9a-fA-F]{64}$/.test(expectedSha256))throw new TypeError('expectedSha256 must contain 64 hexadecimal characters');
    if(!options||options.assumeUtcPosix!==true)throw new TypeError('explicit assumeUtcPosix: true is required');
    this.#sha256=expectedSha256.toLowerCase();this.#reader=new NativeCompactAspectReader(path,this.#sha256,true);
  }
  getAspectsBetweenMicros(start,end,options={}) {
    if(!this.#reader)throw new Error('reader is closed');
    if(typeof start!=='bigint'||typeof end!=='bigint')throw new TypeError('bounds must be bigint microseconds');
    if(start<MIN_I64||end>MAX_I64||start>=end)throw new RangeError('invalid i64 half-open interval');
    if(!options||typeof options!=='object')throw new TypeError('options must be an object');
    const {bodyA,bodyB,aspect}=options;
    if((bodyA===undefined)!==(bodyB===undefined))throw new TypeError('supply both bodies or neither');
    if(bodyA!==undefined&&(typeof bodyA!=='string'||typeof bodyB!=='string'||!bodyA||!bodyB||bodyA.trim()!==bodyA||bodyB.trim()!==bodyB||bodyA===bodyB))throw new TypeError('body names must be distinct nonempty strings');
    if(aspect!==undefined&&!ASPECTS.includes(aspect))throw new TypeError('unknown aspect type');
    const result=JSON.parse(this.#reader.betweenUs(start.toString(),end.toString(),bodyA,bodyB,aspect));
    if(!result||result.sha256!==this.#sha256||result.coverage_reviewed!==false||result.accuracy_verified!==false||
        result.orb_windows_included!==false||result.source_generation_metadata_included!==false||result.time_interpretation!=='assumed_utc_posix'||
        !Array.isArray(result.source_sha256)||result.source_sha256.length<1||result.source_sha256.length>4096||
        !Array.isArray(result.events)||result.events.length>10000)throw new Error('invalid native compact response');
    const known=new Set();let prevHash=null;
    for(const h of result.source_sha256){if(typeof h!=='string'||!/^[0-9a-f]{64}$/.test(h)||(prevHash!==null&&cmpText(prevHash,h)>=0))throw new Error('invalid compact source catalog');known.add(h);prevHash=h;}
    const pair=bodyA===undefined?null:[bodyA,bodyB].sort(cmpText);let previous=null;
    for(const e of result.events){
      if(!e||typeof e.timestamp_us!=='string'||!/^-?(0|[1-9][0-9]*)$/.test(e.timestamp_us)||typeof e.body_a!=='string'||typeof e.body_b!=='string'||
          cmpText(e.body_a,e.body_b)>=0||!ASPECTS.includes(e.aspect)||typeof e.source_sha256!=='string'||!known.has(e.source_sha256)||
          !Number.isSafeInteger(e.source_row)||e.source_row<0||e.source_row>0xffffffff||!Number.isSafeInteger(e.source_occurrence)||e.source_occurrence<0||e.source_occurrence>65535)throw new Error('invalid compact event');
      const t=BigInt(e.timestamp_us);
      if(t.toString()!==e.timestamp_us||t<start||t>=end||(pair&&(e.body_a!==pair[0]||e.body_b!==pair[1]))||(aspect!==undefined&&e.aspect!==aspect))throw new Error('compact event violates query');
      const key=[t,e.body_a,e.body_b,ASPECTS.indexOf(e.aspect),e.source_sha256,e.source_row,e.source_occurrence];
      if(previous){const order=key[0]<previous[0]?-1:key[0]>previous[0]?1:cmpText(key[1],previous[1])||cmpText(key[2],previous[2])||key[3]-previous[3]||cmpText(key[4],previous[4])||key[5]-previous[5]||key[6]-previous[6];if(order<=0)throw new Error('compact events are duplicated or out of order');}
      previous=key;
    }
    return result;
  }
  close(){this.#reader=null;}
}
/** Experimental caller-supplied TT scan; neither accuracy nor coverage is certified. */
class TtCandidateReport {
  #reader;
  #sha256;
  constructor(path, expectedSha256, options) {
    if (typeof path !== 'string' || !path) throw new TypeError('path must be a nonempty string');
    if (typeof expectedSha256 !== 'string' || !/^[0-9a-fA-F]{64}$/.test(expectedSha256)) throw new TypeError('expectedSha256 must contain 64 hexadecimal characters');
    if (!options || options.allowUnreviewed !== true) throw new TypeError('explicit allowUnreviewed: true is required');
    this.#sha256 = expectedSha256.toLowerCase();
    this.#reader = new NativeTtCandidateReport(path, this.#sha256, true);
  }
  betweenTtJd(start, end, targetDegrees) {
    if (!this.#reader) throw new Error('reader is closed');
    if (!Number.isFinite(start) || !Number.isFinite(end) || !(1721059.5 <= start && start < end && end <= 2524958.5)) throw new RangeError('invalid Julian Date TT interval');
    if (targetDegrees !== undefined && ![0,60,90,120,180,240,270,300].includes(targetDegrees)) throw new TypeError('invalid directed target angle');
    const result = JSON.parse(this.#reader.betweenTtJd(start, end, targetDegrees));
    if (!result || result.sha256 !== this.#sha256 || result.time_scale !== 'TT' ||
        result.frame !== 'Swiss apparent geocentric true ecliptic of date' || result.accuracy_verified !== false ||
        result.coverage_certified !== false || result.safe_to_import !== false || result.file_use_not_independently_verified !== true ||
        !Array.isArray(result.candidates) || result.candidates.length > 10000) throw new Error('invalid native TT report response');
    const pairs={'uranus-neptune':'DE441 Uranus and Neptune system barycenters',
      'uranus-pluto':'DE441 Uranus and Pluto system barycenters','neptune-pluto':'DE441 Neptune and Pluto system barycenters'};
    const screens={
      '40d6437132c5f3559c528d101ac7a045f7c9fb27993055d7b8bdb6f398f67494':['uranus-neptune',660,'b81eda7567187fe165beff980eda289956955e5a48610f406f431b8c2c85c4fd',[261]],
      '0694335bcf6f4004f373748fcaa91a2e94e389f7a2c81fefe9e6e10933773d10':['uranus-pluto',634,'4f4e6ac9919b9eabbffc4ba421676723b805a68e2c4acfb14c149678b9628970',[]],
      'fc4e58c61aa2702005e1dfcb580256d1250d3c31faf100e7ad8d1d999eade498':['neptune-pluto',584,'e49149f7be616750f2ea6a19b947540bc97d51267050f010323805c5d9f26333',[]],
    };
    const binding=Object.hasOwn(screens,this.#sha256)?screens[this.#sha256]:null;
    if (!Object.hasOwn(pairs,result.pair) || result.targets!==pairs[result.pair] ||
        (binding && result.pair!==binding[0])) throw new Error('invalid native TT pair identity');
    let previous=-1;
    for (const candidate of result.candidates) {
      if (!candidate || !Number.isInteger(candidate.candidate_index) || candidate.candidate_index<=previous || candidate.candidate_index>=100000)
        throw new Error('invalid native TT candidate index');
      if (![0,60,90,120,180,240,270,300].includes(candidate.target_degrees) ||
          (targetDegrees!==undefined && candidate.target_degrees!==targetDegrees) ||
          !Number.isFinite(candidate.start_jd_tt) || !Number.isFinite(candidate.end_jd_tt) ||
          !(1721059.5<=candidate.start_jd_tt && candidate.start_jd_tt<candidate.end_jd_tt && candidate.end_jd_tt<=2524958.5) ||
          candidate.start_jd_tt>=end || candidate.end_jd_tt<start) throw new Error('native TT candidate violates query');
      const index=candidate.candidate_index,screen=candidate.solar_screen;previous=index;
      if (!screen || typeof screen!=='object' || Object.keys(screen).sort().join(',')!==
          'evidence_sha256,limb_guard_arcsec,physical_occultation_verified,scope,status' ||
          screen.physical_occultation_verified!==false) throw new Error('invalid native solar screening');
      if (binding) {
        const status=binding[3].includes(index)?'solar_projection_needs_review':'unreviewed_no_solar_flag';
        if (index>=binding[1]||screen.status!==status||screen.scope!=='candidate_midpoint'||screen.evidence_sha256!==binding[2]||screen.limb_guard_arcsec!==30)
          throw new Error('invalid digest-bound solar screening');
      } else if (screen.status!=='unavailable'||screen.scope!==null||screen.evidence_sha256!==null||screen.limb_guard_arcsec!==null) {
        throw new Error('solar screening is unavailable for this scan');
      }
    }
    return result;
  }
  close() { this.#reader = null; }
}
module.exports = { VirgoStarsEvents, LegacyAspectArchive, LegacyAspectCollection, CompactAspectArchive, TtCandidateReport };
