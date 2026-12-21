# website/build

- `project_data.py`: writes `public/data.json` from claims.json and results/ (including the AMENDMENT-3 block from results/run-7/analysis.json, results/amendment-3-idn-check.json and results/amendment-3-rerun.json, and the AMENDMENT-4 block from results/run-8/analysis.json, results/amendment-4-validation.json and results/amendment-4-rerun.json, with the run-7 and run-8 session files hashed). It refuses to write unless every validation record that is not superseded passed and every input it hashed is unchanged.
- `check_projection.py`: compares every field of `dist/data.json` back to its source; prints `projection check PASS`. Run from the package folder: `python3 website/build/check_projection.py`.
- `share_card.py`: draws the og:image share card from data.json.
