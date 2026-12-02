#!/usr/bin/env python3
"""Does coarsening the marriage and end dates, and imputing them back, bias the
divorce estimates? (Task 25, stage 3)

From cycle 10 the NSFG publishes the year of the first marriage and of its
end, the interview month and the completed age (and, for men, a MAR1DISS
category). Cycles 6-9 have month-level dates, so they can be coarsened the
same way (`nsfg.divorce.coarsen_spells`), imputed back by each method
(`nsfg.divorce.impute`), and the estimates compared with those from the real
dates on the same marriages.

Estimates, the weighted Aalen-Johansen cumulative incidence of separation or
divorce (`cumulative_incidence`) by decade of marriage:

    marginal      all first marriages
    band          within each band of age at marriage
    under 30      standardized over the two bands under 30 (under 25, 25-29),
                  with the pooled distribution of those bands as reference,
                  the comparison adopted in stage 2

Methods: midpoint (the readers' mid-year dates), uniform, triangular, joint
(with the MAR1DISS category, as NCHS publishes it for both sexes from
2015-2017), and joint without the category (the women's extracts until
pdt-nsfg #11). The stochastic methods are averaged over the imputations.

Compared at durations where at least 50 marriages are at risk with the real
dates. `rough se` is sqrt(F (1 - F) / n_eff) with Kish's effective size of the
cell at the wedding, a yardstick for the differences, not the design-based
standard error (stage 4).

    python scripts/check_divorce_coarsening.py
    python scripts/check_divorce_coarsening.py --sex male --imputations 40 --save
"""

import argparse
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nsfg.divorce import (  # noqa: E402
    coarsen_spells,
    cumulative_incidence,
    impute,
    spells,
)
from nsfg.paths import FIGURES, interim  # noqa: E402

SOURCES = {"female": "FemMarriageData.parquet", "male": "MaleMarriageData.parquet"}
GRID = [0.5, 1, 2, 5, 10, 15, 20]
DECADES = [1980, 1990, 2000, 2010]
UNDER_30 = {"<25": ["<20", "20-24"], "25-29": ["25-29"]}
MIN_AT_RISK = 50
METHODS = ["midpoint", "uniform", "triangular", "joint", "joint, no category"]


def estimates(sp):
    """{(estimate, decade, t): F_D} for one set of spells."""
    out = {}
    under = sp[sp.band.isin(["<20", "20-24", "25-29"])]
    group = np.where(under.band == "25-29", "25-29", "<25")
    pi = under.groupby(group).weight.sum()
    pi = pi / pi.sum()

    def ci(g):
        return cumulative_incidence(g.duration, g.ended, g.weight, GRID).F_D

    for decade in DECADES:
        d = sp[sp.decade == decade]
        if d.empty:
            continue
        for t, v in ci(d).items():
            out[("marginal", decade, t)] = v
        for band, g in d.groupby("band", observed=True):
            for t, v in ci(g).items():
                out[(f"band {band}", decade, t)] = v
        std = 0
        for name, members in UNDER_30.items():
            g = d[d.band.isin(members)]
            std = std + pi.get(name, 0) * (ci(g) if len(g) else np.nan)
        for t, v in std.items():
            out[("under 30", decade, t)] = v
    return pd.Series(out)


def support(sp):
    """{(estimate, decade, t): (at risk, n_eff at the wedding)} with real dates."""
    out = {}

    def cell(g, key):
        n_eff = g.weight.sum() ** 2 / (g.weight**2).sum()
        for t in GRID:
            out[key + (t,)] = ((g.duration >= t).sum(), n_eff)

    for decade in DECADES:
        d = sp[sp.decade == decade]
        if d.empty:
            continue
        cell(d, ("marginal", decade))
        for band, g in d.groupby("band", observed=True):
            cell(g, (f"band {band}", decade))
        u = d[d.band.isin(["<20", "20-24", "25-29"])]
        for t in GRID:
            # standardized: the thinner of the two bands
            parts = [d[d.band.isin(m)] for m in UNDER_30.values()]
            at = min((p.duration >= t).sum() for p in parts)
            n_eff = min(p.weight.sum() ** 2 / (p.weight**2).sum() for p in parts if len(p))
            out[("under 30", decade, t)] = (at, n_eff)
        del u
    return out


