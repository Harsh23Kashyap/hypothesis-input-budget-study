// Inline SVG charts. Colours come from CSS classes (style.css), so both themes hold.
import type { StudyData } from "./data";

const NS = "http://www.w3.org/2000/svg";

function el(name: string, attrs: Record<string, string | number>, text?: string): SVGElement {
  const node = document.createElementNS(NS, name);
  for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, String(v));
  if (text !== undefined) node.textContent = text;
  return node;
}

function svg(w: number, h: number): SVGSVGElement {
  const s = el("svg", { viewBox: `0 0 ${w} ${h}`, class: "chart", "aria-hidden": "true", focusable: "false" }) as SVGSVGElement;
  return s;
}

export interface Ruler {
  showStep(i: number): void;
  steps: { k: number; count: number }[];
}

// The signature: found count against inputs on a log axis, the 100-input rule and the 101-500 band.
// Under 640px the chart is drawn on a narrower canvas with short labels, so its text keeps about 11px.
export function drawRuler(host: HTMLElement, data: StudyData): Ruler {
  const n = data.fig24.n;
  const pts = data.fig24.points;
  const steps = [1, 20, 100, 350, 500].map((k) => ({ k, count: pts.find((p) => p[0] === k)![1] }));
  const narrow = window.matchMedia("(max-width: 639px)");
  let place: (i: number) => void = () => {};
  let current = steps.length - 1;

  const draw = () => {
    const compact = narrow.matches;
    const W = compact ? 360 : 640, H = compact ? 272 : 300, L = compact ? 36 : 48, R = compact ? 100 : 156, T = 16, B = 40;
    const x = (k: number) => L + (Math.log(k) / Math.log(500)) * (W - L - R);
    const y = (c: number) => T + (1 - c / n) * (H - T - B);
    const s = svg(W, H);
    host.style.aspectRatio = `${W} / ${H}`;

    s.append(el("rect", { class: "late", x: x(100), y: T, width: x(500) - x(100), height: H - T - B }));
    for (const c of [0, 185, 291, n]) {
      s.append(el("line", { class: "grid", x1: L, x2: x(500), y1: y(c), y2: y(c) }));
      s.append(el("text", { x: L - 8, y: y(c) + 4, "text-anchor": "end" }, String(c)));
    }
    s.append(el("line", { class: "axis", x1: L, x2: x(500), y1: y(0), y2: y(0) }));
    for (const k of compact ? [1, 5, 20, 100, 500] : [1, 5, 20, 100, 350, 500]) {
      s.append(el("line", { class: "axis", x1: x(k), x2: x(k), y1: y(0), y2: y(0) + 6 }));
      s.append(el("text", { x: x(k), y: y(0) + 22, "text-anchor": "middle" }, String(k)));
    }
    s.append(el("text", { x: L, y: H - 2 }, "inputs, log scale"));

    // step curve: the count reached by input k holds until the next recorded cutoff
    let d = `M ${x(1)} ${y(pts[0][1])}`;
    for (let i = 1; i < pts.length; i++) d += ` H ${x(pts[i][0])} V ${y(pts[i][1])}`;
    s.append(el("path", { class: "curve-area", d: `${d} V ${y(0)} H ${x(1)} Z` }));
    s.append(el("path", { class: "curve", d }));

    s.append(el("line", { class: "rule", x1: x(100), x2: x(100), y1: T - 8, y2: y(0) }));
    s.append(el("text", { class: "t-accent", x: x(100) - 8, y: T + 4, "text-anchor": "end" }, compact ? "100: default" : "100: the default budget"));

    // where each model puts the count at 500, from the 291 found by 100
    const ep = data.endpoint;
    const sbg = ep.models.sbg.predicted_additions.toFixed(1), go = ep.models.goel_okumoto.predicted_additions.toFixed(1);
    const marks: [number, string, string][] = [
      [ep.found_by_horizon, "dot-ink", compact ? `observed +${ep.observed_additions}` : `observed, ${ep.observed_additions} more`],
      [ep.found_by_cutoff + ep.models.sbg.predicted_additions, "dot-accent", compact ? `sBG +${sbg}` : `sBG, ${sbg} more`],
      [ep.found_by_cutoff + ep.models.goel_okumoto.predicted_additions, "dot-slate", compact ? `G-O +${go}` : `Goel-Okumoto, ${go} more`],
    ];
    for (const [c, cls, label] of marks) {
      s.append(el("circle", { class: cls, cx: x(500), cy: y(c), r: 5 }));
      s.append(el("text", { class: cls === "dot-ink" ? "t-ink" : cls === "dot-accent" ? "t-accent" : "t-slate", x: x(500) + 10, y: y(c) + 4 }, label));
    }

    const cursor = el("g", { class: "cursor-g" });
    const cline = el("line", { class: "cursor", x1: 0, x2: 0, y1: T, y2: y(0) });
    const cdot = el("circle", { class: "cursor-dot", cx: 0, cy: 0, r: 6 });
    cursor.append(cline, cdot);
    s.append(cursor);
    host.replaceChildren(s);

    place = (i: number) => {
      const st = steps[i];
      cline.setAttribute("x1", String(x(st.k)));
      cline.setAttribute("x2", String(x(st.k)));
      cdot.setAttribute("cx", String(x(st.k)));
      cdot.setAttribute("cy", String(y(st.count)));
    };
    place(current);
  };

  draw();
  narrow.addEventListener("change", draw);
  const showStep = (i: number) => { current = i; place(i); };
  return { showStep, steps };
}

// Errors of the four models in points with the sBG intervals, then D with its intervals under both settings:
// the 37 projects held fixed (mutations resampled within each) and projects resampled. Tie band: plus or minus 2.
export function drawIntervals(host: HTMLElement, data: StudyData): void {
  const narrow = window.matchMedia("(max-width: 639px)");
  const draw = () => drawIntervalsAt(host, data, narrow.matches);
  draw();
  narrow.addEventListener("change", draw);
}

