"""Id-level zero-event bounds for the same-seed pairs (authored diagnostic, fix round 5).

Pairs are 20 per mutant, so a pair-level bound treats clustered pairs as independent.
This counts mutants with any discordant pair and gives exact Clopper-Pearson upper bounds
for zero events, read from run-9 (AMENDMENT-5) and run-10 (AMENDMENT-6) analyses.
Also tallies the 46 released late finds by paired attribution across run-9, run-10 and run-11.
"""
import json
from pathlib import Path

PKG = Path(__file__).resolve().parents[1]


def cp_upper_zero(n, alpha):
    return 100 * (1 - alpha ** (1 / n))


def load(rel):
    return json.loads((PKG / rel).read_text())


def discordant(m):
    return m["b_mutant_only"] + m["c_wt_only"]


def main():
    a5 = load("results/run-9/analysis.json")
    a6 = load("results/run-10/analysis.json")
    a7 = load("results/run-11/analysis.json")
    per = a5["per_mutant"]
    late21 = [str(i) for i in a5["P1_late21"]["ids"]]
    others = [k for k in per if k != "109"]
    late_disc = sum(1 for k in late21 if discordant(per[k]) > 0)
    other_disc = sum(1 for k in others if discordant(per[k]) > 0)
    out = {
        "label": "authored diagnostic",
        "source": ["results/run-9/analysis.json", "results/run-10/analysis.json", "results/run-11/analysis.json"],
        "method": "exact Clopper-Pearson upper bound for 0 events of n: 1 - (alpha)^(1/n); two-sided uses alpha 0.025, one-sided alpha 0.05",
        "late21_ids": {
            "ids": len(late21), "ids_with_any_discordant_pair": late_disc,
            "upper_two_sided_pct": round(cp_upper_zero(len(late21), 0.025), 2),
            "upper_one_sided_pct": round(cp_upper_zero(len(late21), 0.05), 2),
        },
        "all75_without_109_ids": {
            "ids": len(others), "ids_with_any_discordant_pair": other_disc,
            "upper_two_sided_pct": round(cp_upper_zero(len(others), 0.025), 2),
        },
    }
    dec = a6["C_paired"]["src/hyperlink/test/test_hypothesis.py::TestHypothesisStrategies::test_decoded_urls"]
    hp = a7["paired"]
    dec_attr = sum(1 for v in dec.values() if v["attributable"])
    out["late46_by_paired_attribution"] = {
        "hyperlink_test_hostnames_idn": {"ids": 21, "attributable": a5["P1_late21"]["k"]},
        "hyperlink_test_decoded_urls": {"ids": 3, "attributable": dec_attr},
        "hpack_test_ordering_applies_to_encoding": {"ids": hp["ids"], "attributable": hp["attributable"]},
    }
    h = out["late46_by_paired_attribution"]
    out["late46_by_paired_attribution"]["total"] = {
        "ids": sum(v["ids"] for v in h.values()),
        "attributable": sum(v["attributable"] for v in h.values()),
    }
    (PKG / "results/amendment-7-writer-bounds.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
