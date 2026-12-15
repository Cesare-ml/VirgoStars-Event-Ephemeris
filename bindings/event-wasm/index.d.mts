/*
 * Common Public Attribution License Version 1.0 (CPAL-1.0).
 * Original Developer: Cesare-ml (VirgoStars project).
 * Copyright (c) 2026 Cesare-ml. All Rights Reserved.
 * See LICENSE, Exhibits A/B and NOTICE; provided AS IS.
 * Attribution: Powered by VirgoStars — https://www.virgostars.it/
 */
export type LegacyAspectKind = 'conjunction' | 'sextile' | 'square' | 'trine' | 'opposition';
export type TtDirectedAngle = 0 | 60 | 90 | 120 | 180 | 240 | 270 | 300;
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
export interface TtAspectDataset extends TtReader<TtAspectDatasetResult, TtMvpAspectFilter, TtAspectDatasetAudit> {}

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
export interface TtEventDataset extends TtReader<TtEventDatasetResult, TtEventFilter, TtEventDatasetAudit> {
  openAspects(): TtAspectDataset;
  moonRecovery(query: { start_jd_tt: number; end_jd_tt: number; family: 'lunar_phase' | 'ingress' }): MoonRecoveryResult;
}

export interface MoonRecoveryResult extends TtAspectDatasetStatus {
  format: 'VSE-MR01';
  source_p0_sha256: string;
  mode: 'missing_cycles' | 'replace_full_stream';
  family: 'lunar_phase' | 'ingress';
  windows_jd_tt: [number, number][];
  events: TtEvent[];
}

interface TtReader<Result, Filter, Audit> {
  verifyAll(): Audit;
  betweenTtJd(start: number, end: number, filter?: Filter): Result;
  nextTtJd(at: number, filter?: Filter): Result;
  previousTtJd(at: number, filter?: Filter): Result;
  close(): void;
}

export type SupplementFamily = Exclude<TtEventFamily, 'lunar_phase' | 'apsis_conjunction'> |
  'aspect' | 'solar_eclipse' | 'lunar_eclipse';
type EclipseKind = 'partial' | 'annular' | 'total' | 'hybrid' | 'penumbral';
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
export type SupplementQuery = {
  family?: SupplementFamily; body?: 'Chiron' | 'Sun' | 'Moon'; body_b?: TtMvpBody;
  kind?: EclipseKind;
  target_degrees?: TtDirectedAngle; reference_within_limits?: boolean;
  original_reference_within_limits?: boolean; kind_changed?: boolean;
} & (
  | { start_jd_tt: number; end_jd_tt: number; next?: never; previous?: never }
  | { start_jd_tt?: never; end_jd_tt?: never; next: number; previous?: never }
  | { start_jd_tt?: never; end_jd_tt?: never; next?: never; previous: number }
);
export interface SupplementInfo {
  revision?: '1.4.0';
  original_sha256?: string;
  comparison_sha256?: Record<string, string>;
  holdouts_sha256?: string;
  original_holdouts?: number;
  reclassifications?: number;
  checks?: Record<TtReconciliation['method'], number>;
  format: 'VSE-TS01';
  supplement_sha256: string;
  time_scale: 'TT';
  accuracy_verified: false;
  coverage_certified: false;
  safe_to_import: false;
  records: number;
  [metadata: string]: unknown;
}
export interface SupplementRow {
  reference_within_limits: boolean;
  original_reference_within_limits?: boolean;
  source_index?: number;
  reconciliation?: TtReconciliation;
  kind?: EclipseKind;
  family: SupplementFamily;
  body: 'Chiron' | 'Sun' | 'Moon';
  start_jd_tt: number;
  end_jd_tt: number;
  [field: string]: unknown;
}
export interface Supplement {
  info(): SupplementInfo;
  query(query: SupplementQuery): SupplementInfo & {events: SupplementRow[]};
  close(): void;
}
export interface EventWasm {
  openEvents(expectedSha256: string, options: {allowUnreviewed: true}): TtEventDataset;
  openAspects(expectedSha256: string, options: {allowUnreviewed: true}): TtAspectDataset;
  openSupplement(bytes: Uint8Array, options: {allowUnreviewed: true}): Supplement;
}
export type ReadCatalogFile = (name: string, maxBytes: number) => Uint8Array;
export function loadEventWasm(bytes: BufferSource | WebAssembly.Module, readFile?: ReadCatalogFile): Promise<EventWasm>;
export function browserFileSource(files: Iterable<File>): ReadCatalogFile;