// Under 640px the labels sit on their own line above each row, so the chart fits a 360-unit canvas.
function drawIntervalsAt(host: HTMLElement, data: StudyData, compact: boolean): void {
  const W = compact ? 360 : 560, L = compact ? 8 : 216, R = compact ? 16 : 24;
  const lo = -10, hi = 20;
  const x = (v: number) => L + ((v - lo) / (hi - lo)) * (W - L - R);
  const m = data.endpoint.models;
  const fc = data.fixed_cohort;
  const B = (n: number) => n.toLocaleString("en-US");
  const step1 = compact ? 40 : 28, step2 = compact ? 40 : 26, lift = compact ? 14 : 0;
  const top1 = compact ? 52 : 40;
  const n1 = 6, n2 = 5;
  const axis1 = top1 + step1 * n1 - 4;
  const top2 = axis1 + (compact ? 64 : 60);
  const band = { y: top2 + (compact ? 28 : 12), h: step2 * n2 + 8 };
  const axis2 = band.y + band.h + 4;
  const H = axis2 + 32;
  const s = svg(W, H);
  host.style.aspectRatio = `${W} / ${H}`;

  const axis = (yy: number) => {
    s.append(el("line", { class: "axis", x1: x(lo), x2: x(hi), y1: yy, y2: yy }));
    for (const v of [-10, 0, 10, 20]) {
      s.append(el("line", { class: "axis", x1: x(v), x2: x(v), y1: yy, y2: yy + 6 }));
      s.append(el("text", { x: x(v), y: yy + 22, "text-anchor": "middle" }, String(v)));
    }
  };
  type Row = [string, string, number, [number, number] | null, string, string];
  const rowsAt = (rows: Row[], top: number, step: number) => rows.forEach(([name, labelCls, v, ci, ciCls, dotCls], i) => {
    const yy = top + i * step + lift;
    s.append(el("text", { class: labelCls, x: compact ? L : 0, y: compact ? yy - 12 : yy + 4 }, name));
    if (ci) s.append(el("line", { class: ciCls, x1: x(ci[0]), x2: x(ci[1]), y1: yy, y2: yy }));
    if (dotCls) s.append(el("circle", { class: dotCls, cx: x(v), cy: yy, r: 6 }));
  });

  s.append(el("text", { class: "t-ink", x: 0, y: 16 }, "Error at 100 inputs, points"));
  const a3 = data.amendment_3.refit;
  const range = (v: number[]): [number, number] => [Math.min(...v), Math.max(...v)];
  const median = (v: number[]) => { const s = [...v].sort((a, b) => a - b), h = s.length / 2; return s.length % 2 ? s[Math.floor(h)] : (s[h - 1] + s[h]) / 2; };
  const rows1: Row[] = [
    ["sBG, resampled (sealed)", "t-accent", m.sbg.error_pp, data.co_primary.ci95, "ci-accent", "dot-accent"],
    ["sBG, held fixed (post hoc)", "t-accent", m.sbg.error_pp, fc.co_primary.ci95, "ci-muted", "dot-accent"],
    ["sBG, 20 reruns, range", "t-accent", median(a3.sbg_error_pp), range(a3.sbg_error_pp), "ci-muted", "dot-muted"],
    ["Musa-Okumoto", "t-ink", m.musa_okumoto.error_pp, null, "", "dot-muted"],
    ["Goel-Okumoto", "t-slate", m.goel_okumoto.error_pp, null, "", "dot-slate"],
    ["none", "t-ink", m.none.error_pp, null, "", "dot-muted"],
  ];
  s.append(el("line", { class: "grid", x1: x(0), x2: x(0), y1: top1 - 12, y2: axis1 }));
  rowsAt(rows1, top1, step1);
  axis(axis1 + lift);

  s.append(el("text", { class: "t-ink", x: 0, y: top2 }, compact ? "D = |G-O error| - |sBG error|" : "D = |error(Goel-Okumoto)| - |error(sBG)|"));
  s.append(el("text", { x: compact ? 0 : x(2) + 8, y: compact ? top2 + 20 : top2 }, "tie margin, plus or minus 2"));
  s.append(el("rect", { class: "tie", x: x(-2), y: band.y, width: x(2) - x(-2), height: band.h + lift }));
  s.append(el("line", { class: "grid", x1: x(0), x2: x(0), y1: band.y, y2: band.y + band.h + lift }));
  const d = data.primary;
  const rows2: Row[] = [
    [`resampled (sealed), B = ${B(d.B)}`, "t-ink", d.point, d.ci95, "ci-ink", "dot-ink"],
    ["resampled, validator", "t-ink", d.point, data.project_validator.d_ci95, "ci-muted", ""],
    [`held fixed (post hoc), B = ${B(fc.primary.B)}`, "t-ink", fc.primary.point, fc.primary.ci95, "ci-muted", "dot-muted"],
    ["held fixed, validator", "t-ink", fc.primary.point, fc.validator.d_ci95, "ci-muted", ""],
    ["20 reruns, range", "t-ink", median(a3.D), range(a3.D), "ci-muted", "dot-muted"],
  ];
  rowsAt(rows2, band.y + 20, step2);
  axis(axis2 + lift);
  s.setAttribute("viewBox", `0 0 ${W} ${H + lift}`);
  host.style.aspectRatio = `${W} / ${H + lift}`;
  host.replaceChildren(s);
}

// One project's strip: found by 100, found 101 to 500, and the sBG prediction for 101 to 500, on one count scale.
export function drawStrip(host: HTMLElement, found100: number, late: number, predicted: number, max: number): void {
  const W = 640, H = 72, L = 0, R = 8;
  const x = (c: number) => L + (c / max) * (W - L - R);
  const s = svg(W, H);
  s.append(el("rect", { class: "curve-area", x: x(0), y: 16, width: x(found100) - x(0), height: 24, rx: 4 }));
  s.append(el("rect", { class: "late", x: x(found100), y: 16, width: Math.max(0, x(found100 + late) - x(found100)), height: 24 }));
  s.append(el("line", { class: "rule", x1: x(found100), x2: x(found100), y1: 8, y2: 48 }));
  s.append(el("line", { class: "ci-accent", x1: x(found100), x2: x(found100 + predicted), y1: 60, y2: 60 }));
  s.append(el("circle", { class: "dot-accent", cx: x(found100 + predicted), cy: 60, r: 5 }));
  host.replaceChildren(s);
}

// Fig. 24 redrawn: the share of the 337 mutations found by input k, from the released sweep, with the paper's printed
// shares (claim C1: 55%, 76%, 86% and 96% at 1, 20, 100 and 350 inputs) as open rings on the same axes.
const PAPER_FIG24: [number, number][] = [[1, 55], [20, 76], [100, 86], [350, 96]];

