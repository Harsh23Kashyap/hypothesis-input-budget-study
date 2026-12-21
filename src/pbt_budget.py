"""RQ3 replay (Fig. 24, Table 5) and input-budget extrapolation on the released parameter sweep.

Unit of analysis: a mutation, identified by (filename, mutation). Its first-detection input K is the
notebook's quantity: the minimum of foundidx + 1 over rows with status "Killed" and a recorded foundidx.
"""
import hashlib
import math

import numpy as np
import pandas as pd
from scipy import optimize, special

FIG24_KS = [0, 1, 5, 10, 20, 30, 40, 50, 100, 150, 200, 250, 300, 350, 400, 450, 500]
DETECTION_COLS = ["roundtrip", "partial_roundtrip", "commutative", "const_eq", "const_inclusion", "inclusion",
                  "typecheck", "const_bounds", "gen_val_bounds", "exception", "const_neq", "gen_val_neq"]


def load_sweep(path):
    df = pd.read_csv(path, keep_default_na=False, dtype=str)
    df["found"] = df["foundidx"] != "None"
    df["k"] = np.where(df["found"], pd.to_numeric(df["foundidx"].where(df["found"], "0")) + 1, np.inf)
    df["validcount"] = pd.to_numeric(df["validcount"])
    df["time"] = pd.to_numeric(df["time"])
    return df


def dev_projects(projects):
    """Development slice: projects whose sha256(name) is divisible by 4. Fixed before any outcome was computed."""
    return sorted(p for p in set(projects) if int(hashlib.sha256(p.encode()).hexdigest(), 16) % 4 == 0)


def fig24_counts(df, ks=FIG24_KS):
    """The notebook's Fig. 24 rule: count of mutations whose minimum first-detection input is <= k."""
    hit = df[(df["status"] == "Killed") & df["found"]]
    kmin = hit.groupby(["filename", "mutation"])["k"].min()
    return {k: int((kmin <= k).sum()) for k in ks}


def fig24_shares(counts, base=500):
    return {k: counts[k] / counts[base] for k in counts}


def table5_times(df, tested_detections):
    """The notebook's Table 5 rule: median time per (project, test), scaled to 100 inputs, mean per category."""
    t = df.groupby(["filename", "test"]).agg(time=("time", "median")).reset_index()
    t["per100"] = t["time"] / 500 * 100
    t["name"] = t["test"].str.split("::").str[-1]
    td = tested_detections
    rows = []
    for _, r in t.iterrows():
        match = td[td["function"] == r["name"]]
        if len(match):
            first = match.iloc[0]
            rows.append({"per100": r["per100"], **{c: str(first[c]) == "True" for c in DETECTION_COLS}})
    cat = pd.DataFrame(rows)
    return {c: float(cat.loc[cat[c], "per100"].mean()) for c in DETECTION_COLS}


def mutation_table(df):
    """One row per mutation: first-detection input K (inf if never) and the longest run of valid inputs V."""
    d = df.assign(kk=np.where((df["status"] == "Killed") & df["found"], df["k"], np.inf))
    g = d.groupby(["filename", "mutation"])
    return pd.DataFrame({"K": g["kk"].min(), "V": g["validcount"].max()}).reset_index()


def pair_table(df):
    d = df.assign(kk=np.where((df["status"] == "Killed") & df["found"], df["k"], np.inf))
    return d[["filename", "mutation", "test", "kk", "validcount"]].rename(columns={"kk": "K", "validcount": "V"})


def censored_view(units, cutoff):
    """What a user who stopped at `cutoff` inputs sees: times <= cutoff, and survival times for the rest.

    A unit not found by the cutoff survived min(V, cutoff) inputs; it is still at risk only if V >= cutoff.
    """
    found = units["K"] <= cutoff
    t_found = units.loc[found, "K"].to_numpy(float)
    surv = np.minimum(units.loc[~found, "V"].to_numpy(float), cutoff)
    at_risk = int((units.loc[~found, "V"] >= cutoff).sum())
    return t_found, surv, at_risk


# Models fit on inputs 2..cutoff. Input 1 is Hypothesis's deterministic phase (the all-zeros simplest
# example, or a replayed stored failure), so the random-input process starts at input 2: j = K - 1.

def _late_view(t_found, surv):
    """Inputs after the first, as (values, counts) pairs: detection times j = K - 1 and survival lengths."""
    jt = t_found[t_found >= 2] - 1
    js = surv - 1
    js = js[js >= 1]
    return np.unique(jt, return_counts=True), np.unique(js, return_counts=True)


SBG_BOUNDS = [(-10.0, 10.0), (-10.0, 10.0)]


def fit_sbg(t_found, surv):
    """Shifted beta-geometric: each mutation has its own per-input detection chance p ~ Beta(a, b)."""
    (jt, nt), (js, ns) = _late_view(t_found, surv)

    def nll(theta):
        a, b = np.exp(theta)
        lb = special.betaln(a, b)
        ll = np.sum(nt * (special.betaln(a + 1, b + jt - 1) - lb)) + np.sum(ns * (special.betaln(a, b + js) - lb))
        return -ll

    # log a and log b are bounded to [-10, 10]: beyond that betaln loses precision, and b = e^10 is already
    # indistinguishable from one shared detection chance over 500 inputs.
    best = None
    for start in ([-3.0, 0.0], [-1.0, 2.0], [-5.0, -2.0], [0.0, 4.0]):
        r = optimize.minimize(nll, start, method="L-BFGS-B", bounds=SBG_BOUNDS)
        if best is None or r.fun < best.fun:
            best = r
    a, b = np.exp(best.x)
    at_bound = bool(np.any(np.isclose(best.x, [lo for lo, _ in SBG_BOUNDS]) | np.isclose(best.x, [hi for _, hi in SBG_BOUNDS])))
    return {"model": "sbg", "a": float(a), "b": float(b), "nll": float(best.fun), "at_bound": at_bound}


