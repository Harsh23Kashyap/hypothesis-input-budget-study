import "@fontsource-variable/petrona";
import "@fontsource-variable/hanken-grotesk";
import "./base.css";
import "./style.css";
import { loadData, type StudyData } from "./data";
import { drawAudit, drawBaseline, drawCohort, drawDatabase, drawDefaults, drawFig24, drawIntervals, drawLedger, drawPairs, drawReach, drawRuler, drawRuns, drawWithout } from "./charts";
import { freshRuns, outcome, renderReadout, renderTable } from "./app";
import { segmented } from "./segmented";
import { Playback, reducedMotion } from "./playback";
import { readPrefs, writePrefs } from "./prefs";
import { downloadJson } from "./export";
import { renderReachTable } from "./reach-table";

const PREFS_KEY = "pbt-budget-prefs";
interface Prefs { theme: "system" | "light" | "dark"; project: string; compare: string; view: "one" | "two" }
const DEFAULTS: Prefs = { theme: "system", project: "hyperlink", compare: "", view: "one" };

const $ = <T extends HTMLElement>(sel: string) => document.querySelector<T>(sel)!;
const status = $("#status");
const errorBox = $("#error");
const app = $("#app");

let prefs = readPrefs<Prefs>(PREFS_KEY, DEFAULTS);
if (!["system", "light", "dark"].includes(prefs.theme)) prefs.theme = "system";
if (prefs.view !== "one" && prefs.view !== "two") prefs.view = "one";
const save = () => writePrefs(PREFS_KEY, prefs);

// theme: system, light, dark; the choice is kept when storage allows
const themeBtn = $<HTMLButtonElement>("#theme-toggle");
function applyTheme(): void {
  if (prefs.theme === "system") delete document.documentElement.dataset.theme;
  else document.documentElement.dataset.theme = prefs.theme;
  const name = { system: "follows the system", light: "light", dark: "dark" }[prefs.theme];
  themeBtn.setAttribute("aria-label", `Colour theme: ${name}. Change it`);
}
themeBtn.addEventListener("click", () => {
  prefs.theme = prefs.theme === "system" ? "light" : prefs.theme === "light" ? "dark" : "system";
  applyTheme();
  save();
});
applyTheme();

// menu sheet under 1024px
const menuBtn = $<HTMLButtonElement>("#menu-toggle");
const sheet = $("#menu-sheet");
const coveredContent = [...document.querySelectorAll<HTMLElement>("main, footer")];
const setMenu = (open: boolean) => {
  sheet.hidden = !open;
  menuBtn.setAttribute("aria-expanded", String(open));
  coveredContent.forEach((node) => { node.inert = open; });
  document.body.classList.toggle("menu-open", open);
};
menuBtn.addEventListener("click", () => setMenu(sheet.hidden));
document.querySelector("header.nav")?.addEventListener("click", (e) => { if ((e.target as HTMLElement).closest("a")) setMenu(false); });
document.addEventListener("keydown", (e) => { if (e.key === "Escape" && !sheet.hidden) { setMenu(false); menuBtn.focus(); } });

const desktopNavigation = window.matchMedia("(min-width: 1024px)");
desktopNavigation.addEventListener("change", (event) => {
  if (!event.matches) return;
  const restoreFocus = sheet.contains(document.activeElement);
  setMenu(false);
  if (restoreFocus) document.querySelector<HTMLAnchorElement>(".nav__logo")?.focus();
});

let wired = false;
let seg: { set(value: string): void } | null = null;