export function drawFig24(host: HTMLElement, data: StudyData): void {
  const narrow = window.matchMedia("(max-width: 639px)");
  const draw = () => {
    const compact = narrow.matches;
    // on phones the chart stands taller, so the 50% to 100% scale reads at the width of a phone
    const W = compact ? 360 : 560, H = compact ? 712 : 320, L = 44, R = compact ? 16 : 24, T = 64, B = 40;
    const n = data.fig24.n, pts = data.fig24.points;
    const x = (k: number) => L + (Math.log(k) / Math.log(500)) * (W - L - R);
    const lo = 50, hi = 100;
    const y = (share: number) => T + (1 - (share - lo) / (hi - lo)) * (H - T - B);
    const s = svg(W, H);
    host.style.aspectRatio = `${W} / ${H}`;
    for (const v of [50, 75, 100]) {
      s.append(el("line", { class: "grid", x1: L, x2: W - R, y1: y(v), y2: y(v) }));
      s.append(el("text", { x: L - 8, y: y(v) + 4, "text-anchor": "end" }, `${v}%`));
    }
    s.append(el("line", { class: "axis", x1: L, x2: W - R, y1: y(lo), y2: y(lo) }));
    for (const k of compact ? [1, 20, 100, 500] : [1, 20, 100, 350, 500]) {
      s.append(el("line", { class: "axis", x1: x(k), x2: x(k), y1: y(lo), y2: y(lo) + 6 }));
      s.append(el("text", { x: x(k), y: y(lo) + 22, "text-anchor": "middle" }, String(k)));
    }
    const share = (c: number) => (100 * c) / n;
    let d = `M ${x(1)} ${y(share(pts[0][1]))}`;
    for (let i = 1; i < pts.length; i++) d += ` H ${x(pts[i][0])} V ${y(share(pts[i][1]))}`;
    s.append(el("path", { class: "curve", d }));
    for (const [k, p] of PAPER_FIG24) {
      const ours = pts.find((q) => q[0] === k)![1];
      s.append(el("circle", { class: "dot-ink", cx: x(k), cy: y(share(ours)), r: 4 }));
      s.append(el("circle", { class: "ring-accent", cx: x(k), cy: y(p), r: 8 }));
      s.append(el("text", { class: "t-accent", x: x(k) + (k === 350 ? -12 : 12), y: y(p) - 10, "text-anchor": k === 350 ? "end" : "start" }, `${p}%`));
    }
    s.append(el("text", { class: "t-ink", x: 0, y: 14 }, compact ? "share found by input k" : "share of mutations found by input k"));
    s.append(el("circle", { class: "dot-ink", cx: compact ? 8 : 4, cy: 30, r: 4 }));
    s.append(el("text", { x: compact ? 18 : 14, y: 34 }, compact ? "ours" : "ours, released sweep"));
    s.append(el("circle", { class: "ring-accent", cx: compact ? 84 : 170, cy: 30, r: 6 }));
    s.append(el("text", { x: compact ? 96 : 182, y: 34 }, compact ? "paper" : "paper, printed"));
    s.append(el("text", { x: W - R, y: H - 2, "text-anchor": "end" }, "inputs, log scale"));
    host.replaceChildren(s);
  };
  draw();
  narrow.addEventListener("change", draw);
}

// The 37 projects of the released sweep as tiles: late finds first, then any find, then none. Seven to a row in the
// limits figure on desktops and phones, 13 to a row on tablets, where the figure runs the full width. The legend and the caption are HTML beside the SVG, so their text scales with the page.
export function drawCohort(host: HTMLElement, data: StudyData): void {
  const narrow = window.matchMedia("(min-width: 640px) and (max-width: 1023px)");
  const draw = () => {
    const compact = narrow.matches;
    const total = data.endpoint.n_projects;
    const late = data.projects.filter((p) => p.observed_additions > 0).length;
    const found = data.projects.length;
    const perRow = compact ? 13 : 7, rows = Math.ceil(total / perRow);
    const W = 640, gap = 8, tile = (W - 2 - gap * (perRow - 1)) / perRow;
    const phone = window.matchMedia("(max-width: 639px)").matches;
    const th = compact ? 40 : phone ? 120 : 64, rowStep = th + gap;
    const H = rows * rowStep - gap + 2;
    const s = svg(W, H);
    host.style.aspectRatio = `${W} / ${H}`;
    for (let i = 0; i < total; i++) {
      const cls = i < late ? "tile-late" : i < found ? "tile-found" : "tile-none";
      const cx = 1 + (i % perRow) * (tile + gap), cy = 1 + Math.floor(i / perRow) * rowStep;
      s.append(el("rect", { class: cls, x: cx, y: cy, width: tile, height: th, rx: 4 }));
    }
    host.replaceChildren(s);
  };
  draw();
  narrow.addEventListener("change", draw);
}

// The 20 database-free runs as dot plots, ties stacked upward, the released value as a ring; the last row drops
// hyperlink's test_hostnames_idn property (post hoc).
export function drawRuns(host: HTMLElement, data: StudyData): void {
  const narrow = window.matchMedia("(max-width: 639px)");
  const draw = () => {
    const compact = narrow.matches;
    const a = data.amendment_3;
    const W = compact ? 360 : 560, L = 12, R = compact ? 16 : 24, hi = 60, pitch = compact ? 12 : 11, head = compact ? 90 : 64;
    const x = (v: number) => L + (v / hi) * (W - L - R);
    const rows: [string, number[], number | null, string][] = [
      ["Both projects", a.late.total, a.released.total, "dot-ink"],
      ["hpack", a.late.hpack, a.released.hpack, "dot-ink"],
      ["hyperlink", a.late.hyperlink, a.released.hyperlink, "dot-ink"],
      [compact ? "hyperlink, test_hostnames_idn out" : "hyperlink without test_hostnames_idn (post hoc)", a.idn.hyperlink_late_without_test, null, "dot-slate"],
    ];
    const tallest = (v: number[]) => Math.max(...[...new Set(v)].map((u) => v.filter((w) => w === u).length));
    let y = 0;
    const placed = rows.map((r) => { const h = head + tallest(r[1]) * pitch; y += h; return { r, base: y }; });
    const axisY = y + 16;
    const H = axisY + 40;
    const s = svg(W, H);
    host.style.aspectRatio = `${W} / ${H}`;
    for (const v of [0, 20, 40, 60]) s.append(el("line", { class: "grid", x1: x(v), x2: x(v), y1: 0, y2: axisY }));
    for (const { r: [name, vals, released, cls], base } of placed) {
      const yb = base - 4;
      s.append(el("text", { class: cls === "dot-slate" ? "t-slate" : "t-ink", x: 0, y: yb - tallest(vals) * pitch - 12 }, name));
      s.append(el("line", { class: "grid", x1: x(0), x2: x(hi), y1: yb + 6, y2: yb + 6 }));
      const seen = new Map<number, number>();
      for (const v of vals) {
        const k = seen.get(v) ?? 0;
        seen.set(v, k + 1);
        s.append(el("circle", { class: cls, cx: x(v), cy: yb - k * pitch, r: 3 }));
      }
      if (released !== null) s.append(el("circle", { class: "ring-accent", cx: x(released), cy: yb, r: 7 }));
    }
    s.append(el("line", { class: "axis", x1: x(0), x2: x(hi), y1: axisY, y2: axisY }));
    for (const v of [0, 20, 40, 60]) {
      s.append(el("line", { class: "axis", x1: x(v), x2: x(v), y1: axisY, y2: axisY + 6 }));
      s.append(el("text", { x: x(v), y: axisY + 22, "text-anchor": "middle" }, String(v)));
    }
    s.append(el("text", { x: W - R, y: H - 2, "text-anchor": "end" }, compact ? "late finds per run" : "late finds per run, inputs 101 to 500"));
    host.replaceChildren(s);
  };
  draw();
  narrow.addEventListener("change", draw);
}

