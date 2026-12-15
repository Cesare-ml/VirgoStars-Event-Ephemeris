// SPDX-License-Identifier: CPAL-1.0. Powered by VirgoStars: https://www.virgostars.it/
/** POSIX UTC microseconds and source IDs are decimal strings to preserve precision. */
export interface RecordedSynod {
  body: string;
  source_id: string | null;
  cycle_start_us: string | null;
  next_cycle_start_us: string | null;
  phase_thresholds_us: string[] | null;
  phase: { code: string | null; started_at_us: string | null; status: string };
  coverage: { status: 'unreviewed'; warnings: string[] };
}
export interface SynodSnapshot {
  requested_at_us: string;
  dataset: { id: null; sha256: string; format: 'VSEPH-P0'; coverage_certified: false };
  synods: Record<string, RecordedSynod>;
  new_moon: RecordedSynod | null;
}
/** Experimental read-only P0 reader. The caller supplies the archive and its trusted SHA-256. */
export class VirgoStarsEvents {
  constructor(path: string, expectedSha256: string);
  getSynodsAtMicros(instant: bigint): SynodSnapshot;
  close(): void;
}

export type LegacyAspectKind = 'conjunction' | 'sextile' | 'square' | 'trine' | 'opposition';
export interface RecordedLegacyAspect {
  timestamp_us: string;
  body_a: string;
  body_b: string;
  aspect: LegacyAspectKind;
  source_row: number;
  source_occurrence: number;
}
export interface LegacyAspectResult {
  sha256: string;
  coverage_reviewed: false;
  time_interpretation: 'assumed_utc_posix';
  events: RecordedLegacyAspect[];
}
export type LegacyAspectFilter = { aspect?: LegacyAspectKind } & (
  { bodyA: string; bodyB: string } | { bodyA?: never; bodyB?: never }
);
/** One authenticated legacy file. The supplied UTC/POSIX interpretation is unverified. */
export class LegacyAspectArchive {
  constructor(path: string, expectedSha256: string, options: { assumeUtcPosix: true });
  getAspectsBetweenMicros(start: bigint, end: bigint, options?: LegacyAspectFilter): LegacyAspectResult;
  close(): void;
}

export interface LegacyAspectSource { path: string; sha256: string; }
export interface LegacyAspectProvenance { sha256: string; source_row: number; source_occurrence: number; }
export interface GroupedLegacyAspect {
  timestamp_us: string;
  body_a: string;
  body_b: string;
  aspect: LegacyAspectKind;
  sources: LegacyAspectProvenance[];
}
export interface LegacyAspectCollectionResult {
  source_sha256: string[];
  coverage_reviewed: false;
  time_interpretation: 'assumed_utc_posix';
  events: GroupedLegacyAspect[];
}
/** A caller assertion under the legacy convention; no source coverage is established. */
export type ClassifiedLegacyAspect =
  | { classification: 'declared_continuous_opposition'; body_a: string; body_b: string;
      start_us: string; end_us: string; time_interpretation: 'assumed_utc_posix'; coverage_reviewed: false }
  | { classification: 'recorded_events'; result: LegacyAspectCollectionResult };
/** Groups exact recorded keys across explicit local files; no coverage is certified. */
export class LegacyAspectCollection {
  constructor(sources: LegacyAspectSource[], options: { assumeUtcPosix: true });
  getAspectsBetweenMicros(start: bigint, end: bigint, options?: LegacyAspectFilter): LegacyAspectCollectionResult;
  classifyPairBetweenMicros(start: bigint, end: bigint, options: { bodyA: string; bodyB: string;
    aspect: LegacyAspectKind; convention: 'legacy_derived_opposites' }): ClassifiedLegacyAspect;
  close(): void;
}

export interface CompactRecordedAspect {
  timestamp_us: string; body_a: string; body_b: string; aspect: LegacyAspectKind;
  source_sha256: string; source_row: number; source_occurrence: number;
}
export interface CompactAspectResult {
  sha256: string; source_sha256: string[]; coverage_reviewed: false; accuracy_verified: false;
  orb_windows_included: false; source_generation_metadata_included: false;
  time_interpretation: 'assumed_utc_posix'; events: CompactRecordedAspect[];
}
/** Experimental authenticated VSE-AS01 file; data and coverage are not bundled or certified. */
export class CompactAspectArchive {
  constructor(path: string, expectedSha256: string, options: { assumeUtcPosix: true });
  getAspectsBetweenMicros(start: bigint, end: bigint, options?: LegacyAspectFilter): CompactAspectResult;
  close(): void;
}

