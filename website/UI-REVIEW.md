# UI Review

**Audited:** 2026-12-09, after the AMENDMENT-2 copy and layout changes
**Baseline:** website/UI-SPEC.md (tokens, type scale, wireframe, states), then the abstract pillar standards in the /ui visual-audit reference
**Screenshots:** captured by verify.mjs (website/.site-verify/screenshots/home/, desktop, tablet and phone in light and dark) and the taste kit (website/shots/), and read for this audit

## Re-check on the AMENDMENT-10 build (12 Dec, after taste round 3 and the final verify and QA)

Read from website/.site-verify/screenshots/home (a10-v2 and a10-final: contact sheet, desktop-light s10-database and s11-defaults, desktop-dark s11-defaults, mobile-light s11-defaults), qa/screenshots (phone-text-250 and tablet-text-200, crops in private/scratch/site-a10/qa-crops) and the gate's shots/.

| Pillar | Score | Key Finding |
|--------|-------|-------------|
| 1. Copywriting | 4/4 | Each new heading names its setting and a counted noun ("40 seeds per target with the fork's defaults, this setup", "A model of one pass over 75 mutants"); the open gap leads the section; "near its upper end" replaces "typical"; D's reduction to p_GO minus p_sBG is stated where the sealed result is |
| 2. Visuals | 3/4 | The seed matrix and binomial reference are drawn from run-13 and AMENDMENT-11; on a phone the 40-row matrix is small (3 units a row) though rows read apart |
| 3. Color | 4/4 | No new hue; rust only on the released rings; passes as a faint fill |
| 4. Typography | 3/4 | Unchanged scale; the new h3s wrap to two lines on a phone |
| 5. Spacing | 3/4 | Every section one desktop screen and two phone screens, measured; `#check` 4.43 phone screens and the 1.53-screen phone hero stay open |
| 6. Experience Design | 3/4 | QA 49 of 49, including the new chart step; export ACCEPT; Retry, loading and error states probed |

**Overall: 20/24**, every pillar 3 or more.

## Re-check on the AMENDMENT-7 build (12 Dec, after taste round 3 and the final reruns)

Read from website/.site-verify/screenshots/home (r57 and r59: contact sheet, desktop-light s09-reach, mobile-light fold, s02-paper and s07-pairs), shots/layout from r54 and qa/screenshots from r59.

| Pillar | Score | Key Finding |
|--------|-------|-------------|
| 1. Copywriting | 4/4 | Each result heading names its setting ("22 hpack mutants on 20 shared seeds each, this setup"); the lead heading carries "in this study's pinned, database-off setup"; R is reported as a miss |
| 2. Visuals | 3/4 | The reach figure draws all 46 late finds and hpack's 22 pairs from run-11; the phone method drawing replaces an 8px scaled copy |
| 3. Color | 4/4 | No new hue; the late-band tint marks "only at import" |
| 4. Typography | 3/4 | Unchanged scale; hpack ids at 1440 no longer touch; phone matrix ids still close (about 9.5px apart) |
| 5. Spacing | 3/4 | 1440 sections one screen each; phone sections two screens with one gap; `#check` and `#limits` longer on a phone |
| 6. Experience Design | 3/4 | QA 47 of 47, including the reach step; phone application 4.4 screens |

**Overall: 20/24**, every pillar 3 or more.

## Re-check on the AMENDMENT-4 build (11 Dec, after taste round 3)

Read from website/.site-verify/screenshots/home (r33 and r34: desktop-light and desktop-dark sections, mobile-light fold and sections) and private/scratch/r2shots (1440 and 390 crops of reruns, baseline, refit, check and sources).