// The check ledger: every validation record as one bar of checks passed (failed checks in the accent), the planted
// corruptions it rejected beside it. The first record failed and was superseded under a sealed amendment.
export function drawLedger(host: HTMLElement, data: StudyData): void {
  const narrow = window.matchMedia("(max-width: 639px)");
  const draw = () => {
    const compact = narrow.matches;
    const W = compact ? 360 : 560, L = 0, R = 0, step = compact ? 64 : 36, top = 20;
    const names: Record<string, string> = {
      "extension-validation.json": "First validation, superseded",
      "amendment-1-validation.json": "After AMENDMENT-1",
      "amendment-2-validation.json": "AMENDMENT-2, fixed cohort",
      "amendment-3-validation.json": "AMENDMENT-3, 20 reruns",
      "amendment-4-validation.json": "AMENDMENT-4, 400 baseline sessions",
      "amendment-5-validation.json": "AMENDMENT-5, 3,000 paired sessions",
      "amendment-6-validation.json": "AMENDMENT-6, 1,234 audit and trace sessions",
      "amendment-7-validation.json": "AMENDMENT-7, 1,203 sessions",
      "amendment-8-validation.json": "AMENDMENT-8, 2,650 sessions",
      "amendment-10-validation.json": "AMENDMENT-10, 40 seeds per target",
    };
    const H = top + step * data.ledger.length;
    const s = svg(W, H);
    host.style.aspectRatio = `${W} / ${H}`;
    const bw = W - L - R;
    data.ledger.forEach((r, i) => {
      const y = top + i * step;
      s.append(el("text", { class: "t-ink", x: L, y }, names[r.record] ?? r.record));
      s.append(el("text", { x: W - R, y: y + (compact ? 22 : 0), "text-anchor": "end" }, compact ? `${r.ok} of ${r.total} checks` : `${r.ok} of ${r.total} checks, ${r.rejected} of ${r.planted} planted errors caught`));
      const okW = (bw * r.ok) / r.total;
      const barY = y + (compact ? 34 : 8);
      s.append(el("rect", { class: r.passed ? "bar-ok" : "bar-ok-muted", x: L, y: barY, width: okW, height: 10, rx: 3 }));
      if (r.ok < r.total) s.append(el("rect", { class: "bar-fail", x: L + okW + 2, y: barY, width: Math.max(4, bw - okW - 2), height: 10, rx: 3 }));
    });
    host.replaceChildren(s);
  };
  draw();
  narrow.addEventListener("change", draw);
}

// AMENDMENT-4 on the page's input ruler: sessions of test_hostnames_idn on unmutated hyperlink that have failed by
// input k (of 400), on the same log axis and 100-input rule as the hero; one tick per failing session underneath.
export function drawBaseline(host: HTMLElement, data: StudyData): void {
  const narrow = window.matchMedia("(max-width: 639px)");
  const draw = () => {
    const compact = narrow.matches;
    const b = data.amendment_4;
    const W = compact ? 360 : 560, H = compact ? 380 : 600, L = 40, R = compact ? 16 : 24, T = 40, B = 72;
    const top = 100;
    const x = (k: number) => L + (Math.log(k) / Math.log(500)) * (W - L - R);
    const y = (c: number) => T + (1 - c / top) * (H - T - B);
    const base = y(0);
    const s = svg(W, H);
    host.style.aspectRatio = `${W} / ${H}`;
    s.append(el("rect", { class: "late", x: x(100), y: T, width: x(500) - x(100), height: base - T }));
    const within = b.fail_within_100.k;
    for (const c of [0, within, b.failures]) {
      s.append(el("line", { class: "grid", x1: L, x2: x(500), y1: y(c), y2: y(c) }));
      s.append(el("text", { x: L - 8, y: y(c) + 4, "text-anchor": "end" }, String(c)));
    }
    s.append(el("line", { class: "axis", x1: L, x2: x(500), y1: base, y2: base }));
    // cumulative step: sessions failed by input k
    let d = `M ${x(1)} ${base}`, count = 0;
    for (const v of b.found_at) { count += 1; d += ` H ${x(v)} V ${y(count)}`; }
    d += ` H ${x(500)}`;
    s.append(el("path", { class: "curve", d }));
    // rug: one tick per failing session
    for (const v of b.found_at) s.append(el("line", { class: v <= 100 ? "tick-ink" : "tick-accent", x1: x(v), x2: x(v), y1: base + 8, y2: base + 20 }));
    for (const k of compact ? [1, 10, 100, 500] : [1, 10, 65, 100, 258, 500]) {
      s.append(el("line", { class: "axis", x1: x(k), x2: x(k), y1: base + 24, y2: base + 30 }));
      s.append(el("text", { x: x(k), y: base + 46, "text-anchor": "middle" }, String(k)));
    }
    s.append(el("line", { class: "rule", x1: x(100), x2: x(100), y1: T - 8, y2: base + 20 }));
    s.append(el("text", { class: "t-accent", x: x(100) - 8, y: T + 4, "text-anchor": "end" }, compact ? "100: default" : "100: the default budget"));
    s.append(el("text", { class: "t-ink", x: 0, y: 14 }, compact ? `sessions failed, of ${b.sessions}` : `sessions failed by input k, of ${b.sessions}`));
    s.append(el("text", { x: W - R, y: H - 2, "text-anchor": "end" }, compact ? "input, log scale" : "input of the first failure, log scale"));
    host.replaceChildren(s);
  };
  draw();
  narrow.addEventListener("change", draw);
}

