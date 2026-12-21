// Loads public/data.json, which build/project_data.py writes from validated results only.
export interface Claim { id: string; text: string; display_values: string[] }
export interface ModelResult { predicted_additions: number; error_pp: number }
export interface ProjectRow { project: string; found_by_100: number; observed_additions: number; predicted_additions: number }
// AMENDMENT-3: 20 database-free runs of hpack and hyperlink, and the post hoc check of one hyperlink test
export interface FreshRuns {
  run: string;
  complete_runs: number;
  sessions: { replicate: number; replicate_failed: number; baseline: number; identity: number };
  identity: { index: number; agree: number; n: number; lead: number; confirmed: boolean };
  released: { hpack: number; hyperlink: number; total: number };
  released_position: { runs_below: number; runs_equal: number; runs_above: number; label: string };
  late: { hpack: number[]; hyperlink: number[]; total: number[] };
  per_id: { hpack: { always: number; never: number; some: number }; hyperlink: { always: number; never: number; some: number } };
  first_input: { all: number; none: number; some: number };
  refit: { D: number[]; sbg_error_pp: number[]; musa_okumoto_error_pp: number[]; runs_D_positive: number; runs_sbg_within_3: number; runs_mo_closer_than_sbg: number };
  idn: { label: string; test: string; baseline_failures: number[]; hyperlink_late_without_test: number[]; late_only_via_test_total: number; late_total: number };
  rerun: { matched: boolean };
}
// AMENDMENT-4: test_hostnames_idn alone on unmutated hyperlink, and the refit with that test left out
export interface Prop { k: number; n: number; p: number; lo: number; hi: number }
export interface Refit { observed_additions: number; observed_share: number; D: number; D_musa_okumoto: number; sbg_error_pp: number;
  goel_okumoto_error_pp: number; musa_okumoto_error_pp: number; none_error_pp: number }
export interface Baseline {
  run: string; sessions: number; sessions_ok: number; failures: number;
  rate: Prop; fail_within_100: Prop; fail_after_100_within_500: Prop; share_after_100: Prop;
  found_at_summary: { min: number; median: number; max: number }; found_at: number[];
  cause: { exception: Record<string, number>; message: Record<string, number>; bytes_min: number; bytes_max: number };
  released: { with_idn: Refit; without_idn: Refit; ci95: { D: [number, number]; D_musa_okumoto: [number, number]; sbg_error_pp: [number, number] }; B: number };
  run7: { sbg_error_pp: number[]; D: number[]; late: number[]; runs_D_positive: number; runs_sbg_within_3: number; runs_mo_closer_than_sbg: number };
  surviving: { late: number; still_late: number; per_project: Record<string, { late: number; still_late: number }>; share: Prop };
  fig24_without_idn: Record<string, number>;
  mutant_sessions: { ids: number; sessions: number; idn_failures: number; rate: Prop; difference: number; difference_ci95: { lo: number; hi: number } };
  rerun: { matched: boolean; values: number };
}
// AMENDMENT-5: unmutated and mutant hyperlink run on the same seed, 20 pairs per mutant (run-9)
export interface PairRow { id: number; group: string; both: number; neither: number; pairs: number; excess_pp: number;
  excess_ci95: [number, number]; attributable: boolean; line_ran: "test" | "import" | "never"; trace_sessions: number }
export interface Pairs {
  run: string;
  late21: { n: number; k: number; label: string; identical_pairs: number; valid_pairs: number };
  all75: { n: number; k: number; identical_pairs: number; valid_pairs: number };
  wt_rate: { failed: number; n: number; rate_pct: number; wilson95: [number, number] };
  rows: PairRow[];
  rerun: { matched: boolean };
}
// AMENDMENT-6: every hpack and hyperlink PBT on unmutated code, and the released late finds each records (run-10)
export interface AuditRow { project: string; test: string; run: string; failures: number; sessions: number; wilson95: [number, number]; late_finds: number }
export interface Audit {
  run: string;
  rows: AuditRow[];
  endpoint: { E: number; of: number; unrun: number };
  control: { valid_pairs: number; mutant_fails: number; wt_fails: number; excess_pct: number; ci95_pct: [number, number]; passes: boolean };
  trace: { sessions: number; same_as_run9: number; late_only_21: { ids: number; line_ran_in_test_any: number; line_ran_at_import_any: number; line_never_ran: number } };
  rerun: { matched: boolean };
}
// AMENDMENT-7: where each released late find's mutated line runs on unmutated code, and hpack's 22 on shared seeds (run-11)
export type Reach = "test" | "import" | "never";
export interface ReachGroup { test: string; n: number; dynamic: Record<Reach, number>; ids: { id: number; dynamic: Reach }[] }
export interface HpackPair { id: number; excess_pp: number; excess_ci95: [number, number]; attributable: boolean; mutant_only: number; pairs: number; line_ran_in_test: number }
export interface ReachPairs {
  run: string;
  sessions: number;
  R: { value: number; of: number };
  groups: Record<"idn_21" | "decoded_3" | "hpack_22", ReachGroup>;
  coverage: Record<string, { sessions: number; test_lines_covered: number; test_lines_first_seen_in_second_half: number; unmutated_failures: number }>;
  paired: { ids: number; attributable: number; unmutated_arm: { failures: number; sessions: number; wilson_pct: [number, number] }; line_ran_in_test_ids: number; rows: HpackPair[] };
  control: { sessions: number; valid: number; fails: number; hits_test_min: number; hits_test_positive: number; same_as_run10: number; passes: boolean };
  repro: { run8_session: string; seed: number; stat: number[]; reruns_same: number; reruns: number; hostname_chars: number; labels: number; idna: string };
  rerun: { matched: boolean; controls_matched: boolean };
}
export interface ChainArm {
  strips: string[]; mean_kills: number; mean_kills_interval: [number, number]; kills: number; kills_without_index: number; found_at_1: number;
}
export interface DefaultsDatabase {
  run: string;
  ids: number[];
  default: { sessions: number; failures: number; wilson: [number, number]; label: string; within_100: number;
    pairs: { pairs: number; both: number; default_only: number; run8_only: number; neither: number }; identical_a9: number; identical_a8: number };
  chains: { seeded_nodb: ChainArm; shareddb: ChainArm; shareddb_reuse: ChainArm };
  released: { codes: string; kills: number; kills_without_index: number; found_at_1: number };
  B1: { a9: { pairs: number; identical: number; label: string }; a8: { pairs: number; identical: number; label: string } };
  B2: { label: string; reuse_mean_kills: number; reuse_mean_kills_interval: [number, number]; released_kills: number };
  rerun: { matched: boolean; disposition: string };
}
export interface FullDefaults {
  run: string;
  ids: number[];
  released: { codes: string; kills: number; idn_finds: number; other_test_kills: number[] };
  csv: { mutants: number; mixed: number; timeouts_raw: number; timeouts_in_csv: number; label: string };
  seeds: { arm: string; targets: number; rows: string[]; unmutated_failures: number };
  E1: { label: string; per_id: Record<string, { valid: number; kills: number; signature_sessions: number; signature_upper_one_sided_95: number }> };
  E2: { k_default: number; k_override: number; delta: number; delta_interval: [number, number]; sealed_label: string; label: string };
  identity: { default_vs_override: [number, number]; mutants_all_identical: number; sessions_identical: number; sessions: number };
  reference: { p: number; failures: number; sessions: number; expected: number; expected_wilson: [number, number]; central: [number, number]; pmf: number[]; tail_26: number; tail_30: number };
  chains_mean: number;
  chains_interval: [number, number];
  rerun: { matched: boolean };
}