def sbg_survival(a, b, j):
    return np.exp(special.betaln(a, b + j) - special.betaln(a, b))


def _nhpp_fit(jt, horizon, mean_fn, rate_fn, starts, bounds):
    vals, cnt = np.unique(jt, return_counts=True)

    def nll(theta):
        p = np.exp(theta)
        lam = rate_fn(vals, *p)
        if np.any(lam <= 0) or not np.all(np.isfinite(lam)):
            return 1e18
        return -(np.sum(cnt * np.log(lam)) - mean_fn(horizon, *p))

    best = None
    for s in starts:
        r = optimize.minimize(nll, s, method="L-BFGS-B", bounds=bounds)
        if best is None or r.fun < best.fun:
            best = r
    return np.exp(best.x), float(best.fun)


def go_mean(t, a, b):
    return a * (1 - np.exp(-b * t))


def go_rate(t, a, b):
    return a * b * np.exp(-b * t)


def mo_mean(t, lam, th):
    return np.log1p(lam * th * t) / th


def mo_rate(t, lam, th):
    return lam / (1 + lam * th * t)


def fit_go(t_found, cutoff):
    jt = t_found[t_found >= 2] - 1
    n = max(len(jt), 1)
    (a, b), f = _nhpp_fit(jt, cutoff - 1, go_mean, go_rate, [[math.log(n * 1.2), math.log(0.05)], [math.log(n * 3), math.log(0.005)]],
                              [(math.log(n), math.log(n) + 12), (-15.0, 3.0)])
    return {"model": "goel_okumoto", "a": float(a), "b": float(b), "nll": f}


def fit_mo(t_found, cutoff):
    jt = t_found[t_found >= 2] - 1
    n = max(len(jt), 1)
    (lam, th), f = _nhpp_fit(jt, cutoff - 1, mo_mean, mo_rate, [[math.log(n / 10), math.log(0.05)], [math.log(n), math.log(0.5)], [math.log(n / 50), math.log(0.01)]],
                                [(-15.0, math.log(n) + 3), (-15.0, 5.0)])
    return {"model": "musa_okumoto", "lam": float(lam), "th": float(th), "nll": f}


def predict_additions(units, cutoff, horizon, model):
    """Expected number of units first found in (cutoff, horizon], from the censored view at `cutoff` only."""
    t_found, surv, at_risk = censored_view(units, cutoff)
    if model == "none":
        return 0.0, {"model": "none"}
    if model == "sbg":
        fit = fit_sbg(t_found, surv)
        s_c, s_h = sbg_survival(fit["a"], fit["b"], cutoff - 1), sbg_survival(fit["a"], fit["b"], horizon - 1)
        return float(at_risk * (1 - s_h / s_c)), fit
    if model == "goel_okumoto":
        fit = fit_go(t_found, cutoff)
        return float(go_mean(horizon - 1, fit["a"], fit["b"]) - go_mean(cutoff - 1, fit["a"], fit["b"])), fit
    if model == "musa_okumoto":
        fit = fit_mo(t_found, cutoff)
        return float(mo_mean(horizon - 1, fit["lam"], fit["th"]) - mo_mean(cutoff - 1, fit["lam"], fit["th"])), fit
    raise ValueError(model)


MODELS = ["sbg", "goel_okumoto", "musa_okumoto", "none"]


def endpoint(units, cutoff=100, horizon=500, models=MODELS):
    """Observed and predicted share of the horizon's finds already found by the cutoff (the paper's '86%')."""
    d_c = int((units["K"] <= cutoff).sum())
    d_h = int((units["K"] <= horizon).sum())
    out = {"found_by_cutoff": d_c, "found_by_horizon": d_h, "observed_additions": d_h - d_c,
           "observed_share": d_c / d_h if d_h else float("nan"), "models": {}}
    for m in models:
        add, fit = predict_additions(units, cutoff, horizon, m)
        share = d_c / (d_c + add) if (d_c + add) > 0 else float("nan")
        out["models"][m] = {"predicted_additions": add, "predicted_share": share,
                            "error_pp": 100 * (share - out["observed_share"]), "fit": fit}
    return out


def cluster_bootstrap(units, stat, b=2000, seed=0, cluster="filename"):
    """Resample whole projects with replacement; `stat` maps a unit table to a dict of floats."""
    rng = np.random.default_rng(seed)
    groups = {k: g for k, g in units.groupby(cluster)}
    keys = sorted(groups)
    draws = []
    for _ in range(b):
        pick = rng.integers(0, len(keys), len(keys))
        parts = []
        for i, idx in enumerate(pick):
            g = groups[keys[idx]].copy()
            g[cluster] = f"{keys[idx]}#{i}"
            parts.append(g)
        draws.append(stat(pd.concat(parts, ignore_index=True)))
    return draws


def percentile_ci(values, level=0.95):
    v = np.asarray([x for x in values if np.isfinite(x)], float)
    lo, hi = np.percentile(v, [100 * (1 - level) / 2, 100 * (1 + level) / 2])
    return float(lo), float(hi), int(len(v))