// Refit without test_hostnames_idn: per-model error with the test (ring) and without (dot), then sBG per rerun,
// over the 3-point band; rerun dots are binned to half a point and stacked.
export function drawWithout(host: HTMLElement, data: StudyData): void {
  const narrow = window.matchMedia("(max-width: 639px)");
  const draw = () => {
    const compact = narrow.matches;
    const a = data.amendment_4, rw = a.released.with_idn, ro = a.released.without_idn;
    const W = compact ? 360 : 560, L = compact ? 8 : 168, R = compact ? 16 : 24;
    const lo = -10, hi = 15;
    const x = (v: number) => L + ((v - lo) / (hi - lo)) * (W - L - R);
    const step = compact ? 52 : 44, lift = compact ? 14 : 0, top = compact ? 84 : 96, pitch = 8;
    const rows: [string, number, number, [number, number] | null, string][] = [
      ["sBG", rw.sbg_error_pp, ro.sbg_error_pp, a.released.ci95.sbg_error_pp, "accent"],
      ["Musa-Okumoto", rw.musa_okumoto_error_pp, ro.musa_okumoto_error_pp, null, "ink"],
      ["Goel-Okumoto", rw.goel_okumoto_error_pp, ro.goel_okumoto_error_pp, null, "slate"],
      ["none", rw.none_error_pp, ro.none_error_pp, null, "ink"],
    ];
    const axis1 = top + step * rows.length - 8 + lift;
    const top2 = axis1 + (compact ? 128 : 120);
    const runRows: [string, number[]][] = [
      [compact ? "sBG per rerun, with the test" : "sBG, 20 reruns, with the test", data.amendment_3.refit.sbg_error_pp],
      [compact ? "sBG per rerun, without it" : "sBG, 20 reruns, without it", a.run7.sbg_error_pp],
    ];
    // ties within half a point stack upward, as in the reruns dot plot
    const stackH = (v: number[]) => Math.max(...[...new Set(v.map((u) => Math.round(u * 2)))].map((b) => v.filter((w) => Math.round(w * 2) === b).length));
    const runStep = Math.max(step, 16 + Math.max(...runRows.map((r) => stackH(r[1]))) * pitch) + (compact ? 24 : 0);
    const axis2 = top2 + runStep * runRows.length - 8 + lift;
    const H = axis2 + 32;
    const s = svg(W, H);
    host.style.aspectRatio = `${W} / ${H}`;
    const band = (y1: number, y2: number) => s.append(el("rect", { class: "tie", x: x(-3), y: y1, width: x(3) - x(-3), height: y2 - y1 }));
    const axis = (yy: number) => {
      s.append(el("line", { class: "axis", x1: x(lo), x2: x(hi), y1: yy, y2: yy }));
      for (const v of [-10, -3, 0, 3, 10, 15]) {
        s.append(el("line", { class: "axis", x1: x(v), x2: x(v), y1: yy, y2: yy + 6 }));
        s.append(el("text", { x: x(v), y: yy + 22, "text-anchor": "middle" }, String(v)));
      }
    };
    s.append(el("text", { class: "t-ink", x: 0, y: 16 }, compact ? "Error at 100 inputs, released sweep" : "Error at 100 inputs, points, released sweep"));
    s.append(el("circle", { class: "ring-ink", cx: 8, cy: 40, r: 5 }));
    s.append(el("text", { x: 20, y: 44 }, "with the test"));
    s.append(el("circle", { class: "dot-ink", cx: 136, cy: 40, r: 5 }));
    s.append(el("text", { x: 148, y: 44 }, "without it"));
    if (!compact) s.append(el("text", { x: x(3) + 8, y: 44 }, "sBG's 3-point target"));
    band(top - 16, axis1);
    s.append(el("line", { class: "grid", x1: x(0), x2: x(0), y1: top - 16, y2: axis1 }));
    rows.forEach(([name, w, o, ci, tone], i) => {
      const yy = top + i * step + lift;
      s.append(el("text", { class: tone === "accent" ? "t-accent" : tone === "slate" ? "t-slate" : "t-ink", x: compact ? L : 0, y: compact ? yy - 12 : yy + 4 }, name));
      if (ci) s.append(el("line", { class: "ci-accent", x1: x(ci[0]), x2: x(ci[1]), y1: yy + 10, y2: yy + 10 }));
      s.append(el("line", { class: "link-line", x1: x(w), x2: x(o), y1: yy, y2: yy }));
      s.append(el("circle", { class: `ring-${tone}`, cx: x(w), cy: yy, r: 6 }));
      s.append(el("circle", { class: `dot-${tone}`, cx: x(o), cy: yy, r: 6 }));
    });
    axis(axis1);
    s.append(el("text", { class: "t-ink", x: 0, y: top2 - 32 }, compact ? "sBG error per rerun, hpack and hyperlink" : "sBG error per rerun, points, hpack and hyperlink"));
    band(top2 - 16, axis2);
    s.append(el("line", { class: "grid", x1: x(0), x2: x(0), y1: top2 - 16, y2: axis2 }));
    runRows.forEach(([name, vals], i) => {
      const yy = top2 + i * runStep + (runStep - 16) + lift;
      s.append(el("text", { class: "t-ink", x: compact ? L : 0, y: compact ? yy - (stackH(vals) * pitch) - 10 : yy + 4 }, name));
      const seen = new Map<number, number>();
      for (const v of vals) {
        const b = Math.round(v * 2), k = seen.get(b) ?? 0;
        seen.set(b, k + 1);
        s.append(el("circle", { class: i === 0 ? "dot-muted" : "dot-accent", cx: x(Math.max(lo, Math.min(hi, b / 2))), cy: yy - k * pitch, r: 3 }));
      }
    });
    axis(axis2);
    host.replaceChildren(s);
  };
  draw();
  narrow.addEventListener("change", draw);
}

// AMENDMENT-5 pair matrix: per late-only mutant, 20 same-seed pairs (filled: both fail at one input; open: neither),
// where the AMENDMENT-6 trace saw the mutated line run, and the paired excess with its 95% interval.
export function drawPairs(host: HTMLElement, data: StudyData): void {
  const narrow = window.matchMedia("(max-width: 639px)");
  const groups: [string, string, string][] = [
    ["strategy module (hypothesis.py)", "In the strategy module", "Strategy module"],
    ["import-time code outside it", "Import-time code elsewhere", "Import-time code"],
    ["function bodies outside it", "Function bodies elsewhere", "Function bodies"],
  ];
  const ran: Record<string, string> = { test: "in test", import: "import", never: "never" };
  const draw = () => {
    const compact = narrow.matches;
    const a = data.amendment_5;
    const W = compact ? 360 : 560, L = compact ? 40 : 56, cell = compact ? 8 : 10, gap = 2;
    const gridW = 20 * (cell + gap) - gap;
    const XT = L + gridW + (compact ? 10 : 16);
    const X0 = XT + (compact ? 44 : 56), X1 = W - (compact ? 12 : 16), lo = -20, hi = 20;
    const x = (v: number) => X0 + ((v - lo) / (hi - lo)) * (X1 - X0);
    const pitch = compact ? 10 : 19, head = compact ? 14 : 32, top = compact ? 24 : 32;
    let y = top;
    const placed: { y: number; label?: string; row?: (typeof a.rows)[number] }[] = [];
    for (const [key, long, short] of groups) {
      const rows = a.rows.filter((r) => r.group === key);
      if (!rows.length) continue;
      y += head;
      placed.push({ y: y - (compact ? 8 : 14), label: `${compact ? short : long}, ${rows.length}` });
      for (const r of rows) { placed.push({ y, row: r }); y += pitch; }
    }
    const axisY = y + 4;
    const H = axisY + (compact ? 36 : 44);
    const s = svg(W, H);
    host.style.aspectRatio = `${W} / ${H}`;
    s.append(el("text", { class: "t-ink", x: 0, y: 14 }, compact ? "mutant id, 20 pairs" : "20 same-seed pairs per mutant"));
    s.append(el("text", { class: "t-ink", x: XT, y: 14 }, compact ? "line" : "line ran"));
    s.append(el("text", { class: "t-ink", x: X0, y: 14 }, compact ? "excess" : "paired excess, points"));
    s.append(el("line", { class: "grid", x1: x(0), x2: x(0), y1: top, y2: axisY }));
    for (const p of placed) {
      if (p.label) { s.append(el("text", { x: 0, y: p.y }, p.label)); continue; }
      const r = p.row!, cy = p.y;
      s.append(el("text", { x: L - 8, y: cy + 4, "text-anchor": "end" }, compact ? String(r.id) : `id ${r.id}`));
      for (let j = 0; j < r.pairs; j++) {
        const cx = L + j * (cell + gap);
        s.append(el("rect", { class: j < r.both ? "cell-both" : "cell-none", x: cx + 0.5, y: cy - cell / 2 + 0.5, width: cell - 1, height: cell - 1, rx: 2 }));
      }
      s.append(el("text", { class: r.line_ran === "never" ? "" : "t-ink", x: XT, y: cy + 4 }, ran[r.line_ran]));
      s.append(el("line", { class: "ci-ink", x1: x(r.excess_ci95[0]), x2: x(r.excess_ci95[1]), y1: cy, y2: cy }));
      s.append(el("circle", { class: "ring-ink", cx: x(r.excess_pp), cy, r: compact ? 3.5 : 5 }));
    }
    s.append(el("line", { class: "axis", x1: x(lo), x2: x(hi), y1: axisY, y2: axisY }));
    for (const v of compact ? [-20, 20] : [-20, 0, 20]) {
      s.append(el("line", { class: "axis", x1: x(v), x2: x(v), y1: axisY, y2: axisY + 6 }));
      s.append(el("text", { x: x(v), y: axisY + 22, "text-anchor": v === lo ? "start" : v === hi ? "end" : "middle" }, String(v)));
    }
    s.append(el("text", { x: L, y: axisY + 22 }, "pairs 1 to 20"));
    host.replaceChildren(s);
  };
  draw();
  narrow.addEventListener("change", draw);
}

