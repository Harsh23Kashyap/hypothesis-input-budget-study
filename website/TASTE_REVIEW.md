# Taste review (tasteskill 2.5.1 GUIDE, kind tech)

GATE: OPEN 3 (rounds used up)

That is the last line of the one-round build armed for the final number fix (12 Dec, 07:23 to 07:27, `taste.sh gate dist/index.html`, private/scratch/logs/a10-final2/gate.log). After the AMENDMENT-10 build closed at OPEN 3 (round 3, 07:13 to 07:17, private/scratch/logs/a10-final/gate.log), the site gate found one number on the page that claims.json does not carry (the h3 "6,105 sessions", now "40 seeds per target"; the ledger label the same); because a closed build prints GATE: OFF, the gate was armed again for that one change with `--start ... --rounds 1` (07:20), and that round printed the same three open items. The AMENDMENT-10 build itself: The build was armed before the AMENDMENT-10 markup (`gate.mjs --start dist/index.html --root dist --kind tech --category "PBT in Python reproduction study" --primary "Check a project budget"`, 12 Dec 05:56). Round 1 (a10-r1, after the full taste check: copy-lint 0 FAIL and 2 WARN, consistency at five widths, layout at five sizes, shots at 1440, 1024, 820, 768 and 390, perf 0 FAIL and 2 WARN for host load) FAIL 5; round 2 (a10-r2) FAIL 3; a rerun on the unchanged page (a10-r3) counted no round; round 3 (a10-final) OPEN 3. Waivers: 1 of 5 (`edge-left` nav logo, below). The waiver file was missing at the start of this build and was written again with the same reason. Browser rounds ran through `PRT_LANE=browser PRT_HEAVY_GB=2 python3 -m prt heavy`, one Chrome at a time.

## Open on the AMENDMENT-10 build (a10-final), each a house rule against a research-site requirement

Three items, all at 390 only; at 1440 every check passes and every section is one screen (the application two).

- `screen-height` on `#check` at 390, 4.43 screens: on a phone the application holds the controls, the readout, the export and both 13-row project tables, so a visitor can inspect the evidence for every project and download a record the bundled checker accepts.
- `hero-fold` and `hero-maxchars` at 390 (1.53 screens): sensitive_finding is true, so the first screen holds the question, what the paper showed (Fig. 24 reproduced, with its denominator), the control, the sealed result and the rerun range beside the ruler, each a number from claims.json; on a phone that stack runs past one screen.

## AMENDMENT-10 build, rounds (12 Dec 05:56 to 07:18)

- Before round 1: the new `#defaults` section and the PANEL_FIXES_v6 wording, sized from measured section boxes (private/scratch/logs/a10-m1 to a10-m6, a fix-round helper, not a check) until every section was one desktop screen and two phone screens.
- Round 1 FAIL 5: the three standing items, `edge-left` (the waiver file was missing; written again), and `copy-headings` on two new h3s without a counted noun (renamed "Killed status of 3,219 released mutants" and "A model of one pass over 75 mutants"). Shots read against GUIDE.md section 5 (shots/1440.png, shots/390.png, .site-verify sections): the seed matrix read as noise and one label was crossed by a guide line, both fixed before round 2.
- Round 2 FAIL 3: the three standing items.
- Round 3 OPEN 3, after one copy fix (the `#defaults` lead no longer leaves a one-word last line at 1440).
- Copy-lint WARNs kept: `copy-stat-strip` is the Fig. 24 comparison table (paper against ours), the reproduction's evidence; `copy-footer-signoff` is the required disclosure line.

## The final AMENDMENT-8 build, kept for the record

GATE: OPEN 3 (rounds used up) was the last line of round 3 on the final AMENDMENT-8 build (12 Dec, 03:24 to 03:28, private/scratch/logs/r65/gate.log). The first AMENDMENT-8 build closed at OPEN 4 (r62, below); after it the `#baseline` h2 was renamed so the released-sweep fact in its lead sits under a heading that names its setting, and the gate was armed again for that page (`gate.mjs --start dist/index.html --root dist --kind tech --category "PBT in Python reproduction study" --primary "Check a project budget"`, 12 Dec 03:09, recorded as 2026-12-11T21:39Z). Round 1 (r63) FAIL 4; two more runs on the unchanged page reused the result and counted no round (r63-g2, r63-g3), as the gate is built to. Round 2 (r64) FAIL 3, after `#limits` came to exactly two phone screens; round 3 (r65) OPEN 3, after the hero notice link became a 44px tap target on phones (a tap-size WARN). Waivers: 1 of 5 (`edge-left` nav logo, below, unchanged).

## Open on the final AMENDMENT-8 build (r65), each a house rule against a research-site requirement

Three items, all at 390 only; at 1440 every check passes and every section is one screen (the application two).

- `screen-height` on `#check` at 390, 4.43 screens: on a phone the application holds the controls, the readout, the export and both 13-row project tables, so a visitor can inspect the evidence for every project and download a record the bundled checker accepts.
- `hero-fold` and `hero-maxchars` at 390 (1.53 screens): sensitive_finding is true, so the first screen holds the question, what the paper showed (Fig. 24 reproduced, with its denominator), the control, the sealed result and the rerun range beside the ruler, each a number from claims.json; on a phone that stack runs past one screen.

