"""Amendment 2 (AMENDMENT-2.md): a bootstrap stratified by project, for the fixed-cohort interval.

Every replicate keeps every project. Within each project its units are drawn with replacement, as many
as the project has. The fits are the AMENDMENT-1 ones: install() (pbt_budget_a1.install) swaps the profiled
Goel-Okumoto fit into the sealed module, and stratified_bootstrap calls it before the first replicate.
Replicate r draws, for each project in sorted order, rng.integers(0, n_p, n_p) from one generator seeded once.
"""
import numpy as np

import pbt_budget_a1 as a1

install = a1.install


def strata_positions(units, strata="filename"):
    """Sorted stratum names and the row positions of each stratum."""
    codes = units[strata].to_numpy()
    keys = sorted(set(codes))
    return keys, [np.flatnonzero(codes == k) for k in keys]


def stratified_indices(units, b, seed, strata="filename"):
    """Row positions of each of the b replicates."""
    rng = np.random.default_rng(seed)
    _, pos = strata_positions(units, strata)
    for _ in range(b):
        yield np.concatenate([p[rng.integers(0, len(p), len(p))] for p in pos])


def stratified_bootstrap(units, stat, b=10000, seed=0, strata="filename", progress=None, every=1000):
    """Apply `stat` (unit table -> dict of floats) to b stratified replicates; returns the list of dicts."""
    install()
    units = units.reset_index(drop=True)
    draws = []
    for i, idx in enumerate(stratified_indices(units, b, seed, strata)):
        draws.append(stat(units.iloc[idx].reset_index(drop=True)))
        if progress is not None and (i + 1) % every == 0:
            progress(i + 1)
    return draws