// AMENDMENT-6 audit: each PBT's unmutated failure rate (run-8, run-10) beside the released late finds it records;
// PBTs with neither share one row per project, a stacked dot each.
export function drawAudit(host: HTMLElement, data: StudyData): void {
  const narrow = window.matchMedia("(max-width: 639px)");
  const draw = () => {
    const compact = narrow.matches;
    const a = data.amendment_6;
    const W = compact ? 360 : 560, RX0 = 8, RX1 = compact ? 176 : 300, BX0 = compact ? 200 : 344, BX1 = W - (compact ? 28 : 40);
    const rmax = 30, lmax = Math.max(...a.rows.map((r) => r.late_finds));
    const xr = (v: number) => RX0 + (v / rmax) * (RX1 - RX0);
    const xb = (v: number) => BX0 + (v / lmax) * (BX1 - BX0);
    type Line = { label: string; dots: { rate: number; ci: [number, number]; fails: boolean }[]; late: number };
    const lines: Line[] = [];
    for (const proj of ["hyperlink", "hpack"]) {
      const rows = a.rows.filter((r) => r.project === proj);
      const named = rows.filter((r) => r.late_finds > 0 || r.failures > 0);
      const rest = rows.filter((r) => !(r.late_finds > 0 || r.failures > 0));
      for (const r of named) {
        lines.push({ label: `${proj}, ${r.test}: ${r.failures} of ${r.sessions}`, late: r.late_finds,
          dots: [{ rate: (100 * r.failures) / r.sessions, ci: r.wilson95, fails: r.failures > 0 }] });
      }
      if (rest.length) {
        const n = rest[0].sessions;
        lines.push({ label: `${proj}, ${rest.length} other PBTs: 0 of ${n} each`, late: 0,
          dots: rest.map((r) => ({ rate: 0, ci: r.wilson95, fails: false })) });
      }
    }
    const pitch = 6, top = 40;
    let y = top;
    // label on its own line, then the marks; a stack rises from its base dot, which carries the interval
    const placed = lines.map((l) => {
      const markY = y + 32 + (l.dots.length - 1) * pitch;
      const out = { l, labelY: y + 4, markY };
      y = markY + (compact ? 30 : 24);
      return out;
    });
    const axisY = y + 4;
    const H = axisY + 48;
    const s = svg(W, H);
    host.style.aspectRatio = `${W} / ${H}`;
    s.append(el("text", { class: "t-ink", x: 0, y: 14 }, compact ? "unmutated failures, %" : "failure rate on unmutated code, %"));
    s.append(el("text", { class: "t-ink", x: BX0, y: 14 }, compact ? "late finds" : "released late finds"));
    s.append(el("line", { class: "grid", x1: xr(0), x2: xr(0), y1: top - 8, y2: axisY }));
    for (const p of placed) {
      s.append(el("text", { class: p.l.late > 0 ? "t-ink" : "", x: 0, y: p.labelY + 8 }, p.l.label));
      p.l.dots.forEach((d, k) => {
        const cy = p.markY - k * pitch;
        if (k === 0) s.append(el("line", { class: d.fails ? "ci-ink" : "ci-muted", x1: xr(d.ci[0]), x2: xr(d.ci[1]), y1: cy, y2: cy }));
        s.append(el("circle", { class: p.l.dots.length > 1 ? "tile-found" : d.fails ? "dot-ink" : "ring-ink", cx: xr(d.rate), cy, r: p.l.dots.length > 1 ? 2.5 : 5 }));
      });
      if (p.l.late > 0) {
        s.append(el("rect", { class: "late-bar", x: BX0, y: p.markY - 7, width: Math.max(2, xb(p.l.late) - BX0), height: 14, rx: 2 }));
        s.append(el("text", { class: "t-ink", x: xb(p.l.late) + 8, y: p.markY + 4 }, String(p.l.late)));
      } else {
        s.append(el("text", { x: BX0, y: p.markY + 4 }, "0"));
      }
    }
    s.append(el("line", { class: "axis", x1: xr(0), x2: xr(rmax), y1: axisY, y2: axisY }));
    for (const v of [0, 10, 20, 30]) {
      s.append(el("line", { class: "axis", x1: xr(v), x2: xr(v), y1: axisY, y2: axisY + 6 }));
      s.append(el("text", { x: xr(v), y: axisY + 22, "text-anchor": v === 0 ? "start" : "middle" }, String(v)));
    }
    s.append(el("line", { class: "axis", x1: BX0, x2: xb(lmax), y1: axisY, y2: axisY }));
    for (const v of [0, 10, 20]) {
      s.append(el("line", { class: "axis", x1: xb(v), x2: xb(v), y1: axisY, y2: axisY + 6 }));
      s.append(el("text", { x: xb(v), y: axisY + 22, "text-anchor": v === 0 ? "start" : "middle" }, String(v)));
    }
    s.append(el("text", { x: 0, y: H - 2 }, compact ? "this setup; finds: released sweep" : "rates in this pinned setup; late finds from the released sweep"));
    host.replaceChildren(s);
  };
  draw();
  narrow.addEventListener("change", draw);
}

