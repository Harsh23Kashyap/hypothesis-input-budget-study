// Port of the /ui kit's segmented control (kit/navigation/segmented-control.html, after transitions.dev 16-tabs-sliding):
// one tab stop, arrow keys move the selection, a sliding pill marks the chosen view.
export function segmented(bar: HTMLElement, onChange: (value: string) => void): { set(value: string): void } {
  const pill = bar.querySelector<HTMLElement>(".t-tabs-pill")!;
  const tabs = [...bar.querySelectorAll<HTMLButtonElement>(".t-tab")];
  const moveTo = (tab: HTMLElement) => {
    pill.style.transform = `translateX(${tab.offsetLeft}px)`;
    pill.style.width = `${tab.offsetWidth}px`;
  };
  const active = () => tabs.find((t) => t.getAttribute("aria-selected") === "true") ?? tabs[0];
  const select = (tab: HTMLButtonElement, focus: boolean, notify = true) => {
    tabs.forEach((t) => { const on = t === tab; t.setAttribute("aria-selected", on ? "true" : "false"); t.tabIndex = on ? 0 : -1; });
    if (focus) tab.focus();
    moveTo(tab);
    bar.dataset.state = tab.dataset.value;
    if (notify) onChange(tab.dataset.value ?? "");
  };
  tabs.forEach((tab) => tab.addEventListener("click", () => select(tab, false)));
  bar.addEventListener("keydown", (e) => {
    const i = tabs.indexOf(document.activeElement as HTMLButtonElement);
    if (i < 0) return;
    const k = ({ ArrowRight: (i + 1) % tabs.length, ArrowLeft: (i - 1 + tabs.length) % tabs.length, Home: 0, End: tabs.length - 1 } as Record<string, number>)[e.key];
    if (k === undefined) return;
    e.preventDefault();
    select(tabs[k], true);
  });
  requestAnimationFrame(() => moveTo(active()));
  addEventListener("resize", () => moveTo(active()));
  if (document.fonts) void document.fonts.ready.then(() => moveTo(active()));
  return { set(value: string) { const t = tabs.find((x) => x.dataset.value === value); if (t) select(t, false, false); } };
}
