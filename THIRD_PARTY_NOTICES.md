# Third-party notices

## Data

- python-pbt-eval by Savitha Ravi and Michael Coblenz (github.com/ucsd-salad/python-pbt-eval at 29ef46af; Zenodo DOI 10.5281/zenodo.16921991), CC BY 4.0. Read at run time from a local download; not redistributed here. Details in DATA_AND_LICENSES.md.

## Python environment

- numpy 2.2.6, pandas 2.2.3 and scipy 1.15.3 (BSD 3-clause) and pytest 8.4.2 (MIT), installed from environment/uv.lock, not vendored.

## AMENDMENT-3 to AMENDMENT-10 rerun environment (installed, not vendored)

- Hypothesis fork github.com/saviravi/hypothesis at 67bd0b83 (MPL 2.0, David R. MacIver and contributors) and mutmut fork github.com/saviravi/mutmut at 8d48be9f (BSD 3-clause, Anders Hovmöller), with the pins in environment/a3/requirements.txt (including idna 2.10, licence metadata "BSD-like").
- Projects run: hpack at 02afcab2 (MIT) and hyperlink at ec7d1726 (MIT; AMENDMENT-4 ran its test_hostnames_idn on unmutated copies, AMENDMENT-5 on unmutated and mutated copies with the same seeds; AMENDMENT-6 ran the other PBTs of hpack and hyperlink on unmutated copies, test_decoded_urls on mutated copies, and one planted mutant of hyperlink's hypothesis.py; AMENDMENT-7 traced line coverage of unmutated hyperlink and hpack, reran the planted mutant and one unmutated test_hostnames_idn session, and ran hpack's test_ordering_applies_to_encoding on unmutated and mutated hpack with the same seeds; AMENDMENT-8 ran test_hostnames_idn on unmutated copies with the fork's default deadline and health checks and on chains of the 75 mutated copies, with and without a shared example database; AMENDMENT-10 ran test_hostnames_idn on unmutated and the 75 mutated copies with the fork's defaults and with the study's settings, and the whole hyperlink test suite on unmutated and 4 mutated copies). Not copied into this repository.

## Website

- Fonts: Petrona (Ringo R. Seeber) and Hanken Grotesk (Alfredo Marco Pradil, Hanken Design Co.), SIL Open Font License 1.1, installed from the npm packages `@fontsource-variable/petrona` 5.3.1 and `@fontsource-variable/hanken-grotesk` 5.3.1 and bundled by the build. Licence checked with the /ui `fonts.py google` command on 2026-12-09 (Google Fonts METADATA: OFL). Each package ships its `LICENSE` file.
- Icons: Lucide (lucide-static 1.68.0), ISC licence. The download, play, pause and sun-moon paths are inlined in `website/index.html`.
- Statement moment: tasteskill 2.5.1 by Leonxlnx (github.com/Leonxlnx/taste-skill), MIT licence, copied verbatim (licence file beside them in `website/public/kit/moments/LICENSE`):
  - `website/public/kit/moments/moments.js`
  - `website/public/kit/moments/lib.js`
  - `website/public/kit/moments/word-highlight/moment.js`
  - `website/public/kit/moments/word-highlight/moment.css`
- Segmented control: `website/src/segmented.ts` and its CSS are a port of the /ui kit's `navigation/segmented-control`, which follows the transitions.dev "16-tabs-sliding" snippet.
- Design review method: the unslop guide's tells and token advice, from Damir Sokolovsky's work, CC BY 4.0, used for `website/UNSLOP_REVIEW.md` (no code or text copied into the site).
- Build tools (not shipped in the page): Vite and TypeScript, MIT and Apache-2.0.

The served font license copies are in `website/public/licenses/`; they are copied unchanged from the pinned installed packages.
