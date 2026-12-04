#!/usr/bin/env python3
"""Are the divorce estimates' standard errors right? (Task 25, stage 4)

R's survey package has no competing-risk estimator, so the design-based
variance of the Aalen-Johansen estimate (`Design.cumulative_incidence`,
`standardized_incidence`) is checked two ways, on the cycles with month-level
dates (2002 to 2013-2015):

    jackknife     the linearized standard error against a delete-one-PSU
                  jackknife (JKn: each PSU dropped in turn, the rest of its
                  stratum reweighted by n_h / (n_h - 1)), for the marginal and
                  under-30 standardized estimates by decade of marriage

    calibration   PSUs resampled with replacement within strata; each
                  resample is coarsened by the 2015 rules, imputed by the
                  joint draw, and combined by Rubin's rules
                  (`incidence_curves`). Two questions:
                  - does the between-imputation variance predict how far the
                    imputed estimate falls from the same resample's real-date
                    estimate? (sd ratio near 1)
                  - do the imputed intervals cover the full sample's
                    real-date estimate as often as the real-date intervals do?
                  A naive PSU bootstrap with two PSUs per stratum has about
                  half the design variance, so both coverages run above
                  nominal; what matters is that they agree.

    python scripts/check_divorce_variance.py
    python scripts/check_divorce_variance.py --sex female --resamples 100 --imputations 10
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
    incidence_curves,
    spells,
)
from nsfg.paths import interim  # noqa: E402

SOURCES = {"female": "FemMarriageData.parquet", "male": "MaleMarriageData.parquet"}
GRID = [1.0, 2.0, 5.0, 10.0, 15.0]
DECADES = [1980, 1990, 2000]
ESTIMATES = ["marginal", "under 30"]
# the standardization this check was run with (stage 4), before the bands
# were refined (nsfg.divorce.UNDER_30_EDGES)
UNDER_30 = {"<25": ["<20", "20-24"], "25-29": ["25-29"]}
STAGE4_EDGES = [0, 25, 30]
CONF = 0.90


def point(sp, weight):
    """Marginal and under-30 standardized F_D by decade, for given weights."""
    out = {}
    merged = {b: m for m, members in UNDER_30.items() for b in members}
    std = sp.band.astype(object).map(merged)
    ref = pd.Series(weight).groupby(std.to_numpy()).sum()
    ref = ref / ref.sum()
    for decade in DECADES:
        d = (sp.decade == decade).to_numpy()
        f = cumulative_incidence(sp.duration[d], sp.ended[d], weight[d], GRID).F_D
        out.update({("marginal", decade, t): v for t, v in f.items()})
        total = 0
        for band, share in ref.items():
            s = d & (std == band).to_numpy()
            total = total + share * cumulative_incidence(
                sp.duration[s], sp.ended[s], weight[s], GRID).F_D
        out.update({("under 30", decade, t): v for t, v in total.items()})
    return pd.Series(out)


def jackknife(sp):
    """Delete-one-PSU jackknife standard errors (JKn)."""
    w = sp.weight.to_numpy(float)
    full = point(sp, w)
    strata = sp.cycle.astype(str) + ":" + sp.stratum.astype(str)
    psu = strata + ":" + sp.psu.astype(str)
    var = pd.Series(0.0, index=full.index)
    for h, rows in sp.groupby(strata).groups.items():
        units = psu[rows].unique()
        n_h = len(units)
        if n_h < 2:
            continue
        reps = []
        for c in units:
            w2 = w.copy()
            in_h = (strata == h).to_numpy()
            w2[in_h] *= n_h / (n_h - 1)
            w2[(psu == c).to_numpy()] = 0
            reps.append(point(sp, w2))
        reps = pd.concat(reps, axis=1)
        var += (n_h - 1) / n_h * ((reps.sub(reps.mean(axis=1), axis=0)) ** 2).sum(axis=1)
    return np.sqrt(var)


def resample(sp, rng):
    """PSUs drawn with replacement within strata, each copy a new PSU."""
    strata = sp.cycle.astype(str) + ":" + sp.stratum.astype(str)
    parts = []
    for h, g in sp.groupby(strata):
        units = g.psu.unique()
        for k, c in enumerate(rng.choice(units, len(units))):
            parts.append(g[g.psu == c].assign(psu=float(k + 1)))
    out = pd.concat(parts, ignore_index=True)
    out["caseid"] = np.arange(len(out))
    return out


def select(curves):
    keep = curves.index.get_level_values(0).isin(ESTIMATES)
    keep &= curves.index.get_level_values(1).isin(DECADES)
    return curves[keep]


def calibration(sp, n_resamples, n_imputations, rng):
    month = sp[~sp.coarse]
    target = select(incidence_curves(month, 1, rng, GRID, DECADES, "midpoint", CONF, STAGE4_EDGES)).fraction
    rows = []
    for _ in range(n_resamples):
        b = resample(month, rng)
        real = select(incidence_curves(b, 1, rng, GRID, DECADES, "midpoint", CONF, STAGE4_EDGES))
        real = real.reindex(target.index)
        imputed = incidence_curves(coarsen_spells(b), n_imputations, rng, GRID, DECADES,
                                   "joint", CONF, STAGE4_EDGES)
        imp = select(imputed).reindex(target.index)
        frame = pd.DataFrame({
            "real": real.fraction,
            "real covers": (real.low <= target) & (target <= real.high),
            "imputed": imp.fraction,
            "imputed covers": (imp.low <= target) & (target <= imp.high),
            "added var": imp.imputation_var,
        })
        rows.append(frame)
    all_ = pd.concat(rows, keys=range(n_resamples), names=["resample"])
    by = all_.groupby(level=[1, 2, 3])
    diff = all_.imputed - all_.real
    # Rubin's between-imputation variance, (1 + 1/M) B
    added = all_["added var"]
    out = pd.DataFrame({
        "mean diff": diff.groupby(level=[1, 2, 3]).mean() * 100,
        "sd diff": diff.groupby(level=[1, 2, 3]).std() * 100,
        "predicted sd": np.sqrt(added.groupby(level=[1, 2, 3]).mean()) * 100,
        "real covers": by["real covers"].mean(),
        "imputed covers": by["imputed covers"].mean(),
    })
    out["sd ratio"] = out["sd diff"] / out["predicted sd"]
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--sex", choices=list(SOURCES), nargs="*", default=list(SOURCES))
    parser.add_argument("--resamples", type=int, default=100)
    parser.add_argument("--imputations", type=int, default=10)
    parser.add_argument("--seed", type=int, default=17)
    parser.add_argument("--skip-jackknife", action="store_true")
    args = parser.parse_args()
    rng = np.random.default_rng(args.seed)

    for sex in args.sex:
        sp = spells(pd.read_parquet(interim(SOURCES[sex])))
        month = sp[~sp.coarse].reset_index(drop=True)
        print(f"\n=== {sex}: {len(month)} first marriages with month-level dates")
        if not args.skip_jackknife:
            start = time.time()
            lin = select(incidence_curves(month, 1, rng, GRID, DECADES, "midpoint", CONF, STAGE4_EDGES))
            jk = jackknife(month)
            table = pd.DataFrame({"estimate": lin.fraction * 100, "linearized se": lin.se * 100,
                                  "jackknife se": jk.reindex(lin.index) * 100})
            table["ratio"] = table["linearized se"] / table["jackknife se"]
            print(f"\njackknife ({time.time() - start:.0f}s), percentage points\n")
            print(table.round(3).to_string())
            print("\nratio: mean", round(table.ratio.mean(), 3), "range",
                  round(table.ratio.min(), 3), "-", round(table.ratio.max(), 3))
        start = time.time()
        cal = calibration(sp, args.resamples, args.imputations, rng)
        print(f"\ncalibration, {args.resamples} resamples x {args.imputations} imputations "
              f"({time.time() - start:.0f}s); differences in points, coverage of {CONF:.0%} "
              "intervals\n")
        print(cal.round(3).to_string())
        print("\nmean over cells:", cal[["mean diff", "sd ratio", "real covers",
                                         "imputed covers"]].mean().round(3).to_dict())


if __name__ == "__main__":
    main()