/** Directed aspect angle of the first named body minus the second, in degrees. */
export type TtDirectedAngle = 0 | 60 | 90 | 120 | 180 | 240 | 270 | 300;
export type TtOuterPair = 'uranus-neptune' | 'uranus-pluto' | 'neptune-pluto';
/** Experimental midpoint screening; it never certifies event accuracy or visibility. */
export type TtSolarScreen =
  | { status: 'unavailable'; scope: null; evidence_sha256: null; limb_guard_arcsec: null; physical_occultation_verified: false }
  | { status: 'solar_projection_needs_review' | 'unreviewed_no_solar_flag'; scope: 'candidate_midpoint';
      evidence_sha256: string; limb_guard_arcsec: 30; physical_occultation_verified: false };
export interface TtCandidate {
  target_degrees: TtDirectedAngle; start_jd_tt: number; end_jd_tt: number;
  start_residual_degrees: number; end_residual_degrees: number;
  candidate_index: number; solar_screen: TtSolarScreen;
}
export interface TtCandidateResult {
  sha256: string; time_scale: 'TT'; pair: TtOuterPair; frame: 'Swiss apparent geocentric true ecliptic of date'; targets: string;
  accuracy_verified: false; coverage_certified: false; safe_to_import: false;
  file_use_not_independently_verified: true; producer_swiss_version: string;
  producer_observed_kernel_sha256: string; scan_start_jd_tt: number; scan_end_jd_tt: number;
  scan_step_days: number; exact_zero_samples: number; limitations: string; candidates: TtCandidate[];
}
/** Unreviewed caller-supplied research scan, not a released dataset. */
export class TtCandidateReport {
  constructor(path: string, expectedSha256: string, options: { allowUnreviewed: true });
  betweenTtJd(start: number, end: number, targetDegrees?: TtDirectedAngle): TtCandidateResult;
  close(): void;
}

export type Chiron675Model = 'ASTORB' | 'MPCORB' | 'MPC_CUSTOM';
export type Chiron675Partner = 'Moon' | 'true Node' | 'true Node Sud';
export interface Chiron675Candidate {
  model: Chiron675Model; body: Chiron675Partner; directed_target_deg: TtDirectedAngle;
  start_jd_tt: number; end_jd_tt: number; start_residual_deg: number; end_residual_deg: number;
  source_candidate_index: number; source_bracket_index: number;
}
export interface Chiron675Result {
  sha256: string; report_kind: 'CHIRON_675_REFINED_GRID_CANDIDATES_NOT_VALIDATION' | 'CHIRON_675_MPC_FIT_AND_PROPAGATOR_DIAGNOSTIC_NOT_VALIDATION';
  time_scale: 'TT'; observer: 'Earth geocenter'; frame: 'mixed-provider apparent ecliptic of date; conventions not fully reconciled';
  directed_quantity: 'Chiron longitude minus partner longitude'; candidate_semantics: 'sampled sign-change bracket, not a validated event';
  accuracy_verified: false; coverage_certified: false; safe_to_import: false; file_use_not_independently_verified: true;
  candidates: Chiron675Candidate[];
}
/** Caller-supplied unreviewed research summary; no dataset or event is certified. */
export class Chiron675Report {
  constructor(path: string, expectedSha256: string, options: { allowUnreviewed: true });
  betweenTtJd(start: number, end: number, options?: { model?: Chiron675Model; body?: Chiron675Partner; targetDegrees?: TtDirectedAngle }): Chiron675Result;
  close(): void;
}

export type TtMvpBody = 'Sun' | 'Moon' | 'Mercury' | 'Venus' | 'Mars' | 'Jupiter' |
  'Saturn' | 'Uranus' | 'Neptune' | 'Pluto' | 'true Node' | 'true Node Sud' | 'osc. Apogee' | 'osc. Perigee';