| Pillar | Score | Key Finding |
|--------|-------|-------------|
| 1. Copywriting | 4/4 | Every result heading names its setting and count ("Released sweep of 37 projects, test removed", "20 reruns of hpack and hyperlink, test removed"); the flaky-test result is framed as a setup difference with one question for the authors; title 53 characters |
| 2. Visuals | 3/4 | The input ruler reused for the 400 unmutated sessions and a with/without dumbbell for the refit, both from data.json; the phone paper section still leads with text |
| 3. Color | 4/4 | No new hue; rust only on the 100 rule, sBG, the after-100 ticks and the one failed check |
| 4. Typography | 3/4 | Unchanged scale; phone chart text about 11px; type set in px, so a root font-size change does not enlarge it (browser zoom does) |
| 5. Spacing | 3/4 | Gaps between the four result sections within 25% of the median at 1440 and 390; the taller baseline figure leaves its zero run on the left empty by data |
| 6. Experience Design | 3/4 | QA 44 of 44, including the new hyperlink readout row (fails in 97 of 400 sessions); phone application 4.4 screens |

**Overall: 20/24**, every pillar 3 or more.

## Re-check on the final build (10 Dec, after taste rounds 2 and 3)

Read from the probe screenshots at 1440x900 and 390x844 (private/scratch/site-r11) and the r14-final verify and QA runs.

| Pillar | Score | Key Finding |
|--------|-------|-------------|
| 1. Copywriting | 3/4 | Headings now name the study object and its count; the taste copy-headings FAIL cleared |
| 2. Visuals | 3/4 | Fig. 24 redrawn from the released sweep with the paper's printed shares, and the 37 projects as tiles in the limits; paper, application and sources still lead with a list or table |
| 3. Color | 4/4 | Unchanged: one rust accent, now also on the paper's rings and the two late-find tiles |
| 4. Typography | 3/4 | Unchanged scale; phone chart text about 11px |
| 5. Spacing | 3/4 | Every desktop section is one screen (the application two); short sections keep air above and below their centred content |
| 6. Experience Design | 3/4 | Two project tables side by side on desktop, no inner scroll; on phones the table fits the screen and wraps its Rule cells; QA 43 of 43 |

**Overall: 19/24**, every pillar 3 or more. The earlier audit below is kept as written.

## Pillar Scores

| Pillar | Score | Key Finding |
|--------|-------|-------------|
| 1. Copywriting | 3/4 | Every number carries its setting and denominator; 8 headings name a study object rather than a product noun (taste copy-headings) |
| 2. Visuals | 3/4 | One focal point (the input ruler) and a second chart from the same results; four text sections carry a table or list, not a picture |
| 3. Color | 4/4 | One rust accent on the main action, the 100-input rule, the sBG marks and links; every hex lives in the :root token layer |
| 4. Typography | 3/4 | Two families, two weights, a 1.25 scale; seven fixed sizes plus two clamped display sizes, more than the four the pillar default allows |
| 5. Spacing | 3/4 | slop_scan finds 0 off-grid values; the 80px desktop gutter and 72px bar sit outside the 8/16/24/32/48/64/96 list, though both are multiples of 8 |
| 6. Experience Design | 3/4 | Loading, error with Retry, empty compare, playback and storage fallback all exist and are exercised by QA; the phone project table now scrolls sideways instead of wrapping |

**Overall: 19/24**

## Top 3 Priority Fixes

1. **Phone project table** - on a 390px screen the five columns wrapped to one word per line ("un-der 0.1") - fixed in this pass: `#project-table { min-width: 560px }` under 640px inside its named scroll region, and `hyphens: manual` on every table cell.
2. **Disclosure summaries had no marker** - `display: flex` on `summary` removed the open/close triangle, so "Every model, ..." read as plain text - fixed: `display: list-item; min-height: 44px; padding: 8px 0` (style.css line 156); the rust marker shows again.
3. **Headings name objects, not products** - the taste kit wants a product or section noun in every heading - kept: the site has no product; headings name the paper's sweep, Fig. 24, the extension and the setting of each result, which the study rules require (a claim sits under a heading that names its setting).

## Detailed Findings

### Pillar 1: Copywriting (3/4)
- index.html hero readouts: "Primary, the 37 projects held fixed" and "Primary, for a new project" name the setting of each interval, so the supported fixed-cohort result and the inconclusive projects-resampled result are never under one heading.
- index.html #extension: two result headings and two disclosures, one per setting; the Musa-Okumoto reversal (C24) sits under the fixed-cohort heading.
- Buttons are a verb and an object ("Check a project budget", "Download the budget record", "Play the 500 inputs"); the error reads "The saved results could not be loaded. Check the connection and press Retry"; the empty compare state names its action ("Pick a second project to compare it with the first").
- WARNING: copy-lint keeps 2 WARNs (the Fig. 24 table read as a stat strip, the footer disclosure line); both are required by the study standard.