## Final AMENDMENT-8 build, rounds (12 Dec 03:09 to 03:29)

- `#limits` at 390 went from 2.18 screens to 2.00: the held-out check moved from the list into the section's disclosure (its numbers unchanged), the lead lost one clause the extension section already states, and the phone tiles are 120 units tall (were 128); measured at 1,638 before round 2 (private/scratch/logs/r64-measure3.log), cover 18%, so the section keeps its visual over the no-visual floor.
- The hero notice link on phones is 44px tall (was 32), clearing a tap-size WARN.
- Copy-lint: 0 FAIL, 2 WARN kept (`copy-stat-strip`, the Fig. 24 comparison table; `copy-footer-signoff`, the required disclosure line).

## The earlier AMENDMENT-8 build, kept for the record

The first AMENDMENT-8 build ended at GATE: OPEN 4 (rounds used up), the last line of round 3 on that build (12 Dec, 03:01 to 03:05, private/scratch/logs/r62/gate.log). The build was armed before the AMENDMENT-8 markup (`gate.mjs --start dist/index.html --root dist --kind tech --category "PBT in Python reproduction study" --primary "Check a project budget"`, 12 Dec 02:15, recorded as 2026-12-11T20:45Z in .taste-skill/build.done.json). Round 1 (r60) FAIL 4, round 2 (r61) FAIL 5, round 3 (r62) OPEN 4. Waivers: 1 of 5 (`edge-left` nav logo, below, unchanged). The full taste check before round 1 (r60: copy-lint 0 FAIL and 2 WARN, consistency at five widths, layout at five sizes, five shots, perf 0 FAIL and 0 WARN) is in private/scratch/logs/r60; its shots were read against GUIDE.md section 5 (shots/layout screen-1440-11 and -12, the 1440 and 390 full pages). Browser rounds ran through `PRT_LANE=browser PRT_HEAVY_GB=2 python3 -m prt heavy`, one Chrome at a time.

### Open on the earlier AMENDMENT-8 build (r62)

The same four items as on the AMENDMENT-7 build, all at 390 only; at 1440 every check passes and every section is one screen (the application two).

- `screen-height` on `#check` at 390, 4.43 screens: on a phone the application holds the controls, the readout, the export and both 13-row project tables, so a visitor can inspect the evidence for every project and download a record the bundled checker accepts.
- `hero-fold` and `hero-maxchars` at 390 (1.52 screens): sensitive_finding is true, so the first screen holds the question, what the paper showed (Fig. 24 reproduced, with its denominator), the control, the sealed result and the rerun range beside the ruler, each a number from claims.json; on a phone that stack runs past one screen.
- `screen-height` on `#limits` at 390, 2.18 screens: the limits a reader needs before trusting a number (one pinned setup, the 4 indexless kills and what AMENDMENT-8 did and did not settle about them, the 0-of-300 bound and the unconfirmed hpack mapping, the uninformative static check) sit beside the 37 project tiles. Shorter phone tiles would drop the section's visual under the no-visual floor (seen in r47), so the tiles stay.

### Rounds of the earlier AMENDMENT-8 build (12 Dec 02:15 to 03:06)

