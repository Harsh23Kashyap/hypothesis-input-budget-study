# website/tools

- `check_export.py`: checks a budget record exported by the site. It accepts the record only when its data hash matches the data.json it was made from, every claim id exists, every project row equals data.json and the rule outcome recomputes. Usage from the package folder: `python3 website/tools/check_export.py <record.json>`; exit 0 and `ACCEPT` on success.