def run(sp, n_imputations, seed):
    month = sp[~sp.coarse]
    truth = estimates(month)
    with_cat = coarsen_spells(month, categories=True)
    without = coarsen_spells(month, categories=False)
    rng = np.random.default_rng(seed)
    results, flagged = {}, {}
    for method in METHODS:
        coarse = without if method == "joint, no category" else with_cat
        how = "joint" if method.startswith("joint") else method
        draws = 1 if how == "midpoint" else n_imputations
        ests, flags = [], 0
        for _ in range(draws):
            im = impute(coarse, rng, how)
            flags += im.flagged.sum()
            ests.append(estimates(im))
        results[method] = pd.concat(ests, axis=1).mean(axis=1)
        flagged[method] = flags / draws
    return truth, results, flagged, support(month)


def table(truth, results, sup):
    rows = []
    for key, f in truth.items():
        at, n_eff = sup.get(key, (0, 0))
        if at < MIN_AT_RISK or np.isnan(f):
            continue
        se = np.sqrt(f * (1 - f) / n_eff) if 0 < f < 1 else np.nan
        row = {"estimate": key[0], "decade": key[1], "t": key[2], "truth": f,
               "rough se": se}
        for method, est in results.items():
            row[method] = est.get(key, np.nan) - f
        rows.append(row)
    return pd.DataFrame(rows)


def summarize(tab):
    kind = tab.estimate.where(~tab.estimate.str.startswith("band"), "band")
    pp = tab[METHODS] * 100
    z = tab[METHODS].div(tab["rough se"], axis=0)
    short = tab.t <= 2
    out = pd.DataFrame(
        {
            "mean diff": pp.groupby(kind).mean().stack(),
            "mean |diff|": pp.abs().groupby(kind).mean().stack(),
            "max |diff|": pp.abs().groupby(kind).max().stack(),
            "mean |diff|, t <= 2": pp[short].abs().groupby(kind[short]).mean().stack(),
            "mean |diff| / rough se": z.abs().groupby(kind).mean().stack(),
        }
    )
    out.index.names = ["estimate", "method"]
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--sex", choices=list(SOURCES), nargs="*", default=list(SOURCES))
    parser.add_argument("--imputations", type=int, default=20)
    parser.add_argument("--seed", type=int, default=17)
    parser.add_argument("--save", action="store_true",
                        help="write figures/divorce_coarsening_check_{sex}.csv")
    args = parser.parse_args()

    for sex in args.sex:
        sp = spells(pd.read_parquet(interim(SOURCES[sex])))
        start = time.time()
        truth, results, flagged, sup = run(sp, args.imputations, args.seed)
        tab = table(truth, results, sup)
        n = (~sp.coarse).sum()
        print(f"\n=== {sex}: {n} first marriages with month-level dates, cycles 6-9 "
              f"({time.time() - start:.0f}s)")
        print("flagged as contradictory, per imputation:",
              {m: round(f, 1) for m, f in flagged.items()})
        print("\ndifferences from the real dates, percentage points "
              "(mean |diff| / rough se: in units of the rough se)\n")
        print(summarize(tab).round(2).to_string())
        at = tab[tab.estimate.isin(["marginal", "under 30"]) & tab.t.isin([0.5, 1, 2, 5, 10])]
        print("\nmarginal and under-30 estimates, difference from the real dates (points)\n")
        show = at.set_index(["estimate", "decade", "t"])
        show = pd.concat([show[["truth"]] * 100, show[METHODS] * 100], axis=1)
        print(show.round(2).to_string())
        if args.save:
            path = FIGURES / f"divorce_coarsening_check_{sex}.csv"
            tab.round(5).to_csv(path, index=False)
            print(f"  -> {path}")


if __name__ == "__main__":
    main()