export interface StudyData {
  schema: number;
  package_version: string;
  data_sha256: string;
  claims: Claim[];
  run: string;
  fig24: { n: number; points: [number, number][] };
  endpoint: {
    cutoff: number; horizon: number; n_projects: number;
    found_by_cutoff: number; found_by_horizon: number; observed_additions: number;
    models: { sbg: ModelResult; goel_okumoto: ModelResult; musa_okumoto: ModelResult; none: ModelResult };
  };
  primary: { point: number; ci95: [number, number]; B: number; decision: string };
  co_primary: { ci95: [number, number]; half_width: number };
  project_validator: { d_ci95: [number, number]; B: number };
  fixed_cohort: {
    run: string; label: string;
    primary: { point: number; ci95: [number, number]; B: number; seed: number; decision: string };
    co_primary: { ci95: [number, number]; half_width: number; reliable_for_action: boolean; met: boolean };
    musa_okumoto_vs_sbg: { point: number; ci95: [number, number]; decision: string };
    validator: { d_ci95: [number, number]; B: number };
  };
  amendment_3: FreshRuns;
  amendment_4: Baseline;
  amendment_5: Pairs;
  amendment_6: Audit;
  amendment_7: ReachPairs;
  amendment_8: DefaultsDatabase;
  amendment_10: FullDefaults;
  projects: ProjectRow[];
  rule: { text: string; threshold: number; n_projects: number; flagged: number; with_late_find: number; agree: number };
  ledger: { record: string; passed: boolean; ok: number; total: number; rejected: number; planted: number; superseded: boolean }[];
  validation: { records: string[]; checks: { record: string; ok: number; total: number }[] };
}

function valid(d: unknown): d is StudyData {
  const x = d as StudyData;
  return !!x && x.schema === 1 && Array.isArray(x.claims) && Array.isArray(x.projects) && x.projects.length > 0
    && !!x.fig24 && Array.isArray(x.fig24.points) && !!x.endpoint && !!x.endpoint.models && !!x.fixed_cohort && !!x.fixed_cohort.primary && !!x.amendment_3 && Array.isArray(x.amendment_3.late?.total)
    && x.amendment_3.late.total.length === x.amendment_3.complete_runs
    && !!x.amendment_4 && Array.isArray(x.amendment_4.found_at) && x.amendment_4.found_at.length === x.amendment_4.failures
    && Array.isArray(x.amendment_4.run7?.sbg_error_pp)
    && !!x.amendment_5 && Array.isArray(x.amendment_5.rows) && x.amendment_5.rows.length === x.amendment_5.late21.n
    && !!x.amendment_6 && Array.isArray(x.amendment_6.rows) && x.amendment_6.rows.length > 0
    && !!x.amendment_7 && !!x.amendment_7.groups?.hpack_22 && Array.isArray(x.amendment_7.paired?.rows)
    && x.amendment_7.paired.rows.length === x.amendment_7.paired.ids
    && !!x.amendment_8 && Array.isArray(x.amendment_8.ids) && Array.isArray(x.amendment_8.chains?.shareddb_reuse?.strips)
    && x.amendment_8.released?.codes?.length === x.amendment_8.ids.length
    && !!x.amendment_10 && Array.isArray(x.amendment_10.seeds?.rows) && x.amendment_10.seeds.rows.length > 0
    && x.amendment_10.released?.codes?.length === x.amendment_10.ids.length && Array.isArray(x.amendment_10.reference?.pmf)
    && typeof x.data_sha256 === "string";
}

export async function loadData(): Promise<StudyData> {
  const res = await fetch(new URL("data.json", document.baseURI), { cache: "no-store" });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  const data = (await res.json()) as unknown;
  if (!valid(data)) throw new Error("unexpected data shape");
  return data;
}