export interface TtAspectDatasetStatus {
  manifest_sha256: string;
  time_scale: 'TT';
  accuracy_verified: false;
  coverage_certified: false;
  safe_to_import: false;
}
export interface TtAspectDatasetAudit extends TtAspectDatasetStatus {
  start_year: number;
  end_year: number;
  years: number;
  records: number;
  solar_review: number;
  near_tangency: number;
}
export interface TtMvpAspect {
  body_a: TtMvpBody;
  body_b: TtMvpBody;
  aspect: LegacyAspectKind;
  target_degrees: TtDirectedAngle;
  start_jd_tt: number;
  end_jd_tt: number;
  solar_review: boolean;
  near_tangency: boolean;
}
export interface TtAspectDatasetResult extends TtAspectDatasetStatus {
  provider: { engine: string; version: string; addon_sha256: string; wrapper_sha256: string;
    kernel_sha256: string; frame: string; kernel_use_independently_traced: false };
  continuous_oppositions: [TtMvpBody, TtMvpBody][];
  events: TtMvpAspect[];
}
export type TtMvpAspectFilter = { targetDegrees?: TtDirectedAngle } &
  ({ bodyA: TtMvpBody; bodyB: TtMvpBody } | { bodyA?: never; bodyB?: never });
/** Authenticated numerical TT brackets. Use a digest from a trusted manifest record. */
export class TtAspectDataset {
  constructor(directory: string, expectedSha256: string, options: { allowUnreviewed: true });
  static openBundled(expectedSha256: string, options: { allowUnreviewed: true }): TtAspectDataset;
  verifyAll(): TtAspectDatasetAudit;
  /** Matches bracket starts in [start, end); directed target follows canonical output order. */
  betweenTtJd(start: number, end: number, options?: TtMvpAspectFilter): TtAspectDatasetResult;
  /** First start strictly after at. The events array has zero or one entry. */
  nextTtJd(at: number, filter?: TtMvpAspectFilter): TtAspectDatasetResult;
  /** Last start strictly before at. The events array has zero or one entry. */
  previousTtJd(at: number, filter?: TtMvpAspectFilter): TtAspectDatasetResult;
  close(): void;
}

export type TtEventFamily = 'ingress' | 'station' | 'lunar_phase' | 'synod_phase' | 'apsis_conjunction'
  | 'speed_peak' | 'latitude_synod_phase';
export type TtMotionDirection = 'direct' | 'retrograde';
export type TtEvent = { body: TtMvpBody; start_jd_tt: number; end_jd_tt: number } & (
  | { family: 'ingress'; sign_index: number; motion_after: TtMotionDirection }
  | { family: 'station'; motion_after: TtMotionDirection }
  | { family: 'lunar_phase'; phase: 'new_moon' | 'first_quarter' | 'full_moon' | 'last_quarter';
      elongation_degrees: 0 | 90 | 180 | 270; cycle_stage: 'CRESC1' | 'CRESC2' | 'CAL1' | 'CAL2' }
  | { family: 'synod_phase'; phase: 'D1' | 'R2' | 'R3' | 'D4' }
  | { family: 'apsis_conjunction'; series_start_jd_tt: number; series_index: number; series_size: number }
  | { family: 'speed_peak'; direction: TtMotionDirection; speed_degrees_per_day: number;
      solar_review_status: 'horizons_outside_limits' | 'unreviewed' }
  | { family: 'latitude_synod_phase'; phase: 'D1' | 'R2' | 'R3' | 'D4'; cycle_start_jd_tt: number }
);
export interface TtEventDatasetAudit extends TtAspectDatasetStatus {
  aspects_sha256: string;
  start_year: number;
  end_year: number;
  years: number;
  records: number;
  families: Record<Exclude<TtEventFamily, 'speed_peak' | 'latitude_synod_phase'>, number>
    & Partial<Record<'speed_peak' | 'latitude_synod_phase', number>>;
}
export interface TtEventDatasetResult extends TtAspectDatasetStatus {
  aspects_sha256: string;
  provider: TtAspectDatasetResult['provider'];
  events: TtEvent[];
}
export type TtEventFilter = { body?: TtMvpBody; family?: TtEventFamily };
export class TtEventDataset {
  constructor(directory: string, expectedSha256: string, options: { allowUnreviewed: true });
  static openBundled(expectedSha256: string, options: { allowUnreviewed: true }): TtEventDataset;
  verifyAll(): TtEventDatasetAudit;
  betweenTtJd(start: number, end: number, filter?: TtEventFilter): TtEventDatasetResult;
  /** First start strictly after at. The events array has zero or one entry. */
  nextTtJd(at: number, filter?: TtEventFilter): TtEventDatasetResult;
  /** Last start strictly before at. The events array has zero or one entry. */
  previousTtJd(at: number, filter?: TtEventFilter): TtEventDatasetResult;
  /** Open the aspect archive whose manifest hash is stored in this catalog. */
  openAspects(directory?: string): TtAspectDataset;
  moonRecovery(query:TtMoonRecoveryQuery): TtMoonRecoveryResult;
  close(): void;
}