- Before round 1: the new `#database` section, the PANEL_FIXES_v5 wording and the measured section boxes (private/scratch/logs/r60-measure*.log, measure2.mjs, a fix-round helper, not a check). The first draft ran `#pairs` 4px and `#database` 13px over one screen at 1440, `#sources` 37px over, and five phone sections over two screens; copy was cut (the baseline's "not known" list now lives once, in `#pairs`; the AMENDMENT-8 rerun caveat and the sealed definition moved into the sources disclosure; the hpack non-detections into the reach disclosure) and phone chart sizes set from the measures. A copy-lint FAIL in the first draft (8 contrast frames against a budget of 2) and a number-pair WARN were fixed before round 1.
- Round 1 (r60) FAIL 4: the four standing items. One fix the gate did not see: the phone chain strip's labels rendered at about 10.6px inside its card, so on phones the `#database` figure drops its card like `#paper` and `#pairs` (about 12px now); the ledger bars gained 6 units of room under each label.
- Round 2 (r61) FAIL 5: the four standing items and `#sources` at 390 (1,692px, 4px over two screens, from the provenance line that now names run-12). Fixed: the phone ledger rows 40 to 38 units apart; measured at 1,688 before round 3.
- Round 3 (r62) OPEN 4 (above).
- Copy-lint WARNs kept: `copy-stat-strip` is the Fig. 24 comparison table (paper against ours), the reproduction's evidence; `copy-footer-signoff` is the required disclosure line.

## AMENDMENT-7 build, kept for the record

The AMENDMENT-7 build ended at GATE: OPEN 4 (rounds used up).

That is the last line of round 3 on the AMENDMENT-7 build (11 Dec, 23:47 to 23:50, private/scratch/logs/r58/gate.log). The build was armed before the AMENDMENT-7 markup (`gate.mjs --start dist/index.html --root dist --kind tech --category "PBT in Python reproduction study" --primary "Check a project budget" --new`, 11 Dec 13:27). Round 1 (r54) FAIL 14, round 2 (r57) FAIL 5, round 3 (r58) OPEN 4; round 3 closed the build, so the rerun after the last fix (r59) prints GATE: OFF (no build active). Waivers: 1 of 5 (`edge-left` nav logo, below). The full taste check before round 1 (r54: copy-lint 0 FAIL, consistency at five widths, layout at five sizes, five shots, perf 0 FAIL) is in private/scratch/logs/r54; its shots were read against GUIDE.md section 5 (shots/layout screen-1440-8 and -9 among them). Browser rounds ran through `PRT_LANE=browser PRT_HEAVY_GB=2 python3 -m prt heavy`, one Chrome at a time; each waited in the shared browser slot behind other packages' rounds.

## Open on the AMENDMENT-7 build (r58), each a house rule against a research-site requirement

Four items, all at 390 only; at 1440 every check passes. All four stood on the AMENDMENT-3 to AMENDMENT-6 builds with the same reasons.

- `screen-height` on `#check` at 390, 4.43 screens: on a phone the application holds the controls, the readout, the export and both 13-row project tables, so a visitor can inspect the evidence for every project and download a record the bundled checker accepts.
- `hero-fold` and `hero-maxchars` at 390 (1.52 screens): sensitive_finding is true, so the first screen holds the question, what the paper showed (Fig. 24 reproduced, with its denominator), the control, the sealed result and the rerun range beside the ruler, each a number from claims.json; on a phone that stack runs past one screen.
- `screen-height` on `#limits` at 390, 2.15 screens: the limits a reader needs before trusting a number (one pinned setup, the indexless kills, the 0-of-300 bound and the unconfirmed hpack mapping, the uninformative static check) sit beside the 37 project tiles. Shorter phone tiles would bring it to two screens but drop the section's visual under the no-visual floor (seen in r47), so the tiles stay.

## AMENDMENT-7 rounds (11 Dec 13:27 to 23:51)

- Round 1 (r54) FAIL 14: the four standing items; at 1440 `#sources` 59px over a screen, the footer off the screen grid and `#baseline` content 3px past its padding; at 390 `no-visual` on `#paper` (7%) and `#pairs` (13%), three `section-gaps` (paper/reproduction 226, reproduction/extension 248, reruns/baseline 227 against a median of 139) and `#pairs` and `#reach` over two phone screens. Fixed: at 1440 the ledger rows 52 to 44 units apart, which brought `#sources` to one screen and the footer back on the grid, and `#baseline` measured at content 120 to 812 before round 2; at 390 a phone version of the method drawing (360 by 400 units, the same three tests and the same 100-input rule) and no card around the paper and pairs figures, so both run the full 342px column; phone chart sizes set so each two-screen section ends its content between 1,602 and 1,640px (Fig. 24 712 units, reruns head room 90, audit rows 30 apart, baseline 416, pair matrix rows 10 apart); one clause cut from `#pairs`. Sections measured between rounds with private/scratch/measure2.mjs (a fix-round helper, not a check).
- Round 2 (r57) FAIL 5: the four standing items and one gap (paper/reproduction 269 against a median of 149), because the cardless paper section now ended at 1,509. Fixed: the phone method drawing 300 to 400 units tall; measured at 1,604 before round 3 (r58 measure2.log).
- Round 3 (r58) OPEN 4 (above).
- After round 3, one fix the gate did not see: at 1440 the hpack id labels in `#reach` touched row to row (12-unit rows, 13-unit text), so the desktop rows are 14 units apart and the desktop figure drops its first title line, which the section's h3 already states ("Line coverage over 100 unmutated sessions per PBT, this setup"). The final reruns (r59) follow it.
- Copy-lint WARNs kept: `copy-stat-strip` is the Fig. 24 comparison table (paper against ours), the reproduction's evidence; `copy-footer-signoff` is the required disclosure line.

## AMENDMENT-6 build, kept for the record

The AMENDMENT-6 build ended at GATE: OPEN 5 (rounds used up).

That is the last line of round 3 on the AMENDMENT-6 build (11 Dec, 10:26 to 10:30, private/scratch/logs/r51/gate.log). The build was armed before the AMENDMENT-6 markup (`gate.mjs --start dist/index.html --root dist --kind tech --category "PBT in Python reproduction study" --primary "Check a project budget" --new`, 11 Dec 04:52). Round 1 (r47) FAIL 15, round 2 (r48) FAIL 7, round 3 (r51) OPEN 5; round 3 closed the build, so the rerun after the last fix (r52) prints GATE: OFF (no build active). Waivers: 1 of 5 (`edge-left` nav logo, below). The full taste check before round 1 (r46: copy-lint 0 FAIL and 2 WARN, consistency at five widths, layout at five sizes, five shots, perf 0 FAIL) is in private/scratch/logs/r46; its own gate step was cut off by the round timeout and counted no round.

## Open on the AMENDMENT-6 build (r51), each a house rule against a research-site requirement

Five items, all at 390 only; at 1440 every check passes. The first four are the same items as on the AMENDMENT-3 to AMENDMENT-5 builds.

- `no-visual` on #paper at 390: the section carries the paper's aims and the four-step counting rule as text beside the method diagram; on a phone the diagram covers 7% of a two-screen section. A drawing made larger only to reach the floor would be decoration; the rule's text is what a reader checks against the authors' notebook.
- `screen-height` on `#check` at 390, 4.43 screens: on a phone the application holds the controls, the readout and both 13-row project tables, so a visitor can inspect the evidence for every project.
- `hero-fold` and `hero-maxchars` at 390 (1.52 screens): the first screen must hold the question, what the paper showed (Fig. 24 reproduced, with its denominator), the control, the sealed result and the rerun range beside the ruler (sensitive_finding is true, so the hero does not lead with the flake); on a phone that stack runs past one screen.
- `screen-height` on `#limits` at 390, 2.15 screens: the limits list now carries the items this round requires (every fresh session in one pinned setup, the kills with no recorded index, the suppressed too_slow check and deadline None, the 0-of-300 bound and the unpaired hpack finds) beside the 37 project tiles. One duplicated item (the fixed cohort came second, also stated in #extension) was removed and two items moved beside the tiles; the rest are limits a reader needs before trusting a number, so they stay.

## AMENDMENT-6 rounds (11 Dec 04:52 to 10:31)

- Round 1 (r47) FAIL 15: the four standing items plus `copy-headings` (three headings without a noun: the pairs h2, "Released sweep: consistent with it, but not shown", "Zero failures and the unpaired hpack finds"), the limits section 111px over one screen at 1440 with a 756x350 hole under the tiles, #pairs 41px over one screen at 1440, the sections after it off the screen grid, `one-section` on limits and sources, `no-visual` on limits at 390, and `screen-height` on #baseline at 390 (2.02). Fixed: headings renamed with a count ("Unmutated and mutant hyperlink on 20 shared seeds each", "Released sweep, 21 late finds: consistent, but not shown", "300 sessions with 0 failures and 22 unpaired hpack finds"); two limits items moved under the tiles in the figure column (no hole, both columns end by 836); the pairs setup list, the released-sweep comparison and the planted mutant's arms moved into the section's disclosure; the phone tiles drawn taller from the same 37 projects.
- Round 2 (r48) FAIL 7: the four standing items, limits at 1440 (content 840px, 4px past 836) and 390, #baseline at 390 (2.02) and #pairs at 390 (2.14). Fixed, with the page measured between rounds (private/scratch/logs/r49, r50: measure.mjs, a fix-round helper, not a check): the duplicated fixed-cohort limit removed; the pairs lead folded into its first paragraph; the phone matrix rows 14 to 11 units; the phone baseline figure 680 to 620 units; one clause cut from each of the baseline and pairs paragraphs. #baseline and #pairs are now exactly two phone screens.
- Round 3 (r51) OPEN 5 (above).
- After round 3, one fix the gate did not see: on phones the pair matrix's rings (r 5 on an 11-unit row) touched row to row, so they are r 3.5 there. The final reruns (r52) follow it.
- Copy-lint WARNs kept: `copy-stat-strip` is the Fig. 24 comparison table (paper against ours), the reproduction's evidence; `copy-footer-signoff` is the required disclosure line ("[development credit omitted in this distribution copy]"). A copy-contrast FAIL in the first draft of this round (7 "X, not Y" frames against a budget of 2) was fixed by stating each positive fact on its own before round 1.

## AMENDMENT-5 build, kept for the record

The AMENDMENT-5 build ended at GATE: OPEN 4 (rounds used up).

That is the last line of round 3 on the AMENDMENT-5 build (11 Dec, 02:41 to 02:44, private/scratch/logs/r41/gate.log). The build was armed before the AMENDMENT-5 markup (`gate.mjs --start dist/index.html --root dist --kind tech --category "PBT in Python reproduction study" --primary "Check a project budget" --new`, 11 Dec 02:04). Round 1 (r38, 02:30) FAIL 6, round 2 (r39, 02:35) FAIL 4, round 3 (r41) OPEN 4; round 3 closed the build, so the rerun after the last fix (r42) prints GATE: OFF (no build active). Waivers: 1 of 5 (`edge-left` nav logo, below). The full taste check before round 1 (r37: copy-lint 0 FAIL and 2 WARN, consistency at five widths, layout at five sizes, five shots, perf PASS) is in private/scratch/logs/r37.

## Open on the AMENDMENT-5 build (r41), each a house rule against a research-site requirement

The same four items as on the AMENDMENT-4 build, all at 390 only; at 1440 every check passes.

- `no-visual` on #paper at 390: the section carries the paper's aims and the four-step counting rule as text beside the method diagram; on a phone the diagram is 342px wide and covers 7% of a two-screen section. A drawing made larger only to reach 15% would be decoration; the rule's text is what a reader checks against the authors' notebook.
- `screen-height` on `#check` at 390, 4.43 screens. On a phone the application holds the controls, the readout and both 13-row project tables, so a visitor can inspect the evidence for every project.
- `hero-fold` and `hero-maxchars` at 390 (1.52 screens): the first screen must hold the question, what the paper showed (Fig. 24 reproduced, with its denominator), the control, the sealed result and the rerun range beside the ruler; on a phone that stack runs past one screen.

## AMENDMENT-5 rounds (11 Dec 02:04 to 02:45)

- Round 1 (r38) FAIL 6: the four items above plus `screen-height` on the new `#pairs` at 390 (2.01 screens) and `section-gaps` between #reproduction and #extension at 390 (281px, +61% on the median). Fixed: `#pairs` joined the phone two-screen rule and its phone matrix rows went from 15 to 14 units, group heads 24 to 22; the phone Fig. 24 drawn 40 units taller, so that gap is 248px.
- Round 2 (r39) FAIL 4, round 3 (r41) OPEN 4.
- Copy-lint WARNs kept: `copy-stat-strip` is the Fig. 24 comparison table (paper against ours), the reproduction's evidence; `copy-footer-signoff` is the required disclosure line ("[development credit omitted in this distribution copy]").
- Fixed outside the gate's list: the phone matrix labels (bare ids, so "1083" is not clipped), "AMENDMENT-5" kept on one line in the `#pairs` lead, the type tokens moved to rem so QA's enlarged-text checks enlarge the text, and two 250% phone overflows that the move exposed (the nav logo kept in px; readout cards allowed to shrink).

## AMENDMENT-4 build, kept for the record

The AMENDMENT-4 build ended at GATE: OPEN 4 (rounds used up).

That is the last line of round 3 on the AMENDMENT-4 build (11 Dec, 00:13, private/scratch/logs/r31/gate.log). The build was armed before the AMENDMENT-4 markup (`gate.mjs --start dist/index.html --root dist --kind tech --category "PBT in Python reproduction study" --primary "Check a project budget" --new`, 10 Dec 15:10). Round 1 (r27, 10 Dec 15:50) FAIL 10, round 2 (r29, 11 Dec 00:03) FAIL 5, round 3 (r31) OPEN 4; round 3 closed the build, so a later `taste.sh gate` prints GATE: OFF (r34). The laptop rebooted between rounds 1 and 2; the gate state on disk was kept and resumed. Waivers: 1 of 5 (`edge-left` nav logo, below). Between rounds 2 and 3 one `consistency.mjs --quick --widths 1440,390` look (r30, not a round) showed 1 FAIL.

## Open on the AMENDMENT-4 build (r31), each a house rule against a research-site requirement

All four are at 390 only; at 1440 every check passes.

- `no-visual` on #paper at 390: the section carries the paper's aims and the four-step counting rule as text beside the method diagram; on a phone the diagram is 342px wide and covers 7% of a two-screen section. A drawing made larger only to reach 15% would be decoration; the rule's text is what a reader checks against the authors' notebook.
- `screen-height` on `#check` at 390, 4.43 screens. On a phone the application holds the controls, the readout (now with the unmutated-baseline row for hyperlink) and both 13-row project tables, so a visitor can inspect the evidence for every project.
- `hero-fold` and `hero-maxchars` at 390 (1.49 screens): the first screen must hold the question, what the paper showed (Fig. 24 reproduced, with its denominator), the control, the sealed result and the rerun range beside the ruler; on a phone that stack runs past one screen.

## AMENDMENT-4 rounds (10 Dec 15:10 to 11 Dec 00:13)

- Round 1 (r27) FAIL 10. Fixed before round 2: two result headings without a noun renamed with their count ("Released sweep of 37 projects, test removed"; the limits item "The 400 sessions ran in 1 pinned setup"); the application was 32px over two screens at 1440 after its two new readout rows, so the band head gap and the table's top margin were cut (24px and 16px), and limits, sources and the closing start on whole screens again; the baseline, refit and rerun figures were drawn taller from the same data (baseline 420 to 600 units, phone 320 to 680; refit rows 32 to 44, panel gap 96 to 120; rerun rows 36 to 64 plus 11 per stacked dot), so the gaps between those sections sit within 25% of the median at 1440 (222 to 253px) and 390 (266 to 281px); on phones sources fits two screens (source list gaps 16px, ledger 24px under it).
- Also fixed in round 2, outside the gate's list: the AMENDMENT-4 ledger row printed its file name, now "AMENDMENT-4, 400 baseline sessions"; the refit lead said "sensitivity analysis" twice; the page title was 72 characters (verify's one warning), now 53.
- Round 2 (r29) FAIL 5: the four items above plus `no-visual` on #sources at 390 (14%, under the 15% FAIL line, after the phone ledger shrank). Fixed: the phone ledger rows back to 56 units and the sources opening paragraph set at body size, so the ledger covers about 17% and the section still fits two screens.
- Round 3 (r31) OPEN 4.

## Earlier build (AMENDMENT-3), kept for the record

The AMENDMENT-3 build ended at GATE: OPEN 4 (rounds used up): the last line of round 3 on the AMENDMENT-3 build (10 Dec, 13:29, private/scratch/logs/r21/gate.log). The build was armed before the markup changed (`gate.mjs --start dist/index.html --root dist --kind tech --category "PBT in Python reproduction study" --primary "Check a project budget" --new`, 12:10). Round 1 (r18) FAIL 11, round 2 (r19) FAIL 7, round 3 (r21) OPEN 4; round 3 closed the build. Waivers: 1 of 5 (`edge-left` nav logo, below). Between rounds, `gate.mjs --quick` looks (not rounds) went 14, 8 and 6.

## Open on the AMENDMENT-3 build (r21), each a house rule against a research-site requirement

- `no-visual` on #paper at 390: the section carries the paper's aims and the four-step counting rule as text, with the method diagram above the steps; on a phone the diagram is 342px wide and covers 7% of a two-screen section. A larger picture would be decoration; the rule's text is what a reader checks against the notebook.
- The phone application section is 4.33 screens tall (`screen-height` on the check section at 390). It holds the controls, the readout and both 13-row project tables, so a visitor can inspect the evidence for every project.
- `hero-fold` and `hero-maxchars` at 390 (1.49 screens): the first screen must hold the question, what the paper showed (Fig. 24 reproduced, with its denominator), the control, the sealed result and the rerun range beside the ruler; on a phone that stack runs past one screen.

Every 1440 finding from the earlier builds is gone: the hero window now sits on the page lines inside `.hero-text`, every section is one screen and the application two, the closing content ends at 836, and the caption under the tiles moved into the legend.

## AMENDMENT-3 rounds (10 Dec, 12:10 to 13:41)

- Copy and data: the hero leads with the question, Fig. 24 reproduced (C1), the control (C9), the sealed result across projects (C5, inconclusive) and the rerun range (C33); "supported" is gone from the first screen. #extension puts the sealed result and the sealed hypothesis (C28, C29) first and moves the fixed-cohort analysis into a disclosure labelled "Post hoc, within these 37 projects only" with the D = p_GO - p_sBG identity (C31). A new #reruns section shows AMENDMENT-3 (C32 to C39) and the test_hostnames_idn result (C40, C41) framed as a difference in setup. Limits add the hpack-only held-out check (C14) and the unrun refit; sources add C42 and C43 and a ledger of all four validation records.
- Fixes after the quick looks and round 1: caption under the tiles removed; hero window moved inside `.hero-text` and onto the page lines (strip, split-pair and container-edges gone); limits tightened to one screen; ledger under the source list (split-pair); playback readout on the left line; closed disclosures lay out only their summary (their hidden lists had counted as ink under #extension, #reruns and #limits); closing padding nav plus 24 above, 64 below.
- Fixes after round 2: stacked phone sections take two screens (`min-height: calc(2 * 100lvh)`), so no neighbour shows; phone Fig. 24 and tiles drawn taller so the gaps after #reproduction and #limits sit within 60% of the median.

## Earlier build (AMENDMENT-2, closed at round 3 with GATE: OPEN 15)

## Final rounds (10 Dec, 00:15 to 00:43)

- Round 2 changes (after r9's 32): every section after the hero is exactly one screen at 1440x900 and the application exactly two (`.section--fit` min-height 100svh with its content centred; `--h: 2` on the band), so each section starts on a whole screen; the hero window's columns sit on the page's one split line (`calc(50% - 20px)` plus a 32px gap puts the readouts at x 732, like every other split); the application's controls take columns 1 to 6 and the readout panel and export columns 7 to 12; `.app > * { min-width: 0 }`; Fig. 24 redrawn from the released sweep above the comparison table (our step curve at the 16 cutoffs in data.json, the paper's printed 55%, 76%, 86% and 96% as rings, claim C1); Lucide icons on the four source lines; headings name the study object (the paper's Hypothesis sweep, the 37 projects, 2 of 26 projects, one of 26 projects, the reproduction). Round 2 (r11, 00:21 to 00:25): verify PASS, `GATE: FAIL 21 (round 2 of 3)`.
- Round 3 changes (after r11's 21): the 26-row project table split into two tables side by side on desktop (13 rows each, the same columns, fixed widths), which ended the vertical scroll region whose clipped rows the checker read as text over the limits section; on phones the table fits the screen with smaller type instead of a 560px scroll; fit sections keep 64px of bottom padding and top-aligned splits; the statement centred in its screen; the hero chart column opens with its caption on the readouts' ruled line; the closing's gaps cut by 32px; the 37 projects drawn as tiles under the limits (2 with late finds, the other projects with any find, then none; numbers 37, 26 and 2 from the claims). Round 3 (r12, 00:30 to 00:33): verify PASS, `GATE: OPEN 15 (rounds used up)`.
- After the gate closed, two fixes the gate did not see, both for QA and legibility, not for the house rules: QA's 200% text check found the tile legend squeezed (it was SVG text), so the legend and the caption moved into HTML beside the tiles; on phones the Fig. 24 chart drops its 350 tick label, which ran into 500. A report-only consistency run after the legend move (`consistency.mjs --quick --widths 1440,390`, private/scratch/site-r11/consistency-post.json) shows the same 15 findings by check and section, with no new check; the tiles, now shorter than the kit's 80px picture floor at 1440, read as no picture there (a WARN in r12, with the legend inside the SVG), under the limits no-visual item that was already open at 390.
- Final lines on the final build (r14-final, 00:41 to 00:43): slop_scan 0 signs; verify PASS, 0 failures, 1 warning (title length); QA PASS 43 of 43, Lighthouse desktop and mobile 100/100/100, SEO 66 from noindex. The verify Lighthouse HTML reports moved to private/scratch/verify-lighthouse/r14-final/.

## Open on the final build (r12), each a house rule against a research-site requirement

- `no-visual` on paper, check, limits and sources (and limits at 390): these carry the four-step method list, the application with its two project tables, the limits list with the project tiles, and the provenance list. The kit wants about 25% of each section covered by a picture; a picture added only to fill them would be decoration, and every visual must come from results/. The data visuals that do exist (the ruler, Fig. 24, the interval chart, the readout strip, the tiles) come from data.json.
- `hero-screen`, `split-pair` (hero) and `container-edges` (hero caption): the hero window is one framed figure with its readouts; its 399px is the chart, not a docked strip, and its inner text starts 33px in from the frame's edge because the frame has padding. The first screen must hold the question, the finding with its denominator, the control and both primary results beside the ruler.
- `hero-fold` and `hero-maxchars` at 390: on a phone the same required content runs the hero to 1.5 screens.
- `section-height` on the closing: its content ends 16px into the 64px bottom padding the kit wants.
- `neighbour` (the statement at 1440; paper and reproduction at 390) and `screen-height` (check and limits at 390): on desktop every section is exactly one or two screens; on phones the sections hold their evidence at the length it needs, so the application runs to 4.1 screens and the limits to 2.1, and the next section can show under a short one.

## AMENDMENT-2 rounds (9 Dec, 22:50 to 23:38)

- Armed before the markup changed: `gate.mjs --start dist/index.html --root dist --kind tech --category "PBT in Python reproduction study" --primary "Check a project budget" --new`.
- Copy: the hero readouts, the extension section, the interval chart, the limits list and the sources section gained the fixed-cohort results (C21 to C27) beside the projects-resampled ones, each under a heading that names its setting. copy-lint: 0 FAIL, 2 WARN (unchanged, below).
- Round 1 (r5, 23:03 to 23:21): verify, the full check (consistency at five widths: 124 FAIL, 45 WARN, against 155 and 53 before; layout; shots at 1440, 1024, 820, 768, 390; perf 0 FAIL), gate `FAIL 33 (round 1 of 3)`.
- Fixed after round 1: paper, reproduction, extension, limits and sources sized to their content (`.section--fit`), which removed the empty lower 40% of each screen and the 498px gap between paper and reproduction; hero readouts' gap 16px to 8px so the hero ends at the 1440 fold; the interval chart redraws on a 360-unit canvas under 640px (it scrolled sideways before); the unused `button-styles` waiver removed.
- Round 2 (r6, 23:22 to 23:25): verify, gate `FAIL 31 (round 2 of 3)`.
- Fixed after round 2: disclosure summaries show their marker again (`display: list-item`); table cells never hyphenate; the project table keeps 560px on phones and scrolls in its named region.
- Round 3 (r7, 23:27 to 23:31): verify, gate `OPEN 36 (rounds used up)`, QA. New in it: off-grid (the summary text sat 17px in from the margin) and tap-size (the "h2" project button was 18px wide); both fixed (`list-style-position: outside`, `min-width: 44px`) and confirmed gone on the final build (r9).

## Open on the r9 build (superseded by the rounds above)

- `section-height` 5, `screen-short` 1, `screen-height` 1, `one-section` 3, `neighbour` 4, `one-heading` 1 (one section per screen): paper, reproduction, extension, limits and sources hold only what their claims need and are sized to it, so a section is 0.6 to 1.02 screens and the next heading shows in its screen. Padding each to a full screen left empty ground (slop_check T8 at 7 in the previous stage), and adding copy to fill it would add text without evidence.
- `no-visual` 5 and `text-only` 1 on paper, reproduction, check, limits and sources: these carry the method list, the Fig. 24 table, the application with its 26-row table, the limits list and the provenance list. A picture added only to fill them would be decoration; every visual must come from results/.
- `hero-screen`, `hero-fold`, `hero-maxchars`: the first screen holds the question, the finding with its denominator, the control and both primary results beside the ruler, so the window is taller than a 96px strip and the phone hero runs past one screen.
- `split-pair` 3 and `container-edges` 3: the hero window is one framed figure with its readouts, and the readout panel sits on the application grid's columns 5 to 12, not on the text splits' line.
- `copy-headings` 1: headings name the paper's object and the setting of each result (required: a claim sits under a heading that names its setting); there is no product noun to use.
- `bleed-one-side` 1 at 390: the 5-column project table scrolls inside its labelled region on phones, so its right side runs to the screen edge while scrolled to the start.

## Plan

- Line 1, kind: tech (page type software, site-kind tech).
- Line 2, deal: hero `centred` (deal.mjs, `--type software --has ui`); nav `nav-cards` re-dealt to `nav-split` (no photographs); footer `footer-columns`; close `close-word`; rhythm `dark-band`; buttons `solid`; mark `stack`; moment `marquee-row` re-dealt to `word-highlight`, because an endless loop breaks the site rule that playback is user-started and finite. Palette and type come from the orchestrator's brand step (palette.py, fonts.md, the design registry), not from `start.mjs deal`.
- Voice card: technical-dry; "we" for the study, "the paper" for the authors; sentences 8 to 16 words; no humour; house words inputs, mutations, late finds, project, budget, interval.

| Section | One idea | Picture and kind | Screens at 1440 |
|---|---|---|---|
| hero `#top` | the question, the finding with its denominator, the control, the primary, a saved example | the input ruler (object) | 1 |
| `#paper` | what the paper measured and how | the four-step method list (diagram) | 1 |
| `#reproduction` | Fig. 24 reproduced | the comparison table (UI) | 1 |
| `#extension` | the primary result and the models | the interval chart (object, second use) | 1 |
| `#concentration` | 46 late finds from 2 projects | the statement moment (type) | 1 |
| `#check` | the budget check, compare and export | the application on the dark band (UI, third use of the ruler idea as the strip) | 2 |
| `#limits` | what failed and what was not run | a list (none: allowed for a list once) | 1 |
| `#sources` | reruns, provenance and licences | a source list | 1 |
| `footer.closing` | close-word and the footer | the name set wide | 1 |

## Earlier rounds (first build, before AMENDMENT-2)

- Round 1 (13:27 to 13:45): full check (copy-lint 0 FAIL; consistency 155 FAIL and 53 WARN across five widths; layout 3 FAIL; perf 0 FAIL, 2 WARN; shots at 1440, 1024, 820, 768 and 390). GATE: FAIL 40 (round 1 of 3).
- Fixed after round 1: body text in Moss raised to 7:1 (`#445346`, dark `#A3B3A5`); the hero keeps two actions (the secondary "Read the method" removed); the hero top padding cut by 16px so it ends at the fold at 1440; headings renamed to nouns; the hero copy block carries `.hero-text`; the export note stacks under its button; the project table rows are 48px (was about 76px), so the dark band is 2.62 screens instead of more; the phone ruler is drawn on its own 360-unit canvas so the 100-input rule shows without scrolling; two waivers (below).
- Round 2 (14:33 to 15:14): the full five-width consistency run passed 30 minutes under a load average near 170 and was stopped; layout, shots, perf and the gate ran. GATE: FAIL 33 (round 2 of 3).
- Fixed after round 2: the `main:focus` outline rule removed (the browser's own focus-visible ring now applies); hyphenation limited to phones and enlarged text.
- Round 3 (15:29 to 15:35): verify, gate, then toolkit QA on the final build. GATE: OPEN 32 (rounds used up).

## Waivers (.taste-skill/waivers.json, 1 of 5 since the AMENDMENT-2 rounds; button-styles removed when it matched no finding)

- `button-styles` (the page): one primary and one secondary button; the third fill is the same primary inside the inverse dark band, where the accent takes its dark value `#EF9365` so the label keeps 7:1.
- `edge-left` nav logo: the dealt nav-split layout centres the wordmark by design.

## Earlier build: open after its round 3 (kept for the record)

- `no-visual` on `#paper`, `#reproduction`, `#check`, `#limits`, `#sources`: the kit wants a picture in every section. These sections carry the method list, the Fig. 24 comparison table, the application and its 26-row project table, the limits and the provenance list; a picture added only to fill them would be decoration, which the study rules forbid (every visual comes from results/).
- `section-height`, `section-air`, `sparse`, `empty-area`, `one-section`, `section-gaps`, `neighbour` (the same rule, one section per screen): `#check` holds the application plus all 26 projects (2.62 screens at 1440), and `#reproduction`, `#limits` and `#sources` hold only what the claims need, so a full-screen section leaves empty ground under them. Padding them out would add copy without evidence; merging them changes the site standard's section order (paper, reproduction, extension, application, limits, sources).
- `hero-screen`, `hero-fold`, `hero-maxchars` at 390: the first screen must hold the question, the finding with its denominator, the control, the primary result and a saved example beside the figure, so on a phone the hero grows past one screen.
- `split-pair` and `container-edges` on the hero window and the readout panel: the hero window is a figure with its readouts, framed as one block, not a text and picture split; the readout panel sits in the application grid's right columns.
- `copy-headings` on "The paper's mutation sweep": the heading names the paper's object; the kit wants a product or place noun.
- Copy WARNs kept: `copy-stat-strip` (the Fig. 24 table is the reproduction itself; every figure from claims.json) and `copy-footer-signoff` (the footer disclosure required on every study site).

## Copy-lint (no browser)

`copy-lint.mjs dist/index.html --kind tech`: 0 FAIL, 2 WARN (`copy-stat-strip`, `copy-footer-signoff`, both kept for the reasons above). An earlier `copy-reveal` WARN was fixed by rewording.
