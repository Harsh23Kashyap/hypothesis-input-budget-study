import type { HpackPair } from "./data";

export function renderReachTable(body: HTMLTableSectionElement, rows: HpackPair[]): void {
  body.replaceChildren(...rows.map((row) => {
    const tr = document.createElement("tr");
    const id = document.createElement("th");
    id.scope = "row";
    id.textContent = String(row.id);
    const estimate = document.createElement("td");
    const value = document.createElement("span");
    value.textContent = `${row.excess_pp.toFixed(2)} points`;
    const interval = document.createElement("span");
    interval.className = "reach-table__interval";
    interval.textContent = `95% interval: ${row.excess_ci95[0].toFixed(2)} to ${row.excess_ci95[1].toFixed(2)}`;
    estimate.append(value, interval);
    const result = document.createElement("td");
    result.textContent = row.attributable ? "Detected" : "Not detected";
    tr.append(id, estimate, result);
    return tr;
  }));
}
