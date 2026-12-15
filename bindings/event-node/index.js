// SPDX-License-Identifier: CPAL-1.0
// Powered by VirgoStars — https://www.virgostars.it/
'use strict';
const { NativeReader, NativeAspectReader, NativeAspectCollectionReader, NativeCompactAspectReader, NativeTtCandidateReport, NativeChiron675Report, NativeTtAspectDataset, NativeTtEventDataset, NativeTtSupplement } = require('./native/virgostars_events.node');
const { join, resolve } = require('node:path');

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
/** Experimental caller-supplied Chiron research summary; no event or coverage is certified. */
class Chiron675Report {
  #reader;
  #sha256;
  constructor(path, expectedSha256, options) {
    if(typeof path!=='string'||!path)throw new TypeError('path must be a nonempty string');
    if(typeof expectedSha256!=='string'||!/^[0-9a-fA-F]{64}$/.test(expectedSha256))throw new TypeError('expectedSha256 must contain 64 hexadecimal characters');
    if(!options||options.allowUnreviewed!==true)throw new TypeError('explicit allowUnreviewed: true is required');
    this.#sha256=expectedSha256.toLowerCase();
    if(!Object.hasOwn(CHIRON_REPORTS,this.#sha256))throw new TypeError('unsupported research report digest');
    this.#reader=new NativeChiron675Report(path,this.#sha256,true);
  }
  betweenTtJd(start,end,options={}){
    if(!this.#reader)throw new Error('reader is closed');
    if(!Number.isFinite(start)||!Number.isFinite(end)||!(1967598.5<=start&&start<end&&end<=1967601.5))throw new RangeError('invalid Julian Date TT interval');
    if(!options||typeof options!=='object'||Array.isArray(options)||Object.keys(options).some(k=>!['model','body','targetDegrees'].includes(k)))throw new TypeError('invalid filter options');
    const {model,body,targetDegrees}=options;
    if(model!==undefined&&!['ASTORB','MPCORB','MPC_CUSTOM'].includes(model))throw new TypeError('invalid model filter');
    if(body!==undefined&&!['Moon','true Node','true Node Sud'].includes(body))throw new TypeError('invalid body filter');
    if(targetDegrees!==undefined&&![0,60,90,120,180,240,270,300].includes(targetDegrees))throw new TypeError('invalid directed angle');
    const result=JSON.parse(this.#reader.betweenTtJd(start,end,model,body,targetDegrees));
    const [kind,models]=CHIRON_REPORTS[this.#sha256];
    if(!result||result.sha256!==this.#sha256||result.report_kind!==kind||result.time_scale!=='TT'||result.observer!=='Earth geocenter'||
       result.frame!=='mixed-provider apparent ecliptic of date; conventions not fully reconciled'||
       result.directed_quantity!=='Chiron longitude minus partner longitude'||result.candidate_semantics!=='sampled sign-change bracket, not a validated event'||
       result.accuracy_verified!==false||result.coverage_certified!==false||result.safe_to_import!==false||
       result.file_use_not_independently_verified!==true||!Array.isArray(result.candidates)||result.candidates.length>4)throw new Error('invalid native Chiron report');
    let previous=null;
    for(const c of result.candidates){
      if(!c||!models.includes(c.model)||!['Moon','true Node','true Node Sud'].includes(c.body)||![0,60,90,120,180,240,270,300].includes(c.directed_target_deg)||
         (model!==undefined&&c.model!==model)||(body!==undefined&&c.body!==body)||(targetDegrees!==undefined&&c.directed_target_deg!==targetDegrees)||
         ![c.start_jd_tt,c.end_jd_tt,c.start_residual_deg,c.end_residual_deg].every(Number.isFinite)||
         !(1967598.5<=c.start_jd_tt&&c.start_jd_tt<c.end_jd_tt&&c.end_jd_tt<=1967601.5&&c.end_jd_tt-c.start_jd_tt===0.125&&c.start_jd_tt<end&&c.end_jd_tt>=start)||
         !((c.start_residual_deg<0&&c.end_residual_deg>0)||(c.start_residual_deg>0&&c.end_residual_deg<0))||Math.abs(c.start_residual_deg-c.end_residual_deg)>=180||
         !Number.isInteger(c.source_candidate_index)||c.source_candidate_index<0||c.source_candidate_index>=16||
         !Number.isInteger(c.source_bracket_index)||c.source_bracket_index<0||c.source_bracket_index>=8)throw new Error('invalid native candidate');
      const key=[c.start_jd_tt,c.model,c.body,c.directed_target_deg];
      if(previous&&(key[0]<previous[0]||(key[0]===previous[0]&&(cmpText(key[1],previous[1])||cmpText(key[2],previous[2])||key[3]-previous[3])<=0)))throw new Error('duplicate or unordered candidate');
      previous=key;
    }
    return result;
  }
  close(){this.#reader=null;}
}
const CHIRON_REPORTS={
  'e8a1951ced2e2d5297ef162be7fd2f64653d057906847fa363a781d974b7c89b':['CHIRON_675_REFINED_GRID_CANDIDATES_NOT_VALIDATION',['ASTORB','MPCORB']],
  'f5223f31839ae0bb1c8e72dd03dec4ad2d817af1ca5a96e4ba586d8524bb4aac':['CHIRON_675_MPC_FIT_AND_PROPAGATOR_DIAGNOSTIC_NOT_VALIDATION',['MPC_CUSTOM']],
};
function validateTtDatasetAccess(expectedSha256, options) {
  if (options?.allowUnreviewed !== true) throw new TypeError('explicit allowUnreviewed: true is required');
  if (typeof expectedSha256 !== 'string' || !/^[a-fA-F0-9]{64}$/.test(expectedSha256)) {
    throw new TypeError('expectedSha256 must contain 64 hexadecimal characters');
  }
  return expectedSha256.toLowerCase();
}

function decodeTtDataset(raw, expectedSha256) {
  const data = JSON.parse(raw);
  if (!data || data.manifest_sha256 !== expectedSha256 || data.time_scale !== 'TT'
      || data.accuracy_verified !== false || data.coverage_certified !== false || data.safe_to_import !== false) {
    throw new Error('invalid native TT dataset response');
  }
  return data;
}

function validateDirectedTarget(targetDegrees) {
  if (targetDegrees !== undefined && ![0, 60, 90, 120, 180, 240, 270, 300].includes(targetDegrees)) {
    throw new TypeError('invalid directed target');
  }
}

class TtAspectDataset {
  #reader;
  #sha256;

  constructor(directory, expectedSha256, options) {
    this.#sha256 = validateTtDatasetAccess(expectedSha256, options);
    this.#reader = new NativeTtAspectDataset(directory, this.#sha256, true);
  }

  static openBundled(expectedSha256, options) {
    return new TtAspectDataset(join(__dirname, 'data', 'aspect-mvp'), expectedSha256, options);
  }

  verifyAll() {
    if (!this.#reader) throw new Error('TtAspectDataset is closed');
    return decodeTtDataset(this.#reader.verifyAll(), this.#sha256);
  }

  betweenTtJd(start, end, { bodyA, bodyB, targetDegrees } = {}) {
    if (!this.#reader) throw new Error('TtAspectDataset is closed');
    if (!Number.isFinite(start) || !Number.isFinite(end)) throw new TypeError('expected numerical JD TT bounds');
    validateDirectedTarget(targetDegrees);
    return decodeTtDataset(this.#reader.betweenTtJd(start, end, bodyA, bodyB, targetDegrees), this.#sha256);
  }

  #navigate(method, at, { bodyA, bodyB, targetDegrees }) {
    if (!Number.isFinite(at)) throw new TypeError('expected a numerical JD TT instant');
    if (!this.#reader) throw new Error('TtAspectDataset is closed');
    validateDirectedTarget(targetDegrees);
    return decodeTtDataset(this.#reader[method](at, bodyA, bodyB, targetDegrees), this.#sha256);
  }

  nextTtJd(at, filter = {}) {
    return this.#navigate('nextTtJd', at, filter);
  }

  previousTtJd(at, filter = {}) {
    return this.#navigate('previousTtJd', at, filter);
  }

  close() {
    this.#reader = null;
  }
}

class TtEventDataset {
  #reader;
  #sha256;
  #directory;

  constructor(directory, expectedSha256, options) {
    this.#sha256 = validateTtDatasetAccess(expectedSha256, options);
    this.#directory = resolve(directory);
    this.#reader = new NativeTtEventDataset(this.#directory, this.#sha256, true);
  }

  static openBundled(expectedSha256, options) {
    return new TtEventDataset(join(__dirname, 'data', 'event-mvp'), expectedSha256, options);
  }

  #activeReader() {
    if (!this.#reader) throw new Error('TtEventDataset is closed');
    return this.#reader;
  }

  verifyAll() {
    return decodeTtDataset(this.#activeReader().verifyAll(), this.#sha256);
  }

  betweenTtJd(start, end, { body, family } = {}) {
    if (!Number.isFinite(start) || !Number.isFinite(end)) throw new TypeError('expected numerical JD TT bounds');
    return decodeTtDataset(this.#activeReader().betweenTtJd(start, end, body, family), this.#sha256);
  }

  moonRecovery(query) {
    return decodeTtDataset(this.#activeReader().moonRecovery(encodeSelection(query)), this.#sha256);
  }

  openAspects(directory = join(this.#directory, '..', 'aspect-mvp')) {
    return new TtAspectDataset(directory, this.#activeReader().aspectsSha256(), { allowUnreviewed: true });
  }

  #navigate(method, at, { body, family }) {
    if (!Number.isFinite(at)) throw new TypeError('expected a numerical JD TT instant');
    return decodeTtDataset(this.#activeReader()[method](at, body, family), this.#sha256);
  }

  nextTtJd(at, filter = {}) {
    return this.#navigate('nextTtJd', at, filter);
  }

  previousTtJd(at, filter = {}) {
    return this.#navigate('previousTtJd', at, filter);
  }

  close() {
    this.#reader = null;
  }
}

function encodeSelection(query) {
  if (!query || typeof query !== 'object' || Array.isArray(query)) throw new TypeError('expected query object');
  for (const value of Object.values(query)) {
    if (!['boolean', 'string', 'number'].includes(typeof value)
        || (typeof value === 'number' && !Number.isFinite(value))) throw new TypeError('invalid filter');
  }
  return JSON.stringify(query);
}

class TtSupplement {
  #reader;
  constructor(bytes, options) {
    if (options?.allowUnreviewed !== true) throw new TypeError('explicit allowUnreviewed: true is required');
    if (!(bytes instanceof Uint8Array)) throw new TypeError('expected gzip bytes');
    this.#reader = new NativeTtSupplement(bytes, true);
  }
  #activeReader() {
    if (!this.#reader) throw new Error('TtSupplement is closed');
    return this.#reader;
  }
  info() { return JSON.parse(this.#activeReader().info()); }
  query(query) { return JSON.parse(this.#activeReader().query(encodeSelection(query))); }
  close() { this.#reader = null; }
}

module.exports = {
  TtSupplement,
  VirgoStarsEvents, LegacyAspectArchive, LegacyAspectCollection, CompactAspectArchive,
  TtCandidateReport, Chiron675Report, TtAspectDataset, TtEventDataset,
};