// AMENDMENT-7 late finds by line reach (filled: in the test; tinted: import only; open: never) and hpack's paired excesses
export function drawReach(host: HTMLElement, data: StudyData): void {
  const narrow = window.matchMedia("(max-width: 639px)");
  const draw = () => {
    const compact = narrow.matches;
    const a = data.amendment_7;
    const W = compact ? 360 : 560, cell = compact ? 12 : 16, gap = compact ? 3 : 4;
    const perRow = Math.floor((W + gap) / (cell + gap));
    const keys: ("idn_21" | "decoded_3" | "hpack_22")[] = ["idn_21", "decoded_3", "hpack_22"];
    const cls = { test: "cell-both", import: "late-bar", never: "cell-none" };
    // on desktops the section heading carries the 100-session line, so the hpack rows get 14 units each and their ids stay apart
    let y = compact ? 24 : 0;
    const marks: SVGElement[] = compact ? [el("text", { class: "t-ink", x: 0, y: 14 }, "where the mutated line ran, 100 sessions")] : [];
    for (const k of keys) {
      const g = a.groups[k];
      y += 24;
      const parts = (["test", "import", "never"] as const).filter((c) => g.dynamic[c] > 0)
        .map((c) => `${g.dynamic[c]} ${c === "test" ? "in the test" : c === "import" ? "at import" : "never"}`);
      marks.push(el("text", { class: "t-ink", x: 0, y }, `${g.test}, ${g.n}`));
      if (compact) { y += 18; marks.push(el("text", { x: 0, y }, parts.join(", "))); }
      else marks.push(el("text", { x: W, y, "text-anchor": "end" }, parts.join(", ")));
      y += 12;
      g.ids.forEach((m, i) => {
        const cx = (i % perRow) * (cell + gap), cy = y + Math.floor(i / perRow) * (cell + gap);
        marks.push(el("rect", { class: cls[m.dynamic], x: cx + 0.5, y: cy + 0.5, width: cell - 1, height: cell - 1, rx: 2 }));
      });
      y += Math.ceil(g.ids.length / perRow) * (cell + gap);
    }
    // hpack pairs
    const P = a.paired, top = y + 40, pitch = compact ? 8 : 14;
    const X0 = compact ? 44 : 64, X1 = W - (compact ? 8 : 12);
    const x = (v: number) => X0 + (v / 100) * (X1 - X0);
    marks.push(el("text", { class: "t-ink", x: 0, y: top - 12 }, compact ? "hpack, 22 ids, 20 shared seeds each" : "hpack, 22 ids, paired excess over 20 shared seeds each, points"));
    marks.push(el("line", { class: "grid", x1: x(0), x2: x(0), y1: top, y2: top + P.rows.length * pitch }));
    P.rows.forEach((r, i) => {
      const cy = top + i * pitch + pitch / 2;
      if (!compact || i % 2 === 0) marks.push(el("text", { x: X0 - 8, y: cy + 4, "text-anchor": "end" }, compact ? String(r.id) : `id ${r.id}`));
      marks.push(el("line", { class: r.attributable ? "ci-ink" : "ci-muted", x1: x(Math.max(0, r.excess_ci95[0])), x2: x(r.excess_ci95[1]), y1: cy, y2: cy }));
      marks.push(el("circle", { class: r.attributable ? "dot-ink" : "ring-ink", cx: x(r.excess_pp), cy, r: compact ? 3 : 4 }));
    });
    const axisY = top + P.rows.length * pitch + 8;
    marks.push(el("line", { class: "axis", x1: x(0), x2: x(100), y1: axisY, y2: axisY }));
    for (const v of [0, 50, 100]) {
      marks.push(el("line", { class: "axis", x1: x(v), x2: x(v), y1: axisY, y2: axisY + 6 }));
      marks.push(el("text", { x: x(v), y: axisY + 22, "text-anchor": v === 0 ? "start" : v === 100 ? "end" : "middle" }, String(v)));
    }
    const u = P.unmutated_arm;
    marks.push(el("text", { x: 0, y: axisY + 46 }, compact ? `unmutated arm: ${u.failures} of ${u.sessions} fail` : `unmutated arm: ${u.failures} of ${u.sessions} sessions fail; ${P.attributable} of ${P.ids} attributable (dots), ${P.ids - P.attributable} not (rings)`));
    const H = axisY + 56;
    const s = svg(W, H);
    host.style.aspectRatio = `${W} / ${H}`;
    s.append(...marks);
    host.replaceChildren(s);
  };
  draw();
  narrow.addEventListener("change", draw);
}

// AMENDMENT-8 chains: a row per chain, a cell per session in released id order (ink: killed with an index; late tint:
// killed with none, a replay; open: not killed), three groups of 10, then the released row on the same axis.
export function drawDatabase(host: HTMLElement, data: StudyData): void {
  const narrow = window.matchMedia("(max-width: 639px)");
  const draw = () => {
    const compact = narrow.matches;
    const a = data.amendment_8;
    const n = a.ids.length;
    const W = compact ? 360 : 560, pitch = W / n, ch = compact ? 4 : 6, rowPitch = compact ? 6 : 8;
    const cls: Record<string, string> = { k: "cell-both", r: "late-bar", "-": "cell-none" };
    const marks: SVGElement[] = [];
    let y = 0;
    const one = (v: number) => v.toFixed(1);
    const strip = (codes: string, top: number) => {
      for (let i = 0; i < n; i++) {
        const c = codes[i];
        marks.push(el("rect", { class: cls[c], x: i * pitch + 0.5, y: top + 0.5, width: Math.max(1, pitch - 1.5), height: ch - 1, rx: 1 }));
      }
    };
    const head = (left: string, right: string) => {
      y += 20;
      marks.push(el("text", { class: "t-ink", x: 0, y }, left));
      if (compact) { y += 18; marks.push(el("text", { x: 0, y }, right)); }
      else marks.push(el("text", { x: W, y, "text-anchor": "end" }, right));
      y += 10;
    };
    const groups: [keyof typeof a.chains, string, string][] = [
      ["seeded_nodb", "A fresh database per session", `${one(a.chains.seeded_nodb.mean_kills)} kills a chain, ${one(a.chains.seeded_nodb.mean_kills_interval[0])} to ${one(a.chains.seeded_nodb.mean_kills_interval[1])}`],
      ["shareddb", "One database per chain, default phases", `${a.B1.a9.identical} of ${a.B1.a9.pairs} sessions match the group above`],
      ["shareddb_reuse", "One database per chain, replay on", `${one(a.chains.shareddb_reuse.mean_kills)} kills a chain, ${a.chains.shareddb_reuse.kills_without_index} of ${a.chains.shareddb_reuse.kills} with no index`],
    ];
    for (const [arm, left, right] of groups) {
      head(left, right);
      a.chains[arm].strips.forEach((codes, i) => strip(codes, y + i * rowPitch));
      y += a.chains[arm].strips.length * rowPitch + (compact ? 4 : 8);
    }
    head("Released sweep", `${a.released.kills} kills of ${n}, ${a.released.kills_without_index} with no index`);
    strip(a.released.codes, y);
    y += rowPitch + 12;
    marks.push(el("line", { class: "axis", x1: 0, x2: W, y1: y, y2: y }));
    for (const [pos, anchor] of [[1, "start"], [Math.round(n / 3), "middle"], [Math.round((2 * n) / 3), "middle"], [n, "end"]] as [number, string][]) {
      const cx = (pos - 0.5) * pitch;
      marks.push(el("line", { class: "axis", x1: cx, x2: cx, y1: y, y2: y + 6 }));
      marks.push(el("text", { x: anchor === "start" ? 0 : anchor === "end" ? W : cx, y: y + 22, "text-anchor": anchor }, String(pos)));
    }
    y += 22;
    if (compact) {
      marks.push(el("text", { x: 0, y: y + 22 }, "chain position, released id order"));
      y += 30;
    } else {
      marks.push(el("text", { x: 0, y: y + 22 }, `chain position: the ${n} hyperlink mutants in released id order`));
      y += 30;
    }
    const s = svg(W, y);
    host.style.aspectRatio = `${W} / ${y}`;
    s.append(...marks);
    host.replaceChildren(s);
  };
  draw();
  narrow.addEventListener("change", draw);
}