export type TtRange = {start_jd_tt: number; end_jd_tt: number};
export type TtMoonRecoveryQuery = TtRange & {family: 'lunar_phase' | 'ingress'};
export interface TtMoonRecoveryResult extends TtAspectDatasetStatus {
  format: 'VSE-MR01';
  source_p0_sha256: string;
  family: 'lunar_phase' | 'ingress';
  mode: 'missing_cycles' | 'replace_full_stream';
  windows_jd_tt: Array<[number,number]>;
  events: Array<Extract<TtEvent, {family: 'lunar_phase' | 'ingress'}>>;
}
type ChironFamily = Exclude<TtEventFamily,'lunar_phase' | 'apsis_conjunction'> | 'aspect';
type EclipseKind = 'partial' | 'annular' | 'total' | 'hybrid' | 'penumbral';
export type SupplementFamily = ChironFamily | 'solar_eclipse' | 'lunar_eclipse';
export type TtSupplementQuery = (TtRange | {next: number} | {previous: number}) & {
  family?: SupplementFamily; body?: 'Chiron' | 'Sun' | 'Moon'; body_b?: TtMvpBody;
  kind?: EclipseKind; target_degrees?: TtDirectedAngle; reference_within_limits?: boolean;
  original_reference_within_limits?: boolean; kind_changed?: boolean;
};
/** Evidence supplied by the reconciled 1.4.0 supplement. */
export interface TtReconciliation {
  method: 'swiss' | 'horizons_171' | 'de441_shadow';
  diagnosis?: 'chiron_state_sensitive' | 'swiss_kernel_sensitive' | 'acceleration_model_sensitive';
  swiss_jd_tt?: number;
  swiss_delta_seconds?: number;
  midpoint_arcsec?: number;
  speed_error_deg_per_day?: number;
  original_kind?: EclipseKind;
  maximum_error_seconds?: number;
  max_contact_error_seconds?: number;
  nasa_kind_matches?: boolean;
  original_swiss_failure_reasons?: string[];
  swiss_failure_reasons?: string[];
  solar_disk_sensitive?: boolean;
  fine_grid_rate_jd_tt?: number;
  fine_grid_position_extremum?: {start_jd_tt: number; end_jd_tt: number};
}
export type TtSupplementEvent = TtRange & {
  reference_within_limits: boolean;
  original_reference_within_limits?: boolean;
  source_index?: number;
  reconciliation?: TtReconciliation;
} & (
  | {body: 'Chiron'} & (
      | {family:'ingress'; sign_index:number; motion_after:TtMotionDirection}
      | {family:'station'; motion_after:TtMotionDirection}
      | {family:'speed_peak'; direction:TtMotionDirection; speed_degrees_per_day:number}
      | {family:'synod_phase'; phase:'D1'|'R2'|'R3'|'D4'}
      | {family:'latitude_synod_phase'; phase:'D1'|'R2'|'R3'|'D4'; cycle_start_jd_tt:number}
      | {family:'aspect'; body_b:TtMvpBody; aspect:string; target_degrees:TtDirectedAngle})
  | {family:'solar_eclipse'; body:'Sun'; kind:Exclude<EclipseKind,'penumbral'>;
      central:boolean; contacts_jd_tt:Record<string,number>}
  | {family:'lunar_eclipse'; body:'Moon'; kind:'penumbral'|'partial'|'total';
      umbral_magnitude:number; penumbral_magnitude:number; contacts_jd_tt:Record<string,number>}
);
export interface TtSupplementInfo {
  revision?: '1.4.0';
  original_sha256?: string;
  comparison_sha256?: Record<string, string>;
  holdouts_sha256?: string;
  original_holdouts?: number;
  reclassifications?: number;
  checks?: Record<TtReconciliation['method'], number>;
  format:'VSE-TS01'; time_scale:'TT'; supplement_sha256:string; records:number;
  years_inclusive:Record<'Chiron'|'eclipses',[number,number]>;
  accuracy_verified:false; coverage_certified:false; safe_to_import:false;
  source_sha256:Record<string,string>; families:Record<SupplementFamily,number>;
  within_swiss_limits:Record<SupplementFamily,number>; license:string; attribution:string;
}
export class TtSupplement {
  constructor(bytes:Uint8Array, options:{allowUnreviewed:true});
  info():TtSupplementInfo;
  query(query:TtSupplementQuery):TtSupplementInfo & {events:TtSupplementEvent[]};
  close():void;
}