### Pillar 2: Visuals (3/4)
- The hero window is the focal point: the cumulative count of found mutations on a log axis from results/run-3 (src/charts.ts drawRuler), with the 100-input rule as the signature.
- The interval chart (src/charts.ts drawIntervalsAt) answers one question per panel; under 640px it now redraws on a 360-unit canvas with labels above each row instead of scrolling sideways.
- WARNING: on the phone chart the "held fixed, B = 10,000" label crosses the tie band's tint; it stays readable (ink on the late tint) but is the busiest spot of the chart.
- Icon-only controls (theme, menu) carry aria-labels; icons are Lucide SVG, no emoji.

### Pillar 3: Color (4/4)
- src/style.css :root holds all 21 hex values; index.html has one (theme-color). Accent use: primary buttons, the rule, the sBG marks and text, links, the step numbers.
- `prt contrast` on palette.json: 28 of 28 pairs pass (text 4.5:1, UI 3:1) in both themes; body text is above 7:1.
- No violet, no gradients across hues, no glows.

### Pillar 4: Typography (3/4)
- Petrona (display) and Hanken Grotesk (text) through @fontsource-variable; weights 400 and 500 only.
- Sizes: 50, 32, 20, 16, 14, 13 (tokens --t-h1 to --t-label) plus the statement `clamp(28px, 2.8vw, 40px)` and the closing name `clamp(48px, 8.4vw, 128px)`; the step from 32 to 50 is two steps of the 1.25 scale.
- WARNING: chart text is 13px in a viewBox, which renders near 12px at the narrowest phone width.

### Pillar 5: Spacing (3/4)
- slop_scan.py: 0 signs, 0 off-grid values in src/ and index.html.
- This pass: paper, reproduction, extension, limits and sources are sized to their content (`.section--fit`), so the gap between sections is one 192px rhythm (96 bottom plus 96 top at 1440) instead of a full screen with its lower 40% empty.
- The hero readouts' gap moved from 16px to 8px so the hero ends at the 900px fold at 1440.
- WARNING: `--gut: 80px` and `--nav: 72px` are not in the 8/16/24/32/48/64/96 list.

### Pillar 6: Experience Design (3/4)
- src/main.ts: `aria-busy` loading line, error box with Retry, data shape validation before render; prefs read in try/catch (src/prefs.ts).
- The play button is disabled until the data loads; playback pauses on hidden tabs and jumps to the end under reduced motion (src/playback.ts).
- Compare view: empty prompt until a second project is picked; the export writes the record with its data hash, checked by website/tools/check_export.py.
- WARNING: on phones the 26-row project table now needs a sideways scroll to reach the rule column; the region is labelled and focusable, and the same rule outcome shows in the readout above it.

## Files Audited
website/index.html, website/404.html, website/src/style.css, website/src/base.css, website/src/main.ts, website/src/charts.ts, website/src/app.ts, website/src/data.ts, website/src/playback.ts, website/src/prefs.ts, website/src/segmented.ts, website/src/export.ts, website/palette.json, website/UI-SPEC.md

## Re-check after AMENDMENT-3 (10 Dec, 13:45, on the final build; screenshots from verify r22 and QA r23)

| Pillar | Score | What changed and why |
|---|---|---|
| 1 Copywriting | 4 | Every result sits under a heading that names its setting; the sealed result leads; failures named plainly (Failure outcome, hypothesis not supported); the hyperlink result framed as a difference in setup |
| 2 Visuals | 4 | Three new data visuals from data.json (rerun dot plots, check ledger, method diagram); no decoration |
| 3 Color | 3 | Unchanged tokens; slate now marks both the control and the post hoc rerun row, which a reader must tell apart by label |
| 4 Typography | 3 | Unchanged scale; chart text stays 13px in each viewBox and does not grow with browser text size |
| 5 Spacing | 3 | Every 1440 section one screen, the application two; phone sections two screens; `--gut` 80 and `--nav` 72 still off the list |
| 6 Experience | 3 | Export carries the rerun block, checked by the bundled checker (ACCEPT); the phone project table now fits without a sideways scroll; the phone application is 4.33 screens |