function render(data: StudyData): void {
  // hero ruler and its finite playback over the paper's own cutoffs
  const ruler = drawRuler($("#hero-ruler"), data);
  const playBtn = $<HTMLButtonElement>("#play");
  const playLabel = $("#play-label");
  const readout = $("#play-readout");
  const n = data.fig24.n;
  const say = (i: number) => {
    const st = ruler.steps[i];
    ruler.showStep(i);
    readout.textContent = `Within ${st.k} input${st.k === 1 ? "" : "s"}: ${st.count} of ${n} mutations.`;
  };
  const playback = new Playback(ruler.steps.length, 900, say, (state) => {
    playBtn.dataset.state = state;
    playLabel.textContent = state === "playing" ? "Pause" : state === "done" ? "Replay the 500 inputs" : "Play the 500 inputs";
  });
  playBtn.disabled = false;
  if (!wired) {
    playBtn.addEventListener("click", () => {
      const st = playBtn.dataset.state;
      if (st === "playing") playback.pause();
      else if (st === "done" || st === undefined) { playback.reset(); if (!reducedMotion.matches) playback.play(); else say(ruler.steps.length - 1); }
      else playback.play();
    });
  }
  drawIntervals($("#interval-chart"), data);
  drawFig24($("#fig24-chart"), data);
  drawCohort($("#cohort-chart"), data);
  drawRuns($("#runs-chart"), data);
  drawBaseline($("#baseline-chart"), data);
  drawWithout($("#without-chart"), data);
  drawPairs($("#pairs-chart"), data);
  drawAudit($("#audit-chart"), data);
  drawReach($("#reach-chart"), data);
  renderReachTable($<HTMLTableSectionElement>("#reach-table-body"), data.amendment_7.paired.rows);
  drawDatabase($("#database-chart"), data);
  drawDefaults($("#defaults-chart"), data);
  drawLedger($("#ledger-chart"), data);

  // application
  const names = data.projects.map((p) => p.project);
  if (!names.includes(prefs.project)) prefs.project = DEFAULTS.project;
  if (prefs.compare && !names.includes(prefs.compare)) prefs.compare = "";
  const selA = $<HTMLSelectElement>("#project-a");
  const selB = $<HTMLSelectElement>("#project-b");
  selA.replaceChildren(...names.map((p) => new Option(p, p)));
  selB.replaceChildren(new Option("Choose a project", ""), ...names.map((p) => new Option(p, p)));
  selA.value = prefs.project;
  selB.value = prefs.compare;
  const fieldB = $("#field-b");
  const empty = $("#compare-empty");
  const panel = $("#readout-panel");
  const rows = () => {
    const a = data.projects.find((p) => p.project === prefs.project)!;
    const b = data.projects.find((p) => p.project === prefs.compare);
    return prefs.view === "two" && b && b !== a ? [a, b] : [a];
  };
  const update = () => {
    fieldB.hidden = prefs.view !== "two";
    const r = rows();
    empty.hidden = !(prefs.view === "two" && r.length === 1);
    panel.setAttribute("aria-labelledby", prefs.view === "two" ? "tab-two" : "tab-one");
    renderReadout($("#readout"), r, data);
    renderTable([$("#project-table tbody"), $("#project-table-2 tbody")], data, prefs.project, pick);
    save();
  };
  const pick = (p: string) => { prefs.project = p; selA.value = p; update(); $("#readout-panel").scrollIntoView({ block: "nearest" }); };
  if (!seg) seg = segmented($("[data-kit='segmented-control']"), (v) => { prefs.view = v === "two" ? "two" : "one"; update(); });
  seg.set(prefs.view);
  if (!wired) {
    selA.addEventListener("change", () => { prefs.project = selA.value; update(); });
    selB.addEventListener("change", () => { prefs.compare = selB.value; update(); });
    $("#export").addEventListener("click", () => {
      const r = rows();
      const record = r.map((p) => ({ project: p.project, found_by_100: p.found_by_100, observed_additions: p.observed_additions,
        predicted_additions_sbg: p.predicted_additions, ...(() => { const o = outcome(p, data.rule.threshold); return { flagged: o.flagged, outcome: o.label }; })(),
        ...(() => { const f = freshRuns(p.project, data); return f ? { fresh_runs: { run: data.amendment_3.run, late_per_run: f.late, released_late: f.released, ...(f.withoutIdn ? { late_per_run_without_test_hostnames_idn: f.withoutIdn } : {}) } } : {}; })() }));
      const fresh = r.some((p) => freshRuns(p.project, data));
      const name = `pbt-budget-record-${r.map((p) => p.project).join("-vs-")}.json`;
      downloadJson(name, {
        record: "pbt-budget-check",
        run: data.run,
        rule: { text: data.rule.text, threshold: data.rule.threshold },
        cohort: { found_by_100: data.endpoint.found_by_cutoff, found_by_500: data.endpoint.found_by_horizon, observed_additions: data.endpoint.observed_additions },
        projects: record,
      }, data, fresh ? ["C4", "C11", "C13", "C34", "C41"] : ["C4", "C11", "C13"]);
      $("#export-status").textContent = `Saved ${name}. Check it with: python3 website/tools/check_export.py ${name}`;
    });
  }
  update();
  const checks = data.validation.checks.map((c) => `${c.record}, ${c.ok} of ${c.total} checks`).join("; ");
  $("#provenance").textContent = `Data version ${data.package_version}, sha256 ${data.data_sha256}, from ${data.run}, ${data.fixed_cohort.run}, ${data.amendment_3.run}, ${data.amendment_4.run}, ${data.amendment_5.run}, ${data.amendment_6.run}, ${data.amendment_7.run}, ${data.amendment_8.run} and ${data.amendment_10.run} (${checks}).`;
  wired = true;
}

async function start(): Promise<void> {
  status.setAttribute("aria-busy", "true");
  status.textContent = "Loading saved results";
  errorBox.hidden = true;
  try {
    const data = await loadData();
    render(data);
    app.hidden = false;
    app.setAttribute("data-ready", "");
    status.setAttribute("aria-busy", "false");
    status.textContent = "";
    void import(/* @vite-ignore */ new URL("kit/moments/moments.js", document.baseURI).href).catch(() => {
      document.querySelector("[data-moment]")?.classList.add("mo-safe");
    });
  } catch {
    status.setAttribute("aria-busy", "false");
    status.textContent = "";
    errorBox.hidden = false;
  }
}

$("#retry").addEventListener("click", () => void start());
void start();