// AMENDMENT-10/11: the released row (ink: an idn find; tint: another test's kill), the default arm's 40 shared seeds over
// unmutated hyperlink and the 75 mutants (ink: the test fails), then Binomial(75, p) with the released values as rings.
export function drawDefaults(host: HTMLElement, data: StudyData): void {
  const narrow = window.matchMedia("(max-width: 639px)");
  const draw = () => {
    const compact = narrow.matches;
    const a = data.amendment_10;
    const n = a.ids.length;
    const W = compact ? 360 : 560, L = compact ? 10 : 16, pitch = (W - L) / n;
    const marks: SVGElement[] = [];
    let y = 0;
    const head = (left: string, right: string) => {
      y += 20;
      marks.push(el("text", { class: "t-ink", x: 0, y }, left));
      if (compact && right) { y += 18; marks.push(el("text", { x: 0, y }, right)); }
      else if (right) marks.push(el("text", { x: W, y, "text-anchor": "end" }, right));
      y += 10;
    };
    const cell = (cls: string, x: number, top: number, h: number) =>
      marks.push(el("rect", { class: cls, x: x + 0.5, y: top + 0.5, width: Math.max(1, pitch - 1.5), height: h - 1, rx: 1 }));
    // 1. the released row
    const r = a.released;
    head(compact ? `Released sweep, ${r.kills} kills of ${n}` : "Released sweep, one cell per mutant", compact ? "" : `${r.kills} kills of ${n}: ${r.idn_finds} by this test, ${r.other_test_kills.length} by other tests`);
    const relCls: Record<string, string> = { k: "cell-both", o: "late-bar", "-": "cell-faint" };
    const rh = compact ? 6 : 10;
    for (let i = 0; i < n; i++) cell(relCls[r.codes[i]], L + i * pitch, y, rh);
    y += rh + (compact ? 8 : 12);
    // 2. the seed matrix, default arm
    const s = a.seeds, rp = compact ? 3 : 5;
    head(`${s.rows.length} shared seeds, the fork's defaults`, compact ? `left column: unmutated, ${s.unmutated_failures} fail` : `left column: unmutated hyperlink, ${s.unmutated_failures} of ${s.rows.length} fail`);
    // one path per row and mark (3,040 cells as 80 paths), each cell its own sub-path
    const cw = Math.max(1, pitch - 1.5), chh = rp - 1;
    const sub = (cx: number, top: number) => `M${(cx + 0.5).toFixed(2)} ${(top + 0.5).toFixed(2)}h${cw.toFixed(2)}v${chh}h${(-cw).toFixed(2)}z`;
    s.rows.forEach((row, j) => {
      const top = y + j * rp;
      const d: Record<string, string> = { x: "", "-": "" };
      d[row[0] === "x" ? "x" : "-"] += sub(0, top);
      for (let i = 0; i < n; i++) d[row[i + 1] === "x" ? "x" : "-"] += sub(L + i * pitch, top);
      if (d.x) marks.push(el("path", { class: "cell-both", "data-seed": j + 1, d: d.x }));
      if (d["-"]) marks.push(el("path", { class: "cell-faint", "data-seed": j + 1, d: d["-"] }));
    });
    y += s.rows.length * rp + (compact ? 8 : 12);
    // 3. the independent-seed reference
    const ref = a.reference, maxK = 40;
    head("One pass with a seed per mutant, a model", compact ? `central 95%: ${ref.central[0]} to ${ref.central[1]} kills` : `Binomial(${n}, ${ref.failures} of ${ref.sessions}): central 95%, ${ref.central[0]} to ${ref.central[1]} kills`);
    const bw = W / (maxK + 1), x = (k: number) => (k + 0.5) * bw;
    const bh = compact ? 60 : 120, top = y + 24, base = top + bh;
    const peak = Math.max(...ref.pmf.slice(0, maxK + 1));
    for (let k = 0; k <= maxK; k++) {
      const h = (ref.pmf[k] / peak) * bh;
      if (h < 0.5) continue;
      const inside = k >= ref.central[0] && k <= ref.central[1];
      marks.push(el("rect", { class: inside ? "bar-ok" : "bar-ok-muted", x: k * bw + 1, y: base - h, width: bw - 2, height: h, rx: 1 }));
    }
    marks.push(el("line", { class: "axis", x1: 0, x2: W, y1: base, y2: base }));
    marks.push(el("line", { class: "cursor", x1: x(ref.expected), x2: x(ref.expected), y1: top - 16, y2: base }));
    marks.push(el("text", { class: "t-ink", x: x(ref.expected) + 6, y: top - 6 }, `expected ${ref.expected.toFixed(2)}`));
    const rings: [number, string, number][] = [[r.idn_finds, compact ? `${r.idn_finds} finds` : `${r.idn_finds} released finds`, base - (compact ? 50 : 100)], [r.kills, compact ? `${r.kills} kills` : `${r.kills} released kills`, base - (compact ? 28 : 60)]];
    for (const [k, label, ly] of rings) {
      marks.push(el("line", { class: "link-line", x1: x(k), x2: x(k), y1: ly + 6, y2: base - 6 }));
      marks.push(el("circle", { class: "ring-accent", cx: x(k), cy: base, r: compact ? 4 : 5 }));
      marks.push(el("text", { class: "t-accent", x: x(k) + 6, y: ly + 4 }, label));
    }
    for (const k of [0, ref.central[0], ref.central[1], maxK]) {
      marks.push(el("line", { class: "axis", x1: x(k), x2: x(k), y1: base + 8, y2: base + 14 }));
      marks.push(el("text", { x: k === 0 ? 0 : k === maxK ? W : x(k), y: base + 30, "text-anchor": k === 0 ? "start" : k === maxK ? "end" : "middle" }, String(k)));
    }
    y = base + 30;
    if (!compact) {
      marks.push(el("text", { x: 0, y: y + 22 }, `test_hostnames_idn kills in one pass over the ${n} mutants`));
      y += 30;
    } else y += 6;
    const out = svg(W, y);
    host.style.aspectRatio = `${W} / ${y}`;
    out.append(...marks);
    host.replaceChildren(out);
  };
  draw();
  narrow.addEventListener("change", draw);
}
