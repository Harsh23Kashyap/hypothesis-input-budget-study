# Unslop review

Method: the /ui unslop guide (`unslop/GUIDE.md`, `references/signs.md`, `references/tokens.md`), unslop by Damir Sokolovsky, CC BY 4.0. The audit started from a first build, so this is polish mode on a page designed from `UI-SPEC.md`, not a rescue of an existing screen.

## Direction

- Product: a study site that reproduces Fig. 24 of the Python PBT paper from its released sweep and lets a reader check whether 100 Hypothesis inputs were enough for one project.
- Character: exact, sober, a little warm.
- World: a testing lab notebook: ruled sheets, a pencil line drawn at input 100, oxide-red ink kept for the one mark that matters.
- Moments: the input ruler in the hero window (the cumulative count of found mutations on a log axis, the 100-input rule, the 101 to 500 band and where each model puts the count at 500), and the interval chart where the interval for D crosses zero.
- Signature: the rust 100-input rule, drawn in every figure and in each project's strip, nowhere else.

## The nine passes

1. Spacing. Every margin, padding and gap is on 8, 16, 24, 32, 48, 64 (slop_scan: 0 off-grid values in `src/` and `index.html`). Table rows share one 16px padding; readout rows one 8px gap; the four method steps one 24px gap.
2. Color. One neutral ramp tinted toward the lichen green, three text roles (spruce ink, moss muted, rust for links and the one figure that matters), one accent. No hue gradients, glows or coloured shadows; the only gradient is the one-colour link underline. Hairlines are ink at 14%.
3. Icons. Lucide only, four icons (sun-moon, menu, play, download), unified to 18px and stroke 1.5 in this pass (they were 16 and 20 at stroke 2), all `currentColor`.
4. Copy. Headings carry no trailing period; no exclamation marks or hype words; every error figure says what it is measured against (points against the observed 86.4%). The humanizer pass removed two staged reveals ("and nothing else:", "the gap this study is about:") and a list of three in the close; `factcheck.py` reported all facts preserved.
5. Type. Petrona for headings, Hanken Grotesk for text, figures and controls; weights 400 and 500; sentence case; tabular figures in tables and readouts; no italic; negative tracking only on 32px and larger display text.
6. Layout. Sections and their order follow the plan. The dealt `centred` hero is the stacked layout the guide calls the template default, but with the large product view below it ("text over a large product view below it"), which the guide allows; every other section is a left split on column 7.
7. Details. Controls 8px radius, frames 12px; the segmented control's 12px outer radius with 4px padding holds 8px tabs (nested radius adds up). Counts are plain text, not pills.
8. Visuals. No filler: the two moments are data charts drawn from the validated results; the method is a numbered list because it is a real sequence.
9. Motion. One easing curve, `cubic-bezier(0.22, 1, 0.36, 1)`, for every transition; the width transition from the kit's segmented control was removed (transform only). One entrance on load (the hero words, 8px rise, 60ms stagger over four items); one scroll moment inside its own section; playback starts only on a click and ends after five steps.

## AMENDMENT-2 pass (9 Dec, 22:50 to 23:38)

The fixed-cohort results changed the copy and one chart, so the nine passes were walked again over what changed, in order:

1. Spacing. Paper, reproduction, extension, limits and sources are sized to their content (`.section--fit`), so every gap between sections is one 192px rhythm at 1440 (96 bottom plus 96 top) instead of a full screen with its lower 40% empty. Hero readouts' gap 16px to 8px. slop_scan: 0 off-grid values.
2. Color. No new colour. In the interval chart the held-fixed intervals use ink and rust at full weight; the projects-resampled and validator intervals use the muted role, so the result that is supported reads first and the wider ones read as context.
3. Icons. None added; four Lucide icons at 18px, stroke 1.5. The disclosure marker (the browser's own triangle, in rust) is back after `display: flex` had removed it.
4. Copy. Every claim sits under a heading that names its setting ("Primary result, the 37 projects held fixed", "Primary result, projects resampled", "Every model, the 37 projects held fixed", "Every model, projects resampled"); one humanizer edit ("speaks to" to "applies to"); `factcheck.py`: all facts preserved; copy-lint 0 FAIL.
5. Type. No new size or weight; table cells never hyphenate, so "under 0.1" no longer breaks as "un-der" on a phone.
6. Layout. The interval chart has two panels with a row per setting and its validator beneath; under 640px it redraws on a 360-unit canvas with labels above the rows instead of scrolling sideways. The project table keeps 560px on phones and scrolls in its labelled region.
7. Details. Disclosure summaries 44px tall with a hanging marker (`list-style-position: outside`), text on the column edge; table project buttons at least 44px wide.
8. Visuals. No decoration added; the only new marks are the fixed-cohort intervals from results/run-5 and results/amendment-2-validation.json.
9. Motion. Unchanged: one entrance, one scroll moment in its own section, user-started finite playback.

## Slop check (app/slop_check.md)

Concept line: a lab notebook for one question, whether 100 Hypothesis inputs predict what 500 find, with the rust 100-input rule as the one mark that matters.

### Round 1 (images from browser round r6: .site-verify/screenshots/home and shots/tiles from r5)

First glance: the first screen reads as a study with a working figure, the ruler and four readouts that name both settings of the primary; the dark band reads as a tool.

| ID | Score | Evidence (screen, region, what) | Fix (values) |
|---|---|---|---|
| T1 | 8 | Hero: the ruler and the 100-input rule come from the sweep and recur in each project strip; the interval chart's two settings come from run-3 and run-5; centred title over a framed figure is a common skeleton | none |
| T2 | 9 | Lichen ground `#EEF3EC`, spruce ink, rust `#863803`; no cream, violet or neon | none |
| T3 | 10 | No gradients, glows or glass | none |
| T4 | 9 | One accent: primary action, the rule, the sBG marks; slate for Goel-Okumoto only | none |
| T5 | 8 | Hero: the title is largest; the two primary results sit in the readouts at body size | none |
| T6 | 9 | Readouts and the project table are rows with hairlines; one frame per figure | none |
| T7 | 8 | Dealt centred hero over a large figure; sections below are left splits | none |
| T8 | 8 | 1440: sections now end with their content, gaps one rhythm; 390 `#check`: the project table's five columns wrap to one word per line | table 560px wide in its scroll region under 640px |
| T9 | 8 | 390 `#check` table: "un-der 0.1", "cryptocon-ditions" from automatic hyphenation | `hyphens: manual` on `.data-table th, td` |
| T10 | 10 | Four Lucide icons, 18px, stroke 1.5 | none |
| T11 | 9 | Controls 8px, frames 12px, segmented 12 outer and 4 padding | none |
| T12 | 9 | Settings named in every result heading; numbers with units and references | none |
| T13 | 8 | Disclosure summaries about 24px tall with no marker (`display: flex`), so they read as plain text | `display: list-item; min-height: 44px; padding: 8px 0` |
| T14 | 10 | No illustration | none |
| T15 | 9 | Interval chart: one question per panel, the supported interval in ink, the others muted; tie band in the late tint | none |
| T16 | 9 | Loading, error with Retry, empty compare, playback states, storage fallback (toolkit QA) | none |
| T17 | 9 | One entrance (transform only), one scroll moment, finite playback, reduced motion | none |
| T18 | 10 | `prt contrast` 28 of 28 pairs; body text 7:1 or more in both themes | none |

Screen scores: desktop-light 8, mobile-light 8 (T8, T9, T13), desktop-dark 8.
Worst 3: 1. T13 disclosures without a marker or a 44px row. 2. T9 hyphenated table cells on phones. 3. T8 wrapped project table on phones. All three fixed before round 2.
Verdict: PASS (every tell 8 or more, no B tell under 8); the three fixes were applied anyway and every tell re-scored.

### Round 2 (final build: .site-verify from r8, qa/screenshots from r9)

| ID | Score | Evidence (screen, region, what) | Fix (values) |
|---|---|---|---|
| T1 | 8 | as round 1 | none |
| T2 | 9 | as round 1 | none |
| T3 | 10 | as round 1 | none |
| T4 | 9 | rust also on the disclosure markers, which are the page's open-close affordance | none |
| T5 | 8 | as round 1 | none |
| T6 | 9 | as round 1 | none |
| T7 | 8 | as round 1 | none |
| T8 | 9 | 390 `#check`: table columns hold their width and scroll inside the labelled region; summaries on the column edge with a hanging marker | none |
| T9 | 9 | no split words in tables at 390 | none |
| T10 | 10 | as round 1 | none |
| T11 | 9 | as round 1 | none |
| T12 | 9 | as round 1 | none |
| T13 | 9 | summaries 44px rows with a visible marker; table buttons at least 44px wide (gate tap-size cleared) | none |
| T14 | 10 | as round 1 | none |
| T15 | 8 | phone interval chart: the "held fixed, B = 10,000" label crosses the tie band's tint; readable, the busiest spot of the chart | none this round |
| T16 | 9 | as round 1; QA 43 of 43 | none |
| T17 | 9 | as round 1 | none |
| T18 | 10 | as round 1 | none |

Screen scores: desktop-light 8, mobile-light 8, desktop-dark 8.
Verdict: PASS (every tell 8 or more, no B tell under 8).

### Round 3 (final build after taste rounds 2 and 3: private/scratch/site-r11 probes p3 to p5 at 1440x900 and 390x844, then r14-final)

| ID | Score | Evidence (screen, region, what) | Fix (values) |
|---|---|---|---|
| T1 | 8 | Fig. 24 is now drawn from the released sweep with the paper's printed shares as rings; the limits show the 37 projects as tiles; both from data.json | none |
| T2 | 9 | as round 2 | none |
| T3 | 10 | as round 2 | none |
| T4 | 9 | rust also on the paper's rings in Fig. 24 and on the two late-find tiles | none |
| T5 | 8 | as round 2 | none |
| T6 | 9 | the project table is two tables of 13 rows side by side on desktop, same columns and widths | none |
| T7 | 8 | as round 2 | none |
| T8 | 8 | 1440: every section is one screen (the application two) with its content centred, so paper and sources keep about a quarter of the screen empty above and below; 390: the project table fits the screen and its Rule cells wrap to two or three lines | none this round |
| T9 | 9 | no split words; "under 0.1" breaks at its space on phones | none |
| T10 | 10 | eight Lucide icons, stroke 1.5: four in the interface, four on the source lines | none |
| T11 | 9 | as round 2 | none |
| T12 | 9 | headings name the study object and its count (37 projects, 2 of 26, one of 26) | none |
| T13 | 9 | as round 2 | none |
| T14 | 10 | as round 2 | none |
| T15 | 8 | phone Fig. 24: chart text about 11px; its 350 tick label ran into 500 and is dropped on phones | 350 label hidden under 640px |
| T16 | 9 | QA 43 of 43; the 200% text check caught the tile legend squeezed as SVG text, moved to HTML | legend and caption in HTML |
| T17 | 9 | as round 2 | none |
| T18 | 10 | as round 2; the new tiles use the existing accent and control tokens | none |

Screen scores: desktop-light 8, mobile-light 8, desktop-dark 8 (not re-shot in dark by hand; verify.mjs and QA cover both themes).
Verdict: PASS (every tell 8 or more, no B tell under 8).

## Self-check judgement rows (core/self-check.md)

- Reading measure: paragraphs capped at 68ch, the statement at 30ch, disclosures at 68ch.
- Type floor: heading top margins come from section padding; display text at most 128px (the closing name); tracking never below -0.03em; chart text 13px in its viewBox.
- Hover is a bonus: every `:hover` rule sits inside `@media (hover: hover) and (pointer: fine)`; nothing is reachable only by hover.
- UI states: loading (`aria-busy`), error with Retry, corrupt data, empty compare prompt, playback idle, playing, paused and done, theme system, light and dark, disclosures open and closed.
- Edge cases: the longest project name (cryptoconditions, 16 characters) no longer hyphenates in the table; tables and the ruler scroll inside named regions at 250% text; storage denied and corrupt preferences fall back to defaults; reduced motion jumps playback to its last step.
- 6-pillar audit: website/UI-REVIEW.md, 19 of 24, every pillar at 3 or more.

## Run status and final lines

Run after the last fix, on the final build (SITE_URL=https://pbt-input-budgets.pages.dev/), 10 Dec: slop_scan.py by hand at 00:41; verify.mjs and toolkit QA in browser round r14-final (00:41 to 00:43). The taste gate's last verdict is round 3 (r12, 00:33); the build then closed itself.

| Check | Final line |
|---|---|
| slop_scan.py website/src website/index.html | 0 signs (0 gating *) |
| verify.mjs --min-seo 60 | [verify] PASS: 0 failures, 1 warnings (title 72 characters; noindex stays until Harsh publishes, so the indexing finding is stated, not fixed) |
| taste gate | GATE: OPEN 15 (rounds used up) at round 3 of the final build (round 1 FAIL 32, round 2 FAIL 21); every open item a house rule named with its research-site reason in TASTE_REVIEW.md, plus two fixes after the gate closed (tile legend in HTML, phone tick label) |
| toolkit QA | QA PASS: 43 passed, 0 failed (Lighthouse desktop: performance 100, accessibility 100, best practices 100, SEO 66 from noindex) |


## AMENDMENT-3 pass (10 Dec, 12:10 to 13:41)

The 20 database-free reruns and the panel reframe changed the copy, two charts and three figures, so the direction was written again and the nine passes walked over the new build in order.

### Direction

- Product: a study site that reproduces Fig. 24 of the Python PBT paper from its released sweep, leads with the sealed result (inconclusive across projects), shows 20 fresh reruns of the two projects that hold every late find, and lets a reader check one project's 100-input budget.
- Character: exact, sober, willing to say what failed.
- World: a testing lab notebook: ruled sheets, a pencil line at input 100, oxide-red ink for the one mark that matters.
- Moments: the input ruler in the hero, and the rerun dot plots where one hyperlink test carries almost every late find.
- Signature: the rust 100-input rule, now also drawn in the paper section's method diagram; the released value is the one rust ring in each rerun row.

### The nine passes

1. Spacing. New blocks on 8, 16, 24, 32, 48 only (slop_scan 0 signs); the limits list tightened to 16px gaps and 8px rule padding so the section fits one screen at 1440; the closing padding is nav plus 24 above and 64 below, so its content ends at 836.
2. Color. No new hue. Reruns are ink dots, the released sweep a rust ring, the run without test_hostnames_idn slate; the ledger bars slate, the one failed record's missing checks in rust.
3. Icons. None added; the four Lucide icons stay at 18px, stroke 1.5.
4. Copy. Every result sits under a heading that names its setting ("Sealed result, the 37 projects resampled", "Sealed hypothesis, the 37 projects resampled", "Post hoc, within these 37 projects only", "20 database-free reruns of hpack and hyperlink", "One hyperlink PBT in this setup"); the word "supported" no longer appears in the hero; the hyperlink result is framed as a difference in setup and a question for the authors. Humanizer rules applied by hand (no staged reveals, no virtue words, no lists of three in a row); copy-lint 0 FAIL.
5. Type. No new size or weight; chart text 13px in each viewBox.
6. Layout. The hero window lost its frame and sits on the page lines (chart in columns 1 to 6, readouts from the split line, the playback readout on the left line and its button on the column end); the cohort tiles moved into the limits split's right column (7 a row), and the check ledger into the sources split under the source list, so both splits top-align.
7. Details. A closed disclosure lays out only its summary, so hidden detail no longer counts as ink below a section.
8. Visuals. Three new data visuals, all from data.json: the rerun dot plots (results/run-7 and the test_hostnames_idn check), the check ledger (the four validation records), and the method diagram (the counting rule drawn on the input ruler, no numbers beyond the axis).
9. Motion. Unchanged: one entrance, one scroll moment in its own section, user-started finite playback.

### Slop check, round 4 (images: .site-verify/screenshots/home from r16 and r22, qa/screenshots from r20 and r23)

Concept line: a lab notebook for one question, whether 100 Hypothesis inputs predict what 500 find, with the rust 100-input rule as the one mark that matters.

| ID | Score | Evidence (screen, region, what) | Fix (values) |
|---|---|---|---|
| T1 | 9 | desktop hero and #reruns: the ruler, the dot plots and the ledger come from this study's own results; no competitor could ship them | none |
| T2 | 9 | lichen ground, spruce ink, rust accent; no cream, violet or neon | none |
| T3 | 10 | no gradients, glows or glass | none |
| T4 | 9 | one accent: primary action, the rule, sBG marks, the released ring; slate for the control and the post hoc row | none |
| T5 | 8 | hero: the title leads, the sealed result is the third readout at body size | none |
| T6 | 9 | readouts, limits and sources are ruled rows; one frame per figure | none |
| T7 | 8 | dealt centred hero over a figure on the page lines; left splits below | the hero frame removed (on the lines now) |
| T8 | 8 | 1440: every section one screen, the application two; 390: stacked sections take two screens, gaps within 60% of the median | phone sections min-height two screens; phone Fig. 24 and tiles taller |
| T9 | 9 | two families, weights 400 and 500, sentence case | none |
| T10 | 10 | four Lucide icons, 18px, stroke 1.5 | none |
| T11 | 9 | controls 8px, frames 12px | none |
| T12 | 9 | headings name the setting and the object; no hype; failures stated plainly | none |
| T13 | 9 | tap targets 44px; no control under the fixed bar | none |
| T14 | 10 | no stock art | none |
| T15 | 8 | rerun dot plots: one series per row, ties stacked so all 20 runs show; the row without test_hostnames_idn stacks 11 dots at 1 | none |
| T16 | 9 | loading, error with Retry, empty compare and export states pass in QA 43 of 43 | none |
| T17 | 9 | motion spec unchanged | none |
| T18 | 10 | palette contrast report unchanged; new marks reuse the tokens | none |

Screen scores: desktop-light 9, mobile-light 8, desktop-dark 8.
Verdict: PASS (every tell 8 or more, no B tell under 8).

### Self-check judgement rows (core/self-check.md)

- Reading measure: paragraphs at 68ch, the readouts' column at 628px.
- Type floor: nothing under 13px; chart text 13px in its viewBox (it does not grow with the browser's text size; QA's 200% and 250% checks pass and the cropped shots read cleanly).
- Hover is a bonus: all hover rules inside `(hover: hover) and (pointer: fine)`.
- UI states: as before, plus the readout's rerun rows only for hpack and hyperlink, and the export's `fresh_runs` block, which the bundled checker compares to data.json (QA: ACCEPT, claims C4, C11, C13, C34, C41).
- Edge cases (references/edge-cases.md): long test names (test_hostnames_idn) wrap in text and sit on their own line in the chart; storage denied falls back to defaults; corrupt data shows the error with Retry.

### Run status and final lines (after the last fix, on the final build, SITE_URL=https://pbt-input-budgets.pages.dev/)

| Check | Final line |
|---|---|
| slop_scan.py website/src website/index.html | 0 signs (0 gating *) (13:28) |
| verify.mjs --min-seo 60 | [verify] PASS: 0 failures, 1 warnings (round r22, 13:30; the warning is the 72-character title; the page is noindex on purpose until Harsh publishes, so the SEO floor is lowered and the indexing finding is stated, not fixed) |
| taste gate | GATE: OPEN 4 (rounds used up) at round 3 (r21, 13:29; round 1 FAIL 11, round 2 FAIL 7); the four open items and their research-site reasons are in TASTE_REVIEW.md. A later gate call prints GATE: OFF because round 3 closed the build. |
| toolkit QA | QA PASS: 43 passed, 0 failed (r23, 13:40; r22 failed only on a Chrome launch timeout in the mobile Lighthouse step and was rerun unchanged; Lighthouse desktop 100/100/100, SEO 66 from noindex) |


## AMENDMENT-4 pass (10 Dec 15:10 to 11 Dec 00:20)

The 400 unmutated-baseline sessions and the refit without test_hostnames_idn added two sections, two figures and a readout row, so the direction was written again and the nine passes walked over the new build in order. Method: unslop by Damir Sokolovsky, CC BY 4.0 (`unslop/GUIDE.md`, `references/signs.md`, `references/tokens.md`); polish mode, since the audit found few signs.

### Direction

- Product: a study site that reproduces Fig. 24 of the Python PBT paper from its released sweep, reports the sealed extension result (inconclusive), and shows that one hyperlink PBT fails on unmutated code in 97 of 400 sessions here, then lets a reader check one project's 100-input budget.
- Character: exact, sober, careful with blame.
- World: a testing lab notebook: ruled sheets, a pencil line at input 100, oxide-red ink for the one mark that matters.
- Moments: the input ruler in the hero, reused in #baseline to count failing sessions of test_hostnames_idn by input; the refit dumbbell where each model's error moves when the test is removed.
- Signature: the rust 100-input rule, drawn in every figure; in #baseline the failures after input 100 are the rust ticks.

### The nine passes

1. Spacing. New values on 8, 16, 24 only (slop_scan 0 signs). The application back to exactly 1,800px at 1440 (band head 24, table top 16); phone sources list gaps 16 and ledger 24 under it; the three result sections' figures drawn taller so the gaps between sections sit within 25% of the median.
2. Color. No new hue. Baseline ticks ink within 100 inputs and rust after it; refit rings with the test and filled dots without it, sBG in rust, Goel-Okumoto in slate.
3. Icons. None added; four Lucide icons in the interface and four on the source lines, 18 and 24px, stroke 1.5.
4. Copy. Two headings got their noun and count; the refit lead no longer says "sensitivity analysis" twice; "not an error in the paper" became "a difference in setup between the released sweep and this environment" (one fewer contrast frame); the limits item now says the authors' setup and the fixed-cohort refit are both unrun; the ledger row reads "AMENDMENT-4, 400 baseline sessions". /humanizer --doc on the changed copy (private/scratch/site-a4/copy-r2-before.txt and copy-r2.txt); factcheck.py: numbers kept, one scope-word warning ("not" in the old limits heading), meaning held by the rewritten body.
5. Type. No new size or weight; the sources opening paragraph moved from the 20px lead to body size, since it is a list of match counts, not a lead.
6. Layout. Sections and their order unchanged; #baseline and #refit keep the page's left split on column 7.
7. Details. Radii unchanged (controls 8, frames 12); the refit chart keeps one axis per panel.
8. Visuals. No decoration; the two new figures read results/run-8 and results/amendment-4 values through data.json.
9. Motion. Unchanged: one entrance, one scroll moment in its own section, user-started finite playback.

### Slop check, round 5 (images: .site-verify/screenshots/home from r33 and r34; private/scratch/r2shots crops at 1440 and 390; qa/screenshots from r34)

Concept line: a lab notebook for one question, whether 100 Hypothesis inputs predict what 500 find, with the rust 100-input rule as the one mark that matters.

First glance: desktop-light reads as a study with a working figure on every screen; mobile-light leads with the question and the ruler; desktop-dark keeps the same order with lifted accents.

| ID | Score | Evidence (screen, region, what) | Fix (values) |
|---|---|---|---|
| T1 | 9 | #baseline: the hero's own ruler counts 97 failing sessions of one named test; no other study could ship it | none |
| T2 | 9 | lichen ground, spruce ink, rust accent; dark `#0F1912` with `#EF9365` | none |
| T3 | 10 | no gradients, glows or glass | none |
| T4 | 9 | one accent; slate only for Goel-Okumoto and the post hoc row | none |
| T5 | 8 | hero: the title leads, the sealed result is the third readout at body size | none |
| T6 | 9 | readouts, limits and sources are ruled rows; one frame per figure | none |
| T7 | 8 | dealt centred hero over a figure on the page lines; left splits below | none |
| T8 | 8 | 1440 #baseline: the figure is now taller than its text column (708 against about 500px); phone sections two screens each with gaps 266 to 281px around the new sections | none |
| T9 | 9 | two families, weights 400 and 500, sentence case, tabular figures | none |
| T10 | 10 | Lucide only, no emoji | none |
| T11 | 9 | controls 8px, frames 12px | none |
| T12 | 9 | every result heading names its setting and count; no hype; the flaky test framed as a setup difference | none |
| T13 | 9 | tap targets 44px; nothing under the fixed bar | none |
| T14 | 10 | no stock art | none |
| T15 | 8 | #baseline on a log axis: the curve sits in the right third, with a flat zero run from input 1 to 65 on the left; that is the data, and the 100 rule splits the ticks | none |
| T16 | 9 | loading, error with Retry, empty compare, export; QA 44 of 44, with a new step that checks the hyperlink readout's "fails in 97 of 400 sessions" | none |
| T17 | 9 | motion spec unchanged | none |
| T18 | 10 | palette contrast report unchanged; the new marks reuse the tokens | none |

Screen scores: desktop-light 8, mobile-light 8, desktop-dark 8.
Verdict: PASS (every tell 8 or more, no B tell under 8), in round 1 of this pass; no fix was needed, so no tell was re-scored.

### Self-check judgement rows (core/self-check.md)

- Reading measure: paragraphs at 68ch; disclosures at 68ch.
- Type floor: nothing under 13px in HTML; chart text 13px in its viewBox (about 11px on phones); tracking never below -0.03em.
- Hover is a bonus: every hover rule inside `(hover: hover) and (pointer: fine)`.
- UI states: as before, plus the hyperlink readout rows (20 reruns, without the test, unmutated baseline) that appear only for hyperlink and hpack.
- Edge cases (references/edge-cases.md): the long identifier test_hostnames_idn and idna.core.IDNAError never hyphenate (`.ident`); 320px and 250% text: QA finds no overflow and no squeezed column. Not verified: the type is set in px, so QA's root font-size enlargement leaves the text size unchanged; the enlarged-text shots read cleanly but show the page at its normal size. Browser zoom scales the page; a move to rem would let a user's text-size setting apply too (a follow-up, not done after the gate closed).
- 6-pillar audit: website/UI-REVIEW.md, 20 of 24, every pillar 3 or more.

### Run status and final lines (after the last fix, on the final build, SITE_URL=https://pbt-input-budgets.pages.dev/, 11 Dec)

| Check | Final line |
|---|---|
| slop_scan.py website/src website/index.html | 0 signs (0 gating *) (00:18) |
| verify.mjs --min-seo 60 | [verify] PASS: 0 failures, 0 warnings (r34, 00:18; Lighthouse mobile and desktop 100/100/100, SEO 66 because the page is noindex on purpose until Harsh publishes, so the floor is lowered and the indexing finding is stated, not fixed) |
| taste gate | GATE: OPEN 4 (rounds used up) at round 3 (r31, 00:13; round 1 FAIL 10, round 2 FAIL 5); the four open items and their research-site reasons are in TASTE_REVIEW.md. The rerun after the last fix (r34, 00:19) prints GATE: OFF (no build active), because round 3 closed the build. |
| toolkit QA | QA PASS: 44 passed, 0 failed (r34, 00:20) |


## AMENDMENT-5 pass (11 Dec 02:04 to 02:45)

The same-seed pairs of run-9 added one section and one figure, and PANEL_FIXES_v2 changed sentences in five sections, so the direction was written again and the nine passes walked over the new build in order. Method: unslop by Damir Sokolovsky, CC BY 4.0 (`unslop/GUIDE.md`, `references/signs.md`, `references/tokens.md`); polish mode, since the audit of the new section found few signs (one clipped phone label, one hyphen break in "AMENDMENT-5").

### Direction

- Product: a study site that reproduces Fig. 24 of the Python PBT paper from its released sweep, reports the sealed extension result (inconclusive), and shows, for one pinned setup, that none of the 21 late-only hyperlink finds changes when the mutant is swapped for unmutated code on the same seed, then lets a reader check one project's 100-input budget.
- Character: exact, sober, careful with blame.
- World: a testing lab notebook: ruled sheets, a pencil line at input 100, oxide-red ink for the one mark that matters.
- Moments: the input ruler in the hero (reused in `#baseline`), and the pair matrix in `#pairs`, where every one of the 420 pairs is a cell and every paired-excess interval sits on 0.
- Signature: the rust 100-input rule, drawn in every figure that has an input axis; the matrix has no input axis, so it carries no rust.

### The nine passes

1. Spacing. New values on 2, 8, 16, 24 only in the chart canvas and 8, 16, 24 in CSS (slop_scan 0 signs). `#pairs` fits one screen at 1440 (content 682 of 708) and two on a phone after it joined the phone two-screen rule; the ledger rows went from 64 to 52 units so `#sources` stays one screen with a sixth record; the phone Fig. 24 drawn 40 units taller so the gap after `#reproduction` sits near the others.
2. Color. No new hue. Matrix cells ink (both arms fail at the same input) and an open control-colour hairline (neither fails); the excess intervals ink with an open ring at the point. `#refit` moved to the main ground and the statement to the alt ground, so grounds still alternate.
3. Icons. None added; four Lucide icons in the interface and four on the source lines, 18 and 24px, stroke 1.5.
4. Copy. Every PANEL_FIXES_v2 wording item on the page: "typical" qualified with 17 of 20 runs below; "lost to Musa-Okumoto (-3.28)" now "Musa-Okumoto's absolute error was smaller by 3.28 points as a point estimate"; "pre-specified" gone; the fixed-cohort "target is missed" inference replaced by C23's reading; the census interval 40.2% to 67.8% removed; "accurate" and "reliable" quoted as protocol labels with the selection effect (+1.11 is the smallest of 147 refits); S1 as "not distinguished, bounds any mutant-driven increment at 6.5 points"; idna 2.10 and the two suppressed health checks stated; the 337 to 313 reconciliation in the refit disclosure. /humanizer --doc over the changed copy; factcheck.py (private/scratch/site-a5/copy-before.txt and copy-after.txt): only 40.2 and 67.8 dropped, both on purpose; one scope-word warning ("no", 8 to 7, from the removed "lost to" sentence), meaning held.
5. Type. The type tokens moved from px to rem (same sizes at the default 16px), so a reader's text-size setting and QA's 200% and 250% checks now enlarge the text; the nav logo stays in px so the phone bar fits at 250%. "AMENDMENT-5" no longer breaks at its hyphen in the `#pairs` lead.
6. Layout. Sections and their order kept, `#pairs` inserted after `#baseline` on the page's left split at column 7; nav words Paper, Reproduction, Extension, Baseline, Pairs, Limits (six).
7. Details. Matrix cells 2px radius inside 12px frames; phone row labels show the bare id so "1083" is no longer clipped.
8. Visuals. No decoration; the matrix reads run-9 through data.json, and build/check_projection.py recounts its 95 and 325 cells from sessions.jsonl.
9. Motion. Unchanged: one entrance, one scroll moment in its own section, user-started finite playback.

### Slop check, round 6 (images: .site-verify/screenshots/home from r36 (desktop-light, desktop-dark and mobile-light fold and section shots, desktop-dark s07-pairs and mobile-light s07-pairs read in full); shots/tiles from r37; qa/screenshots from r40, with crops of tablet-text-200 and phone-text-250 in private/scratch/site-a5)

Concept line: a lab notebook for one question, whether 100 Hypothesis inputs predict what 500 find, with the rust 100-input rule as the one mark that matters.

First glance: desktop-light reads as a study with a working figure on every screen; mobile-light leads with the question and the ruler; desktop-dark keeps the same order; `#pairs` reads first as a block of mostly open cells with a filled run on the left of each row, then the column of intervals all centred on 0.

| ID | Score | Evidence (screen, region, what) | Fix (values) |
|---|---|---|---|
| T1 | 9 | #pairs: a matrix of this study's own 420 same-seed pairs, grouped by where each mutation sits; no other study could ship it | none |
| T2 | 9 | lichen ground, spruce ink, rust accent; dark `#0F1912` with `#EF9365` | none |
| T3 | 10 | no gradients, glows or glass | none |
| T4 | 9 | one accent; the matrix carries none | none |
| T5 | 8 | hero: the title leads; #pairs: the matrix is the largest thing, the "0 of 21" sentence sits in its paragraph with its denominators | none |
| T6 | 9 | readouts, limits and sources are ruled rows; one frame per figure | none |
| T7 | 8 | dealt centred hero over a figure on the page lines; left splits below | none |
| T8 | 8 | 1440 #pairs text 682px against the 708 budget; phone sections two screens each; r36 phone matrix had a clipped "1083" label, fixed (bare ids) before the gate | none left |
| T9 | 9 | two families, weights 400 and 500, sentence case, tabular figures; text now scales with the root size | none |
| T10 | 10 | Lucide only, no emoji | none |
| T11 | 9 | controls 8px, frames 12px, cells 2px | none |
| T12 | 9 | every result heading names its setting; protocol labels quoted as labels; the attribution result framed for one pinned setup | none |
| T13 | 9 | tap targets 44px; the phone bar fits at 250% text | none |
| T14 | 10 | no stock art | none |
| T15 | 8 | #pairs: one series per row, ink only, intervals on a shared -20 to 20 axis; the intervals are wide (9.1 to 17.1 upper bounds) and the chart shows that rather than hiding it | none |
| T16 | 9 | loading, error with Retry, empty compare, export; QA adds a step that counts 420 matrix cells and 95 filled | none |
| T17 | 9 | motion spec unchanged | none |
| T18 | 10 | palette contrast report unchanged; the new marks reuse ink and the control token (3:1 UI) | none |

Screen scores: desktop-light 8, mobile-light 8, desktop-dark 8.
Verdict: PASS (every tell 8 or more, no B tell under 8) in round 1 of this pass. The two fixes found while reading (the clipped phone label, the hyphen break) were made before scoring the final build, and every tell was re-scored on it.

### Self-check judgement rows (core/self-check.md)

- Reading measure: paragraphs and disclosures at 68ch.
- Type floor: nothing under 13px in HTML; chart text 13px in its viewBox (about 11px on phones); tracking never below -0.03em.
- Hover is a bonus: every hover rule inside `(hover: hover) and (pointer: fine)`.
- UI states: unchanged, plus the matrix, which draws after the data loads and is absent in the error state (the text keeps every number).
- Edge cases (references/edge-cases.md): long identifiers never hyphenate (`.ident`); 320px and 250% text: QA finds no overflow and no squeezed column after the nav logo fix; the enlarged-text shots now show enlarged text (crops t200-mid.png and p250-top.png).
- 6-pillar audit: website/UI-REVIEW.md, 21 of 24, every pillar 3 or more.

### Run status and final lines (after the last fix, on the final build, SITE_URL=https://pbt-input-budgets.pages.dev/, 11 Dec, r44)

| Check | Final line |
|---|---|
| slop_scan.py website/src website/index.html | 0 signs (0 gating *) (02:49) |
| verify.mjs --min-seo 60 | [verify] PASS: 0 failures, 0 warnings (r44, 02:50; Lighthouse mobile and desktop 100/100/100, SEO 66 because the page is noindex on purpose until Harsh publishes, so the floor is lowered and the indexing finding is stated, not fixed; Lighthouse HTML moved to private/scratch/verify-lighthouse/r44) |
| taste gate | GATE: OPEN 4 (rounds used up) at round 3 (r41, 02:44; round 1 FAIL 6, round 2 FAIL 4); the four open items and their research-site reasons are in TASTE_REVIEW.md. The rerun after the last fix (r44, 02:50) prints GATE: OFF (no build active), because round 3 closed the build. The fixes after round 3 (rem type tokens, the nav logo in px, readout cards and their terms allowed to shrink and wrap) change nothing at the default text size, which is what the gate measures. |
| toolkit QA | QA PASS: 45 passed, 0 failed (r44, 02:51) |

Earlier QA reports from this pass (r40 and r41, one 250% phone overflow each, and r42) are in qa/history.

## AMENDMENT-6 pass (11 Dec 04:52 to 10:40)

### Direction

- Product: a study site that reproduces Fig. 24 of the Python PBT paper from its released sweep, shows which released late finds rest on a PBT that fails on unmutated code in one pinned setup, and lets a reader check one project's 100-input budget.
- Character: exact, sober, a little warm.
- World: a testing lab notebook: ruled sheets, a pencil line at input 100, oxide-red ink for the one mark that matters.
- Moments: the input ruler in the hero window; the pair matrix (every one of the 420 same-seed pairs, now with where the trace saw each mutated line run); the new audit figure, where each PBT's unmutated failure rate sits beside the released late finds it records.
- Signature: the rust 100-input rule; the late-band tint (inputs 101 to 500) now also fills the late-find bars of the audit figure, because a late find is a find in that band.

### The nine passes

1. Spacing. New blocks use the page's steps only (legend 16 below, limit list 24 under the tiles, rows of the audit figure on an 8-unit stack). slop_scan: 0 off-grid values. Section heights measured between rounds (measure.mjs): every section after the hero is one screen at 1440 and the application two; at 390 every section but `#check` and `#limits` is exactly two screens.
2. Color. No new colour. Audit rates in ink (filled where the PBT fails on unmutated code, an open ring where it does not), the 20 PBTs with neither a failure nor a late find in the control grey, late-find bars in the late-band tint with a rust hairline. The pair matrix's trace column is text in ink ("import") or muted ("never"), not a third cell colour.
3. Icons. None added; the four Lucide icons at 18px, stroke 1.5.
4. Copy. The panel's wording: in-setup result and released-sweep inference under separate headings ("1,500 same-seed pairs in one pinned setup"; "Released sweep, 21 late finds: consistent, but not shown"); the 0 of 420 zero-event bound beside the per-mutant bounds; "descriptive" for the released comparison, "a non-rejection that does not show a match"; C48 "average ... says nothing about any single mutant"; "post hoc" on the sensitivity analysis and on Musa-Okumoto; "holds by definition" on D's stability; "not a pre-registered outcome" on GAP.md; "does not predict a new project" on the cluster interval; the indexless kills and the suppressed too_slow check in Limits. Seven "X, not Y" frames from the first draft were rewritten as plain statements (copy-lint copy-contrast). /humanizer --doc: one label-colon hinge removed; factcheck.py against the pre-round page: no number dropped. The fixed-cohort validator is now called a second implementation.
5. Type. No new size or weight; the audit figure's labels use the chart text role (13 units, about 11.5px on a phone, as every chart on the page).
6. Layout. `#audit` is a left split on column 7 like its neighbours; in `#limits` two items sit under the tiles in the figure column, so neither column leaves a hole and both end by 836 at 1440.
7. Details. One frame radius for the new figure (12px), legend keys as elsewhere; the phone matrix rings shrink to r 3.5 so 11-unit rows do not touch.
8. Visuals. The audit figure is drawn from results/run-10/analysis.json and run-8 through data.json, recounted from run-10's sessions by build/check_projection.py (PASS); every PBT is a mark, none invented. No decoration added.
9. Motion. Unchanged: one entrance, one scroll moment in its own section, user-started finite playback.

### Slop check, round 7 (images: .site-verify/screenshots/home from r51 (desktop-light fold and s07-pairs, s08-audit, s12-limits; desktop-dark s08-audit and s09-refit; mobile-light fold, s07-pairs and s08-audit) and r45; shots/layout from r46; qa/screenshots from r51 with crops of tablet-text-200 and phone-text-250 in private/scratch/site-a6)

Concept line: a lab notebook for one question, whether 100 Hypothesis inputs predict what 500 find, with the rust 100-input rule as the one mark that matters.

First glance: the first screen reads as a study with a working figure; `#pairs` and `#audit` read as two exhibits that show every pair and every PBT, not summaries.

| ID | Score | Evidence (screen, region, what) | Fix (values) |
|---|---|---|---|
| T1 | 9 | The ruler, the pair matrix and the audit figure are this study's own data; a template could not supply 22 PBTs at 0 of 300 beside 21, 3 and 22 late finds | none |
| T2 | 9 | Lichen ground, spruce ink, rust accent; no cream, violet or neon | none |
| T3 | 10 | No gradients, glows or glass | none |
| T4 | 9 | Accent on the rule, sBG and the primary button; the late-band tint keeps its meaning in the audit bars | none |
| T5 | 8 | `#audit` at 1440: the three named PBT rows lead; the two group rows are muted | none |
| T6 | 9 | Rows with hairlines, one frame per figure, no card grid | none |
| T7 | 8 | Dealt centred hero, left splits below | none |
| T8 | 8 | 1440 sections on one rhythm; `#limits` columns end level; 390 `#check` and `#limits` run past two screens (open in TASTE_REVIEW.md) | none in this round |
| T9 | 8 | Two families, two weights; the phone matrix and audit text about 11.5px | none |
| T10 | 10 | Four Lucide icons, one size and stroke | none |
| T11 | 9 | Controls 8px, frames 12px; phone rings r 3.5 after the touch was seen in r51 mobile s07-pairs | applied (r 5 to 3.5 under 640px) |
| T12 | 9 | Each result heading names its setting and a count; no hype, no exclamation | none |
| T13 | 9 | Tap targets 44px (QA tap-size PASS); nothing under the fixed nav | none |
| T14 | 10 | No illustration | none |
| T15 | 9 | Audit: one series, rates on one axis and late finds on their own; the trace column answers one question per row | none |
| T16 | 9 | Loading, error with Retry, empty compare and export states pass QA; the new charts draw only after data loads | none |
| T17 | 10 | No new motion | none |
| T18 | 9 | verify axe and contrast clean in light and dark; QA contrast checks pass | none |

Worst 3: T8 (`#limits` at 390, 2.15 screens), T9 (phone chart text about 11.5px), T5 (`#pairs` carries three result headings). Verdict: PASS (every tell 8 or more, no B tell under 8). One round; the one fix it named (T11) was applied before the final reruns.

### Self-check judgement rows (core/self-check.md)

- Reading measure: text columns 628px at 1440 (about 70ch at 16px); the hero lead about 60ch.
- Type floor: heading margins larger above than below; display 50px; no tracking below -0.04em.
- Hover is a bonus: every hover rule sits in `@media (hover: hover) and (pointer: fine)`; nothing new depends on hover.
- UI states: the new figures render after data.json loads and are absent with the error state; QA's audit step counts 23 rate marks and 3 late-find bars.
- Edge cases (references/edge-cases.md): long identifiers (test_ordering_applies_to_encoding) fit the 360-unit phone canvas; 200% and 250% text crops read cleanly (private/scratch/site-a6/t200-mid.png, p250-38000.png); keyboard and reduced motion pass in QA.

### Run status and final lines (after the last fix, on the final build, SITE_URL=https://pbt-input-budgets.pages.dev/, 11 Dec, r52)

In order, after the phone ring fix (the last change):

- slop_scan.py src index.html: `0 signs (0 gating *):` (private/scratch/site-a6/final-slop-scan.txt)
- verify.mjs (r52, 11:01): `[verify] PASS: 0 failures, 0 warnings` (Lighthouse mobile and desktop 100/100/100, SEO 66 from noindex, stated and not fixed: the study site stays noindex until Harsh publishes it)
- taste.sh gate (r52, 11:02): `GATE: OFF (no build active)`; the build's last verdict is `GATE: OPEN 5 (rounds used up)` at round 3 (r51), each open item named with its research-site reason in TASTE_REVIEW.md
- toolkit QA (r52, 11:02): `QA PASS: 46 passed, 0 failed`

Lighthouse HTML from verify moved to private/scratch/verify-lighthouse/a6/ (third-party HTML that the prose gate flags); the JSON reports stay in .site-verify/lighthouse/. Check artifacts website/.taste-skill/chrome-check and dist/.taste-skill removed.

## AMENDMENT-7 pass (11 Dec 13:27 to 12 Dec 00:30)

### Direction

- Product: a study site that reproduces Fig. 24 of the Python PBT paper from its released sweep, shows which released late finds rest on a PBT that fails on unmutated code in one pinned setup and which of them a same-seed pair attributes to the mutant, and lets a reader check one project's 100-input budget.
- Character: exact, sober, a little warm.
- World: a testing lab notebook: ruled sheets, a pencil line at input 100, oxide-red ink for the one mark that matters.
- Moments: the input ruler in the hero window; the pair matrix (all 420 same-seed pairs with the line trace); the reach figure, where each of the 46 late finds is one square marked by where its mutated line ran, above hpack's 22 paired excesses.
- Signature: the rust 100-input rule; the late-band tint (inputs 101 to 500) also marks "only at import" in the reach squares, the one state the reach analysis cannot rule out.

### The nine passes

1. Spacing. New blocks use the page's steps only. Phone chart sizes were set from measured section boxes (private/scratch/measure2.mjs) so every two-screen phone section ends its content between 1,602 and 1,640px, which holds both the two-screen rule and one gap between sections (r58: no `section-gaps` FAIL). slop_scan: 0 off-grid values.
2. Color. No new colour. Reach squares reuse the page's three marks (ink fill, late tint with a rust hairline, open); hpack dots filled where attributable, rings where not. A green "attributable" fill was considered and dropped.
3. Icons. None added; the four Lucide icons at 18px, stroke 1.5.
4. Copy. PANEL_FIXES_v4 wording: the in-setup qualifier in the `#baseline` heading, the two counter-signals (+10.4 points, Fisher p = 0.063; KS D = 0.322, p = 0.046) beside the lead, the clustering-aware bound (0 of 21 ids, 16.11%), "fails somewhere in its 500 inputs in 8 of 20", "shows the harness is not inert", 21 and 3 kept apart, no "mutant-driven"; R reported as a miss with the static check called uninformative. /humanizer --doc on the changed passages: the `#reach` lead's cataphoric "asks two things ... :" question rewritten as one "asks whether ... and whether ..." sentence; factcheck.py: all facts preserved (before copy in private/scratch/site-a7/index.before-humanizer.html).
5. Type. No new size or weight. The phone method drawing replaces a 560-unit drawing that rendered its labels at about 8px on a phone; the new one renders them at about 12px.
6. Layout. `#reach` is a left split on column 7 like its neighbours. On phones the paper and pairs figures drop their card so the drawing and the 21-row matrix take the full 342px column (UI-SPEC.md, round 2 notes).
7. Details. One frame radius for the reach figure (12px). After round 3 the desktop hpack rows went from 12 to 14 units so their id labels no longer touch.
8. Visuals. The reach figure is drawn from results/run-11/analysis.json through data.json and recounted by build/check_projection.py (PASS); no decoration added.
9. Motion. Unchanged: one entrance, one scroll moment in its own section, user-started finite playback.

### Slop check, round 8 (images: .site-verify/screenshots/home from r57 (mobile-light s07-pairs) and r59 (contact sheet, desktop-light s09-reach, mobile-light fold and s02-paper); shots/layout from r54 (screen-1440-8 and -9, dark); qa/screenshots from r59 with crops of tablet-text-200 and phone-text-250 in private/scratch/site-a7)

Concept line: a lab notebook for one question, whether 100 Hypothesis inputs predict what 500 find, with the rust 100-input rule as the one mark that matters.

First glance: the first screen reads as a study with a working figure; `#reach` reads as an exhibit that shows all 46 late finds and every hpack pair, not a summary.

| ID | Score | Evidence (screen, region, what) | Fix (values) |
|---|---|---|---|
| T1 | 9 | The ruler, the pair matrix and the reach squares are this study's own data; a template could not supply 9 import, 12 never and 22 at import beside 20 of 22 attributable | none |
| T2 | 9 | Lichen ground, spruce ink, rust accent; no cream, violet or neon | none |
| T3 | 10 | No gradients, glows or glass | none |
| T4 | 9 | Accent on the rule, sBG, the primary button and the late-band hairline; reach adds no hue | none |
| T5 | 8 | `#reach` at 1440: the reach strip leads, the hpack intervals second; three result headings in `#pairs` still compete on a phone | none |
| T6 | 9 | Rows and one frame per figure; on phones the paper and pairs figures sit on the ground without a card | none |
| T7 | 8 | Dealt centred hero, left splits below | none |
| T8 | 8 | 1440 sections one screen each; 390 sections two screens with one gap (median 149); `#check` and `#limits` past two phone screens (open in TASTE_REVIEW.md) | none in this round |
| T9 | 8 | Two families, two weights; r59 desktop-light s09-reach: hpack ids no longer touch after the 12 to 14 unit rows; phone matrix ids about 9.5px apart | applied (desktop rows 14 units) |
| T10 | 10 | Four Lucide icons, one size and stroke | none |
| T11 | 9 | Controls 8px, frames 12px; squares rx 2 | none |
| T12 | 9 | Each result heading names its setting and a count ("22 hpack mutants on 20 shared seeds each, this setup"); no hype | none |
| T13 | 9 | Tap targets 44px (QA PASS); nothing under the fixed nav | none |
| T14 | 10 | No illustration; the phone method drawing is a diagram of the counting rule | none |
| T15 | 9 | Reach: one mark per mutant, three states; hpack: one series on a 0 to 100 axis with the two non-attributable ids as rings | none |
| T16 | 9 | Loading, error with Retry, empty compare and export states pass QA; QA's reach step draws the 46 squares and 22 pairs | none |
| T17 | 10 | No new motion | none |
| T18 | 9 | verify axe and contrast clean in light and dark; QA contrast checks pass | none |

Worst 3: T8 (`#check` and `#limits` past two phone screens), T5 (three result headings in `#pairs` on a phone), T9 (phone matrix ids close together). Verdict: PASS (every tell 8 or more, no B tell under 8). One round; the one fix it named (T9, desktop hpack rows) was applied before the final reruns.

### Self-check judgement rows (core/self-check.md)

- Reading measure: text columns 628px at 1440 (about 70ch at 16px); the hero lead about 60ch.
- Type floor: heading margins larger above than below; the phone method drawing's labels about 12px (were about 8px).
- Hover is a bonus: every hover rule sits in `@media (hover: hover) and (pointer: fine)`; nothing new depends on hover.
- UI states: the reach figure renders after data.json loads and is absent with the error state; QA counts its marks.
- Edge cases (references/edge-cases.md): long identifiers (test_ordering_applies_to_encoding) fit at 1440 and 390; at 200% text the tablet crop reads cleanly (private/scratch/site-a7/tablet-text-200-mid.png); at 250% on a phone the Fig. 24 table scrolls inside its named region rather than wrapping its header (phone-text-250-mid.png), which QA accepts; keyboard and reduced motion pass in QA.

### Run status and final lines (after the last fix, on the final build, SITE_URL=https://pbt-input-budgets.pages.dev/, 12 Dec, r59)

In order, after the desktop hpack row fix (the last change):

- slop_scan.py src index.html: `0 signs (0 gating *):` (private/scratch/site-a7/final-slop-scan.txt)
- verify.mjs (r59, 00:32): `[verify] PASS: 0 failures, 0 warnings` (Lighthouse mobile and desktop 100/100/100, SEO 66 from noindex, stated and not fixed: the study site stays noindex until Harsh publishes it)
- taste.sh gate (r59, 00:33): `GATE: OFF (no build active)`; the build's last verdict is `GATE: OPEN 4 (rounds used up)` at round 3 (r58), each open item named with its research-site reason in TASTE_REVIEW.md
- toolkit QA (r59, 00:34): `QA PASS: 47 passed, 0 failed`

Lighthouse HTML from verify moved to private/scratch/verify-lighthouse/a7/ (third-party HTML that the prose gate flags); the JSON reports stay in .site-verify/lighthouse/. Check artifacts website/.taste-skill/chrome-check and dist/.taste-skill removed.

## AMENDMENT-8 pass (12 Dec 02:15 to 03:10)

Method as above: unslop by Damir Sokolovsky, CC BY 4.0 (`unslop/GUIDE.md`, `references/signs.md`, `references/tokens.md`), polish mode on a designed page; then `app/slop_check.md` and the judgement rows of `core/self-check.md`.

### Direction

- Product: a study site that reproduces Fig. 24 of the Python PBT paper from its released sweep, shows which released late finds rest on a PBT that fails on unmutated code in one pinned setup, whether that failure survives the fork's own defaults and whether a shared example database could make the released pattern, and lets a reader check one project's 100-input budget.
- Character: exact, sober, a little warm.
- World: a testing lab notebook: ruled sheets, a pencil line at input 100, oxide-red ink for the one mark that matters.
- Moments: the input ruler in the hero window; the pair matrix; the reach squares; the chain strip, where 2,325 cells (30 chains of 75 sessions and the 75 released outcomes) show the replay arm turning solid after its first stored failure.
- Signature: the rust 100-input rule; the late-band tint marks a find the statistics block does not place on the input axis (only at import in the reach squares, no index in the chain strip).

### The nine passes

1. Spacing. The new section and figure use the page's steps only (slop_scan: 0 off-grid values). Section boxes were measured before each round (private/scratch/logs/r60-measure*.log, r61-measure.log, r62-measure.log): every 1440 section one screen, every two-screen phone section ending its content by 1,630px. The ledger bars moved 2 units up and 4 thinner so each sits closer to its own label than to the next.
2. Color. No new colour. The chain strip reuses the page's three marks (ink fill, late tint with its rust hairline, open hairline). `#refit` and the statement swapped grounds so grounds still alternate.
3. Icons. None added; the four Lucide icons at 18px, stroke 1.5.
4. Copy. PANEL_FIXES_v5 wording on the page (two facts with the unobserved cause first, the deletion sensitivity label, descriptive counter-signals with the 4 indexless kills, "did not execute in 100 sessions", pointwise hpack attribution under the unconfirmed mapping, the 1083 reconcile in the reach disclosure, the unknowns listed once in `#pairs`, +1.11 as a sensitivity figure, C37 and C8 wording, "sealed" defined once). copy-lint's contrast-frame FAIL (8 against a budget of 2) fixed by stating each positive fact on its own; two frames remain, both on purpose (the deletion sensitivity result "not a corrected figure", and "this fork, not the authors' runs"). /humanizer --doc on the changed passages: three label-colon hinges and one verbless "Not known:" opener rewritten; factcheck.py: all facts preserved (private/scratch/site-a8/humanizer).
5. Type. No new size or weight. On phones the chain strip's figure drops its card, so its 13-unit labels render at about 12px (about 10.6px inside the card in r60).
6. Layout. `#database` is a left split on column 7 like its neighbours; its h2 first, two result headings that name their setting, one disclosure.
7. Details. One frame radius (12px); strip cells rx 1.
8. Visuals. The strip is drawn from results/run-12/sessions.jsonl and the released sweep through data.json and recounted by build/check_projection.py (PASS); no decoration.
9. Motion. Unchanged: one entrance, one scroll moment in its own section, user-started finite playback.

### Slop check, round 9 (images: .site-verify/screenshots/home from r60 (contact sheet, desktop-light and desktop-dark s10-database, mobile-light s10-database, desktop-light fold, mobile-light fold) and r62 (mobile-light s10-database, desktop-light s15-sources); shots/layout from r60 (screen-1440-11 and -12, dark); qa/screenshots from r62 with crops of phone-text-250 and tablet-text-200 in private/scratch/site-a8/qa-crops)

Concept line: a lab notebook for one question, whether 100 Hypothesis inputs predict what 500 find, with the rust 100-input rule as the one mark that matters.

First glance: the first screen reads as a study with a working figure; `#database` reads as an exhibit of the run itself, with the replay arm visibly different from the two default-phase groups and from the released row.

| ID | Score | Evidence (screen, region, what) | Fix (values) |
|---|---|---|---|
| T1 | 9 | The ruler, pair matrix, reach squares and chain strip are this study's own data; no template supplies 30 chains in released id order beside the released 75 | none |
| T2 | 9 | Lichen ground, spruce ink, rust accent; no cream, violet or neon | none |
| T3 | 10 | No gradients, glows or glass | none |
| T4 | 8 | desktop-light s10-database, replay group: at 7-unit cells the late tint's rust hairline dominates, so 713 cells read as rust; the hue carries one meaning (no index) and stays inside the figure | none in this round |
| T5 | 8 | `#database` at 1440: the strip leads, the replay group first by contrast; three result headings in `#pairs` still compete on a phone | none |
| T6 | 9 | Rows and one frame per figure; on phones the paper, pairs and database figures sit on the ground without a card | applied (database card off on phones) |
| T7 | 8 | Dealt centred hero, left splits below | none |
| T8 | 8 | 1440 sections one screen each; 390 sections two screens; `#check` and `#limits` past two phone screens (open in TASTE_REVIEW.md) | none in this round |
| T9 | 8 | Two families, two weights; phone strip labels about 12px after the card came off | applied |
| T10 | 10 | Four Lucide icons, one size and stroke | none |
| T11 | 9 | Controls 8px, frames 12px; cells rx 1, squares rx 2 | none |
| T12 | 9 | Each result heading names its setting ("Chains over the 75 hyperlink mutants in released id order, this setup"); labels quoted as sealed labels; no hype | none |
| T13 | 9 | Tap targets 44px (QA PASS); nothing under the fixed nav | none |
| T14 | 10 | No illustration | none |
| T15 | 9 | Strip: one mark per session, three states, one shared id axis; group summaries at the right with their intervals | none |
| T16 | 9 | Loading, error with Retry, empty compare and export states pass QA; QA's new step counts the strip's 2,325 cells and 717 no-index cells | none |
| T17 | 10 | No new motion | none |
| T18 | 9 | verify axe and contrast clean in light and dark; QA contrast checks pass | none |

Worst 3: T4 (the replay group reads rust at small cell size), T8 (`#check` and `#limits` past two phone screens), T5 (three result headings in `#pairs` on a phone). Verdict: PASS (every tell 8 or more, no B tell under 8). One round; the two fixes it named on the r60 images (T6 and T9, the phone card) were applied before rounds 2 and 3.

### Self-check judgement rows (core/self-check.md)

- Reading measure: text columns 628px at 1440 (about 70ch at 16px); the hero lead about 60ch.
- Type floor: heading margins larger above than below; phone chart labels about 12px.
- Hover is a bonus: every hover rule sits in `@media (hover: hover) and (pointer: fine)`; nothing new depends on hover.
- UI states: the chain strip renders after data.json loads and is absent with the error state; data.ts refuses a data file without the AMENDMENT-8 block; QA counts its marks.
- Edge cases (references/edge-cases.md): long identifiers (test_hostnames_idn, Phase.reuse, --hypothesis-seed) wrap at 390; at 250% text on a phone and 200% on a tablet the crops read cleanly (private/scratch/site-a8/qa-crops); keyboard order and reduced motion pass in QA.

### After the slop check: three more changes (12 Dec 03:08 to 03:24)

- The `#baseline` h2 became "One hyperlink PBT in the released sweep and this setup", so the released-sweep fact in its lead sits under a heading that names its setting (T12 holds).
- `#limits` came to exactly two phone screens: the held-out check moved into the section's disclosure, one clause the extension already states left the lead, and the phone tiles went from 128 to 120 units (T8: one of the two over-long phone sections fixed; `#check` stays).
- The hero notice link is a 44px tap target on phones (T13 holds).
- Re-scored after these: T8 8 (only `#check` past two phone screens), every other tell as in the table above. Verdict unchanged: PASS.

### Run status and final lines (after the last fix, on the final build, SITE_URL=https://pbt-input-budgets.pages.dev/, 12 Dec, r65)

In order, after the phone hero tap-target fix (the last change to the site):

- slop_scan.py src index.html: `0 signs (0 gating *):` (private/scratch/logs/r65-slopscan.log)
- verify.mjs (r65, 03:24): `[verify] PASS: 0 failures, 0 warnings` (Lighthouse mobile and desktop 100/100/100, SEO 66 from noindex, stated and not fixed: the study site stays noindex until Harsh publishes it)
- taste.sh gate (r65, 03:24): `GATE: OPEN 3 (rounds used up)`, each open item named with its research-site reason in TASTE_REVIEW.md
- toolkit QA (r65, 03:28): `QA PASS: 48 passed, 0 failed`

Lighthouse HTML from verify moved to private/scratch/verify-lighthouse/a8-final/ (r62's in a8/; third-party HTML that the prose gate flags); the JSON reports stay in .site-verify/lighthouse/. Check artifacts website/.taste-skill/chrome-check and dist/.taste-skill removed. The first AMENDMENT-8 build's lines (r62: 0 signs, verify PASS, GATE: OPEN 4, QA PASS 48 of 48) are kept in TASTE_REVIEW.md.

## AMENDMENT-10 pass (12 Dec 05:55 to 07:20)

Method as above: unslop by Damir Sokolovsky, CC BY 4.0 (`unslop/GUIDE.md`, `references/signs.md`, `references/tokens.md`), polish mode on a designed page; then `app/slop_check.md` and the judgement rows of `core/self-check.md`.

### Direction

- Product: a study site that reproduces Fig. 24 of the Python PBT paper from its released sweep, tests whether 100 Hypothesis inputs predict what 500 find, and traces the late finds of one hyperlink PBT through this study's pinned setup, now including what a released kill counts and the fork's defaults on the 75 hyperlink mutants.
- Character: exact, sober, a little warm.
- World: a testing lab notebook: ruled sheets, a pencil line at input 100, oxide-red ink for the one mark that matters.
- Moments: the input ruler in the hero window; the chain strip; the new seed matrix, where each of 40 shared seeds is a row that is solid or empty across the 75 mutants, above the binomial reference with the released 26 and 30 as rings.
- Signature: the rust 100-input rule; rust rings mark a released value wherever a figure sets one against this setup (the reruns dots and the new reference).

### The nine passes (what changed)

1. Spacing. No new margin, padding or gap; the new section uses the split, frame and disclosure of every other study section. slop_scan: 0 off-grid values. Phone chart sizes were set from measured section boxes so `#defaults` ends its content at 1,608px of 1,688 (two phone screens) and at 849 of 900 on a desktop screen.
2. Color. No new hue. Bars inside the central 95% range use slate, the rest the control colour; rust only on the released rings and their labels. Cells where the test passes are filled with the 14% hairline tint instead of an outlined box, so the 20 seed rows with any failure read as solid lines and the matrix stops reading as noise (round 1 finding below).
3. Icons. None added (four Lucide icons at 18px, stroke 1.5).
4. Copy. The new copy names its setting in every heading ("Killed status of 3,219 released mutants", "40 seeds per target with the fork's defaults, this setup", "A model of one pass over 75 mutants"); the first draft's two headings without a counted noun failed `copy-headings` in gate round 1 and were renamed. Three contrast frames were rewritten to bring copy-lint's count to its budget; the /humanizer `--doc` pass removed a label-colon hinge ("The open gap:") and a negated pair; `factcheck.py`: all facts preserved (private/scratch/site-a10/humanizer).
5. Type. No new size or weight. The h2 was cut to "The fork's defaults on 75 hyperlink mutants" so it holds two lines on a phone.
6. Layout. The section is a left split like its neighbours; `#refit` moves to the main ground and the statement to the alt ground, so grounds still alternate.
7. Details. The chart labels sit on the empty right side of the distribution; the 26 label now sits above the 30 label so neither guide line crosses a word (round 1 finding below).
8. Visuals. No decoration: every mark comes from results/run-13/sessions.jsonl, results/run-13-a11/analysis.json and the released sweep through data.json, recounted by build/check_projection.py (PASS). The 3,040 matrix cells are drawn as 56 row paths, so the DOM grows by about 200 nodes, not 3,000 (perf 0 FAIL).
9. Motion. Unchanged: one entrance, one scroll moment in its own section, user-started finite playback.

### Slop check (app/slop_check.md)

Concept line: a lab notebook for one question, whether 100 Hypothesis inputs predict what 500 find, with the rust 100-input rule as the one mark that matters.

Round 1 (images: .site-verify/screenshots/home desktop-light, desktop-dark and mobile-light s11-defaults and the contact sheet from the first AMENDMENT-10 build, verify 06:27)

First glance: the new section reads as a figure of the run itself (a released row, a seed matrix, a distribution); the matrix reads as a dense grid of outlined boxes before it reads as rows.

| ID | Score | Evidence (screen, region, what) | Fix (values) |
|---|---|---|---|
| T1 | 8 | `#defaults` figure: the seed matrix and the binomial bars come from run-13 and AMENDMENT-11; no other product would draw them | none |
| T2 | 9 | No new hue; lichen ground, spruce ink, rust | none |
| T3 | 10 | No gradients, glows or glass | none |
| T4 | 9 | Rust only on the released rings and their labels | none |
| T5 | 8 | Heading largest; the distribution with the released rings is the answer | none |
| T6 | 9 | Text as paragraphs with hairline disclosure, one frame per figure | none |
| T7 | 8 | Left split like every study section | none |
| T8 | 7 | Phone matrix: outlined cells 3 units tall blur into a grey block | passes as a filled hairline tint, no stroke |
| T9 | 8 | No new size or weight | none |
| T10 | 10 | No icon added | none |
| T11 | 9 | Frame 12px, cells 1px radius, as in the chain strip | none |
| T12 | 8 | Two h3s without a counted noun ("What Killed counts...", "One pass with a seed per mutant, a model") | rename with a count: "Killed status of 3,219 released mutants", "A model of one pass over 75 mutants" |
| T13 | 9 | Disclosure summary 44px; no new control | none |
| T14 | 10 | No illustration | none |
| T15 | 6 | Seed matrix: 3,040 outlined boxes compete with the 20 failing rows; the "26 released finds" label is crossed by the 30 guide line | filled faint cells; 26 label at base minus 100, 30 label at base minus 60 (phone 50 and 28) |
| T16 | 9 | Loading, error and Retry states unchanged and probed by QA | none |
| T17 | 9 | No motion added | none |
| T18 | 9 | verify: axe clean in all combos; the faint cells are data marks, not text | none |

Verdict: ANOTHER PASS (T15 at 6, T8 at 7).

Round 2 (images: the same three shots from the round 2 build, verify 07:04)

First glance: the matrix now reads as rows first: 20 solid lines across the mutants (12 where unmutated hyperlink also fails, 8 where only id 109's column fails), the rest a pale ground; the released rings stand clear of the bars.

| ID | Score | Evidence (screen, region, what) | Fix (values) |
|---|---|---|---|
| T1 | 8 | As round 1 | none |
| T2 | 9 | As round 1 | none |
| T3 | 10 | As round 1 | none |
| T4 | 9 | As round 1 | none |
| T5 | 8 | As round 1 | none |
| T6 | 9 | As round 1 | none |
| T7 | 8 | As round 1 | none |
| T8 | 8 | Phone matrix rows read apart at 3 units with filled cells | none |
| T9 | 8 | As round 1 | none |
| T10 | 10 | As round 1 | none |
| T11 | 9 | As round 1 | none |
| T12 | 9 | Every new heading names its setting and a counted noun | none |
| T13 | 9 | As round 1 | none |
| T14 | 10 | As round 1 | none |
| T15 | 8 | One highlight (rust rings), central range in slate, no label crossed; dense matrix still small on a phone | none |
| T16 | 9 | As round 1 | none |
| T17 | 9 | As round 1 | none |
| T18 | 9 | As round 1 | none |

Verdict: PASS (every tell 8 or more, no B tell under 8). Screen score: `#defaults` 8.

### Self-check judgement rows (core/self-check.md, the rows a script cannot judge)

- Reading measure: the split text column is 6 of 12 columns, about 70 characters a line at 1440; disclosures cap at 68ch.
- Type floor: headings keep a larger top than bottom margin; no display text over 6rem; tracking never below -0.04em.
- Hover is a bonus: the new section has no hover-only content; the disclosure opens by click and keyboard.
- UI states: the data load shows Loading, then the figure, or the error box with Retry (QA probes all three); the new chart draws only after data.json validates, including the new `amendment_10` block.
- Edge cases (references/edge-cases.md, the relevant rows): long text wraps (identifiers such as test_hostnames_idn break inside the column at 390); 200% and 250% text read cleanly in qa/screenshots tablet-text-200.png and phone-text-250.png (crops in private/scratch/site-a10/qa-crops); keyboard: the new figure's scroll region is a labelled tab stop; reduced motion: no new motion.

### Final lines after the last fix (12 Dec, 07:20 to 07:28; private/scratch/logs/a10-final2 and a10-final2.out)

Run in this order after the last fix (the `#defaults` h3 and the ledger label without the unbacked 6,105), on the build with data sha256 76b23951461f:

- slop_scan: `0 signs (0 gating *): no mechanical slop found` (website/src and website/index.html)
- verify.mjs: `[verify] PASS: 0 failures, 0 warnings` (Lighthouse 100/100/100 mobile and desktop, SEO 66 because the page is noindex until it is published, a stated finding, not fixed)
- taste.sh gate: `GATE: OPEN 3 (rounds used up)` (the three open items and their research-site reasons are in TASTE_REVIEW.md)
- toolkit QA: `QA PASS: 49 passed, 0 failed`
