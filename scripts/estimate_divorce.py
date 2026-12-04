#!/usr/bin/env python3
"""Estimate the share of first marriages that ended in separation or divorce,
by years since the wedding and decade of marriage, and cache the result
(Task 25, stage 5).

The estimation half of the divorce analysis, as estimate_marriage.py is for
first marriage. For each sex (women from 1982, men from 2002;
nsfg.divorce.spells), over imputations of the coarse dates by the joint draw,
`nsfg.divorce.incidence_curves` gives, by decade of marriage:

    marginal      all first marriages (Aalen-Johansen, widowhood competing)
    1 - KM, widowhood censored   for comparison
    band <20, band 20-24, band 25-29, band 30+   within bands of age at marriage
    under 30      standardized over three bands of age at marriage under 30,
                  by sex (nsfg.divorce.UNDER_30_EDGES): women under 22, 22-24,
                  25-29; men under 24, 24-25, 26-29
    with 30+      the same, and 30 and over

with design-based 90% intervals combined by Rubin's rules. Each curve is
reported to the duration `nsfg.divorce.reporting_limits` allows: the support
rule for every estimate, and for the marginal curves also the limit beyond
which the age limits tilt the risk set toward young marriages.

    python scripts/estimate_divorce.py                 # both sexes
    python scripts/estimate_divorce.py --sex male --imputations 20

Writes, per sex:

    data/interim/divorce_by_decade_{sex}.parquet   every estimate, with
        columns estimate, decade, t, fraction, se, low, high, at_risk, dof,
        imputation_var, limit, reported
    figures/divorce_by_decade_{sex}.csv   the reported rows, rounded: the
        published estimates (aggregates, no respondent-level data)
    figures/divorce_limits_{sex}.csv      the reporting limits and why
"""

import argparse
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nsfg.divorce import (  # noqa: E402
    UNDER_30_EDGES,
    incidence_curves,
    reporting_limits,
    spells,
)
from nsfg.paths import FIGURES, interim  # noqa: E402

SOURCES = {"female": "FemMarriageData.parquet", "male": "MaleMarriageData.parquet"}
DECADES = {"female": [1960, 1970, 1980, 1990, 2000, 2010, 2020],
           "male": [1980, 1990, 2000, 2010, 2020]}
GRID = np.arange(0, 30.25, 0.25)
SUMMARY_T = [2, 5, 10, 20]


def estimate(sex, n_imputations, n_draws, seed):
    path = interim(SOURCES[sex])
    if not path.exists():
        sys.exit(f"{path} not found -- run `make data` first")
    sp = spells(pd.read_parquet(path))
    rng = np.random.default_rng(seed)
    start = time.time()
    edges = UNDER_30_EDGES[sex]
    curves = incidence_curves(sp, n_imputations, rng, GRID, DECADES[sex], "joint", 0.90, edges)
    limits = reporting_limits(sp, rng, n_draws, "joint", DECADES[sex], edges)
    print(f"\n{sex}: {len(sp)} first marriages, left out {sp.attrs['dropped']}; "
          f"{n_imputations} imputations ({time.time() - start:.0f}s)")

    out = curves.reset_index()
    out = out.merge(limits["limit"].reset_index(), on=["estimate", "decade"], how="left")
    out["reported"] = out.t <= out.limit
    return out, limits


def summary(out):
    """Percent ended at selected durations, marginal and under 30, reported
    cells only."""
    rows = out[out.estimate.isin(["marginal", "under 30"]) & out.t.isin(SUMMARY_T)]
    rows = rows.assign(cell=lambda d: (100 * d.fraction).round(1).astype(str) + " ("
                       + (100 * d.low).round(1).astype(str) + "-"
                       + (100 * d.high).round(1).astype(str) + ")")
    rows.loc[~rows.reported, "cell"] = ""
    return rows.pivot_table(index=["estimate", "decade"], columns="t", values="cell",
                            aggfunc="first").fillna("")


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--sex", choices=list(SOURCES), nargs="*", default=list(SOURCES))
    parser.add_argument("--imputations", type=int, default=40)
    parser.add_argument("--draws", type=int, default=11,
                        help="imputations for the reporting limits")
    parser.add_argument("--seed", type=int, default=17)
    args = parser.parse_args()

    for sex in args.sex:
        out, limits = estimate(sex, args.imputations, args.draws, args.seed)
        out.to_parquet(interim(f"divorce_by_decade_{sex}.parquet"))
        cols = ["estimate", "decade", "t", "fraction", "se", "low", "high", "at_risk"]
        out[out.reported][cols].round(5).to_csv(FIGURES / f"divorce_by_decade_{sex}.csv",
                                               index=False)
        limits.to_csv(FIGURES / f"divorce_limits_{sex}.csv")
        print("\npercent of first marriages ended in separation or divorce, "
              "with 90% intervals\n")
        print(summary(out).to_string())


if __name__ == "__main__":
    main()
