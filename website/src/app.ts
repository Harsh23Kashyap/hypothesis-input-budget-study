// The application: one project's 100-input budget beside what inputs 101 to 500 found and what sBG predicted.
import type { ProjectRow, StudyData } from "./data";
import { drawStrip } from "./charts";

export type Outcome = "flagged, late finds seen" | "flagged, no late find" | "not flagged, late finds missed" | "not flagged, no late find";

export function outcome(r: ProjectRow, threshold: number): { flagged: boolean; label: Outcome } {
  const flagged = r.predicted_additions >= threshold;
  const late = r.observed_additions > 0;
  const label: Outcome = flagged ? (late ? "flagged, late finds seen" : "flagged, no late find") : (late ? "not flagged, late finds missed" : "not flagged, no late find");
  return { flagged, label };
}

// The 20 database-free runs exist for hpack and hyperlink only (AMENDMENT-3).
export function freshRuns(project: string, data: StudyData): { late: number[]; released: number; withoutIdn: number[] | null } | null {
  const a = data.amendment_3;
  if (project !== "hpack" && project !== "hyperlink") return null;
  return { late: a.late[project], released: a.released[project], withoutIdn: project === "hyperlink" ? a.idn.hyperlink_late_without_test : null };
}

const span = (v: number[]) => `${Math.min(...v)} to ${Math.max(...v)}`;

export function fmtPred(v: number): string {
  return v < 0.05 ? "under 0.1" : v.toFixed(1);
}

function card(r: ProjectRow, data: StudyData, max: number): HTMLElement {
  const o = outcome(r, data.rule.threshold);
  const box = document.createElement("article");
  box.className = "readout__card";
  box.innerHTML = `<h3></h3><div class="strip" role="img"></div><ul class="legend" aria-hidden="true"><li><span class="k-found"></span>found by input 100</li><li><span class="k-late"></span>found at 101 to 500</li><li><span class="k-pred"></span>sBG prediction after 100</li></ul><dl>
    <div><dt>Found by input 100</dt><dd data-k="found"></dd></div>
    <div><dt>First found at inputs 101 to 500</dt><dd data-k="late"></dd></div>
    <div><dt>sBG predicted for 101 to 500</dt><dd data-k="pred"></dd></div>
    <div><dt>Rule: raise the budget at 0.5 or more</dt><dd data-k="rule"></dd></div>
  </dl>`;
  const fr = freshRuns(r.project, data);
  if (fr) {
    const dl = box.querySelector("dl")!;
    const add = (label: string, value: string) => {
      const row = document.createElement("div");
      const dt = document.createElement("dt");
      const dd = document.createElement("dd");
      dt.textContent = label;
      dd.textContent = value;
      row.append(dt, dd);
      dl.append(row);
    };
    add(`Late finds in ${fr.late.length} reruns`, `${span(fr.late)} per run (released ${fr.released})`);
    if (fr.withoutIdn) {
      add("Without test_hostnames_idn, post hoc", `${span(fr.withoutIdn)} per run`);
      const b = data.amendment_4;
      add("test_hostnames_idn on unmutated code", `fails in ${b.failures} of ${b.sessions} sessions`);
    }
  }
  box.querySelector("h3")!.textContent = r.project;
  box.querySelector('[data-k="found"]')!.textContent = `${r.found_by_100} mutations`;
  box.querySelector('[data-k="late"]')!.textContent = `${r.observed_additions}`;
  box.querySelector('[data-k="pred"]')!.textContent = fmtPred(r.predicted_additions);
  box.querySelector('[data-k="rule"]')!.textContent = o.label;
  const strip = box.querySelector<HTMLElement>(".strip")!;
  strip.setAttribute("aria-label", `${r.project}: ${r.found_by_100} found by input 100, ${r.observed_additions} more found by 500, sBG predicted ${fmtPred(r.predicted_additions)} more.`);
  drawStrip(strip, r.found_by_100, r.observed_additions, r.predicted_additions, max);
  return box;
}

export function renderReadout(host: HTMLElement, rows: ProjectRow[], data: StudyData): void {
  const max = Math.max(...rows.map((r) => r.found_by_100 + Math.max(r.observed_additions, r.predicted_additions))) * 1.08;
  const wrap = document.createElement("div");
  wrap.className = rows.length > 1 ? "readout readout--two" : "readout";
  rows.forEach((r) => wrap.append(card(r, data, max)));
  host.replaceChildren(wrap);
}

// The projects in name order, split over the given tables (two side by side on wide screens).
export function renderTable(tbodies: HTMLElement[], data: StudyData, current: string, onPick: (p: string) => void): void {
  const per = Math.ceil(data.projects.length / tbodies.length);
  tbodies.forEach((tb) => tb.replaceChildren());
  data.projects.forEach((r, i) => {
    const tbody = tbodies[Math.floor(i / per)];
    const tr = document.createElement("tr");
    if (r.project === current) tr.setAttribute("aria-current", "true");
    const th = document.createElement("th");
    th.scope = "row";
    const b = document.createElement("button");
    b.type = "button";
    b.textContent = r.project;
    b.setAttribute("aria-label", `Show ${r.project} in the readout`);
    b.addEventListener("click", () => onPick(r.project));
    th.append(b);
    tr.append(th);
    [String(r.found_by_100), String(r.observed_additions), fmtPred(r.predicted_additions), outcome(r, data.rule.threshold).label].forEach((v) => {
      const td = document.createElement("td");
      td.textContent = v;
      tr.append(td);
    });
    tbody.append(tr);
  });
}