Total 20 of 24, every pillar 3 or more.

## Re-check after AMENDMENT-5 (11 Dec, on the final build; screenshots from verify r36 and r41, QA r40 and r41)

| Pillar | Score | What changed and why |
|---|---|---|
| 1 Copywriting | 4 | The new `#pairs` section has two result headings that name their setting (released sweep; 1,500 same-seed pairs in one pinned setup); the PANEL_FIXES_v2 wording is on the page (protocol labels, the C56 selection effect, "not distinguished", the -3.28 as Musa-Okumoto's absolute error minus sBG's, no "pre-specified") |
| 2 Visuals | 4 | One new data visual, the pair matrix: all 420 same-seed pairs of the 21 late-only mutants with each paired excess interval, drawn from run-9 through data.json and recounted from sessions.jsonl by build/check_projection.py |
| 3 Color | 3 | No new hue; the matrix uses ink and an open hairline, so the accent stays on the 100-input rule and sBG |
| 4 Typography | 4 | The type tokens moved from px to rem, so QA's 200% and 250% root sizes now enlarge the text (read in the crops in private/scratch/site-a5); the nav logo stays in px so the phone bar fits; chart text stays 13px in each viewBox |
| 5 Spacing | 3 | Every 1440 section one screen, the application two; phone sections two screens (`#pairs` added to the phone two-screen rule); `--gut` 80 and `--nav` 72 still off the list |
| 6 Experience | 3 | QA gains a step that counts the 420 matrix cells and 95 filled ones; the phone application is still 4.43 screens |

Total 21 of 24, every pillar 3 or more.

## Re-check after AMENDMENT-6 (11 Dec, on the final build; screenshots from verify r45 and r51, taste shots r46, QA r51)

| Pillar | Score | Key Finding |
|--------|-------|-------------|
| 1. Copywriting | 4/4 | The in-setup paired result and the released-sweep inference sit under separate headings; "descriptive", "post hoc" and "not a prediction interval" wording follows the panel; every new heading names its setting with a count |
| 2. Visuals | 3/4 | New audit figure (each PBT's unmutated rate beside the late finds it records) and a trace column in the pair matrix, both from data.json and recounted from run-10; the phone paper section still leads with text |
| 3. Color | 4/4 | No new hue; the late-band tint carries late finds in both the ruler and the audit bars |
| 4. Typography | 3/4 | Unchanged scale; phone chart text about 11.5px |
| 5. Spacing | 3/4 | Every 1440 section one screen, the application two; at 390 `#limits` runs to 2.15 screens and `#check` to 4.43 |
| 6. Experience Design | 3/4 | QA 46 of 46 in r51 with a new step for the audit chart; export checker accepts the record |

**Overall: 20/24**, every pillar 3 or more.

## Re-check after AMENDMENT-8 (12 Dec, on the final build; screenshots from verify r60 and r62, taste shots r60, QA r62)

| Pillar | Score | Key Finding |
|--------|-------|-------------|
| 1. Copywriting | 4/4 | The lead states two separate facts and the unobserved cause first; 92.0% is labelled a post hoc deletion sensitivity result; counter-signals are descriptive with the 4 indexless kills apart; each new result heading names its setting |
| 2. Visuals | 4/4 | New chain strip drawn from every run-12 chain session and the released row on one id axis, recounted from sessions.jsonl by build/check_projection.py |
| 3. Color | 3/4 | No new hue; at small cell size the late tint's rust hairline makes the replay group read rust |
| 4. Typography | 3/4 | Unchanged scale; phone strip labels about 12px after the card came off |
| 5. Spacing | 3/4 | Every 1440 section one screen, the application two; at 390 every section two screens except `#check` (4.43) and the hero (1.53) |
| 6. Experience Design | 3/4 | QA 48 of 48 with a new step for the chain strip; the export checker accepts the record (data sha256 f28ad47ed5b9); the phone hero notice link is now a 44px target |
