#!/usr/bin/env python3
"""Secondary analyses of separation and divorce (Task 25, stage 6).

Each table gives the percent of first marriages ended by a duration, with its
design-based standard error, over imputations of the coarse dates (joint
draw) where the cycles have them. Cells with fewer than 50 marriages at risk
are left blank; this is a simpler rule than the published estimates' (stage
5), for checks rather than results.

    legal         legal divorce, cycles with a divorce date (to 2013-2015),
                  against separation or divorce on the same cycles
    birth         by decade of birth instead of decade of marriage
    pooling       each survey cycle on its own, against all pooled
    halves        each half of a decade of marriage
    reference     the under-30 standardized estimate with other reference
                  mixes of age at marriage
    2017          the 2017 analysis's choices with the new estimator, then
                  one change at a time to the current analysis

    python scripts/divorce_secondary.py
    python scripts/divorce_secondary.py --sex female --only legal 2017
"""

import argparse
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nsfg.design import Design  # noqa: E402
from nsfg.divorce import UNDER_30_EDGES, over_imputations, spells, std_band  # noqa: E402
from nsfg.paths import interim  # noqa: E402

SOURCES = {"female": "FemMarriageData.parquet", "male": "MaleMarriageData.parquet"}
DIVORCE_DATE = {"female": "cmdivorcx", "male": "cmdivw"}
MIN_AT_RISK = 50
ANALYSES = ["legal", "birth", "pooling", "same cycles", "halves", "reference", "2017"]


def estimate(sp, by, grid, kind="aj", event="ended", reference=None, edges=None):
    """One imputation's estimate by `by` at `grid`.

    kind: "aj" (Aalen-Johansen, cause 1 of `event`), "km" (one minus
        Kaplan-Meier of event == 1, everything else censored), or "under 30"
        (standardized over the under-30 bands `edges`, UNDER_30_EDGES of the
        sex, with `reference`, or the pooled mix of the spells given)
    event: column coded 0 censored, 1 the event, 2 competing
    returns: DataFrame indexed by (by, t): fraction, se, at_risk
    """
    design = Design(sp.reset_index(drop=True))
    df = design.df
    mask = df[by].notna().to_numpy()
    if kind == "aj":
        out = design.cumulative_incidence("duration", event, grid, by=by, mask=mask,
                                          min_at_risk=1)
    elif kind == "km":
        df["_event"] = df[event] == 1
        out = design.km("duration", "_event", grid, by=by, mask=mask, min_at_risk=1)
    else:
        df["_std"] = std_band(df.agemarry, edges)
        if reference is None:
            counts = df[df._std.notna()].groupby("_std").weight.sum()
            reference = (counts / counts.sum()).to_dict()
        out = design.standardized_incidence("duration", event, grid, "_std", reference,
                                            by=by, mask=mask, min_at_risk=1)
    return out[["fraction", "se", "at_risk"]]


def run(sp, by, grid, n, rng, **options):
    return over_imputations(sp, lambda im: estimate(im, by, grid, **options), n, rng)


def cells(curves, label):
    """Percent and se as 'p (se)', blank where too few are at risk."""
    text = ((100 * curves.fraction).round(1).astype(str) + " ("
            + (100 * curves.se).round(1).astype(str) + ")")
    text[curves.at_risk < MIN_AT_RISK] = ""
    return text.rename(label)


def show(title, table):
    print(f"\n{title}\n")
    print(table.sort_index().fillna("").to_string())


def legal(df, sp, sex, n, rng):
    """Legal divorce as the event: divorced at the divorce date, widowed at
    the end date (competing), separated still married (censored at the
    interview). Only the cycles with month-level dates have a divorce date
    (to 2013-2015), so separation or divorce is estimated on the same cycles.

    Not every divorced respondent has a divorce date (women in 1995, 59%;
    2002, 79%; men 83-88%). Dropping them would bias the estimate down, so a
    missing date is drawn, on each imputation, as the end of the marriage in
    practice plus a lag sampled from the observed lags (divorce date minus
    end date) of the same sex, and cut at the interview."""
    u30 = {"kind": "under 30", "edges": UNDER_30_EDGES[sex]}
    month = sp[~sp.coarse].copy()
    dates = df[["caseid", "cycle", DIVORCE_DATE[sex]]].rename(
        columns={DIVORCE_DATE[sex]: "divorce_cm"})
    month = month.merge(dates, on=["caseid", "cycle"], how="left")
    divorced = (month.how == 1).to_numpy()
    month.loc[month.divorce_cm < month.cmmarrhx, "divorce_cm"] = np.nan
    has = divorced & month.divorce_cm.notna().to_numpy()
    lags = (month.divorce_cm - month.end_cm)[has].clip(lower=0).to_numpy()
    missing = divorced & ~has
    coverage = month[divorced].groupby("cycle").divorce_cm.apply(lambda c: c.notna().mean())
    print(f"  legal: {int(missing.sum())} divorced with no divorce date, drawn from "
          f"{len(lags)} observed lags (median {np.median(lags):.0f} months); "
          f"coverage by cycle {coverage.round(2).to_dict()}")
    draw_rng = np.random.default_rng(rng.integers(1 << 32))

    def with_divorce_dates(spells_):
        out = spells_.copy()
        drawn = out.end_cm.to_numpy() + draw_rng.choice(lags, len(out))
        date = np.where(missing, np.minimum(drawn, out.interview), out.divorce_cm)
        out["legal"] = np.select([divorced, out.how == 3], [1, 2], 0)
        out["duration"] = np.where(divorced, (date - out.cmmarrhx) / 12, out.duration)
        sep = (out.how == 2).to_numpy()
        out.loc[sep, "duration"] = out.followup[sep]
        return out

    grid = [5, 10, 15]

    def legal_estimate(**options):
        return over_imputations(
            month, lambda im: estimate(with_divorce_dates(im), "decade", grid, event="legal",
                                       **options), n, rng)

    out = pd.concat([
        cells(run(month, "decade", grid, 1, rng), "separation or divorce"),
        cells(legal_estimate(), "legal divorce"),
        cells(run(month, "decade", grid, 1, rng, **u30), "sep/div, under 30"),
        cells(legal_estimate(**u30), "legal, under 30"),
    ], axis=1)
    show(f"{sex}: legal divorce against separation or divorce, cycles to 2013-2015, "
         "percent (se)", out)


def birth(df, sp, sex, n, rng):
    u30 = {"kind": "under 30", "edges": UNDER_30_EDGES[sex]}
    grid = [2, 5, 10, 15]
    out = pd.concat([
        cells(run(sp, "birth_decade", grid, n, rng), "all"),
        cells(run(sp, "birth_decade", grid, n, rng, **u30), "under 30"),
    ], axis=1)
    show(f"{sex}: by decade of birth, percent (se)", out)


def pooling(df, sp, sex, n, rng):
    """Each survey cycle on its own, against all pooled. Each cycle sees a
    decade's marriages through a different range of ages at marriage (the
    age limit), so the comparison is standardized over the under-30 bands,
    with the pooled mix of the decades shown as reference for all."""
    u30 = {"kind": "under 30", "edges": UNDER_30_EDGES[sex]}
    grid = [5, 10]
    sp = sp[sp.decade.between(1970, 2000)].copy()
    std = std_band(sp.agemarry, u30["edges"])
    counts = sp.assign(std=std).dropna(subset=["std"]).groupby("std").weight.sum()
    ref = (counts / counts.sum()).to_dict()
    sp["decade_cycle"] = sp.decade.astype(int).astype(str) + " / " + sp.cycle.astype(str)
    each = run(sp, "decade_cycle", grid, n, rng, **u30, reference=ref)
    pooled = run(sp, "decade", grid, n, rng, **u30, reference=ref)
    table = cells(each, "estimate").reset_index()
    table[["decade", "cycle"]] = table.decade_cycle.str.split(" / ", expand=True)
    table["cycle"] = table.cycle.astype(int)
    table = table.pivot(index=["decade", "t"], columns="cycle", values="estimate")
    table.columns = [f"cycle {c}" for c in table.columns]
    pooled = cells(pooled, "pooled")
    pooled.index = pooled.index.set_levels(pooled.index.levels[0].astype(int).astype(str),
                                           level=0)
    show(f"{sex}: each survey cycle alone, standardized under 30, percent (se)",
         table.join(pooled))

    # do the cycles agree within sampling error? Cochran's Q against the
    # inverse-variance mean of the cycles' estimates, cells with enough at risk
    from scipy.stats import chi2

    e = each[each.at_risk >= MIN_AT_RISK].reset_index()
    e["decade"] = e.decade_cycle.str.split(" / ").str[0]
    rows = []
    for (decade, t), g in e.groupby(["decade", "t"]):
        if len(g) < 2:
            continue
        w = 1 / g.se**2
        mean = (w * g.fraction).sum() / w.sum()
        q = (w * (g.fraction - mean) ** 2).sum()
        k = len(g)
        rows.append({"decade": decade, "t": t, "cycles": k, "Q": round(q, 1),
                     "p": round(chi2.sf(q, k - 1), 4),
                     "sd between cycles": round(100 * g.fraction.std(), 1),
                     "typical se": round(100 * np.sqrt((g.se**2).mean()), 1)})
    show(f"{sex}: heterogeneity between cycles (Cochran's Q)",
         pd.DataFrame(rows).set_index(["decade", "t"]))


def same_cycles(df, sp, sex, n, rng):
    """The 2000s and 2010s marriages compared within the same cycles, since
    the 2010s are followed to 10 years only in the 2022-2025 cycles.
    Standardized under 30 with the pooled mix of all the spells, as in the
    main estimates."""
    u30 = {"kind": "under 30", "edges": UNDER_30_EDGES[sex]}
    std = std_band(sp.agemarry, u30["edges"])
    counts = sp.assign(std=std).dropna(subset=["std"]).groupby("std").weight.sum()
    ref = (counts / counts.sum()).to_dict()
    groups = {"2015-2019": [10, 11], "2022-2025": [12, 13], "all cycles": sorted(sp.cycle.unique())}
    out = pd.concat([
        cells(run(sp[sp.cycle.isin(cycles) & sp.decade.isin([2000, 2010])], "decade", [5, 10],
                  n, rng, **u30, reference=ref), label)
        for label, cycles in groups.items()], axis=1)
    show(f"{sex}: 2000s against 2010s within the same cycles, standardized under 30, "
         "percent (se)", out)


def halves(df, sp, sex, n, rng):
    u30 = {"kind": "under 30", "edges": UNDER_30_EDGES[sex]}
    grid = [2, 5, 10]
    sp = sp.copy()
    sp["half"] = (sp.mar_year // 5 * 5).astype(int)
    out = pd.concat([
        cells(run(sp, "half", grid, n, rng), "all"),
        cells(run(sp, "half", grid, n, rng, **u30), "under 30"),
    ], axis=1)
    show(f"{sex}: by half-decade of marriage, percent (se)", out)


def reference(df, sp, sex, n, rng):
    """The under-30 standardized estimate at 10 years with other reference
    mixes: each decade's own, the youngest and oldest decade's, and even."""
    u30 = {"kind": "under 30", "edges": UNDER_30_EDGES[sex]}
    grid = [10]
    std = std_band(sp.agemarry, u30["edges"])
    mix = sp.assign(std=std).dropna(subset=["std"]).groupby(["decade", "std"]).weight.sum()
    mix = (mix / mix.groupby(level=0).transform("sum")).unstack()
    decades = [d for d in mix.index if mix.loc[d].notna().all()]
    first, last = decades[0], decades[-2]  # the last full decade
    refs = {"pooled": None,
            f"{first}s mix": mix.loc[first].to_dict(),
            f"{last}s mix": mix.loc[last].to_dict(),
            "even": {b: 1 / mix.shape[1] for b in mix.columns}}
    out = pd.concat(
        [cells(run(sp, "decade", grid, n, rng, **u30, reference=r), name)
         for name, r in refs.items()], axis=1)
    youngest = std_band(pd.Series([0.0]), u30["edges"])[0]
    show(f"{sex}: under-30 standardized at 10 years, by reference mix, percent (se); "
         f"share {youngest}: {first}s {mix.loc[first, youngest]:.2f}, "
         f"{last}s {mix.loc[last, youngest]:.2f}", out)


def comparison_2017(df, sp, sex, n, rng):
    """The 2017 analysis's choices with the design-based estimator, then one
    change at a time. 2017: women from 2002 to 2015-2017, men from 2006-2010
    to 2013-2015; decades of birth; legal divorce as the event, with the
    duration to the end of the marriage in practice (MAR1DISS), so a
    separation or widowhood was censored at its date; one minus Kaplan-Meier."""
    u30 = {"kind": "under 30", "edges": UNDER_30_EDGES[sex]}
    grid = [5, 10, 15]
    cycles_2017 = range(6, 11) if sex == "female" else range(7, 10)
    sp = sp.copy()
    sp["divorce_2017"] = np.where((sp.ended == 1) & (sp.how == 1), 1, 0)
    old = sp[sp.cycle.isin(cycles_2017)]
    steps = [
        ("0: 2017 choices", run(old, "birth_decade", grid, n, rng, kind="km",
                                event="divorce_2017")),
        ("1: + separation", run(old, "birth_decade", grid, n, rng, kind="km")),
        ("2: + widowhood competing", run(old, "birth_decade", grid, n, rng)),
        ("3: + all cycles", run(sp, "birth_decade", grid, n, rng)),
    ]
    show(f"{sex}: from the 2017 choices to the current analysis, by decade of birth, "
         "percent (se)", pd.concat([cells(c, name) for name, c in steps], axis=1))
    steps = [
        ("4: by decade of marriage", run(sp, "decade", grid, n, rng)),
        ("5: + standardized under 30", run(sp, "decade", grid, n, rng, **u30)),
    ]
    show(f"{sex}: then by decade of marriage, percent (se)",
         pd.concat([cells(c, name) for name, c in steps], axis=1))


FUNCTIONS = {"legal": legal, "birth": birth, "pooling": pooling, "same cycles": same_cycles,
             "halves": halves,
             "reference": reference, "2017": comparison_2017}


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--sex", choices=list(SOURCES), nargs="*", default=list(SOURCES))
    parser.add_argument("--only", choices=ANALYSES, nargs="*", default=ANALYSES)
    parser.add_argument("--imputations", type=int, default=20)
    parser.add_argument("--seed", type=int, default=17)
    args = parser.parse_args()
    for sex in args.sex:
        df = pd.read_parquet(interim(SOURCES[sex]))
        sp = spells(df)
        print(f"\n=== {sex}: {len(sp)} first marriages, cycles {sp.cycle.min()}-{sp.cycle.max()}")
        for name in args.only:
            start = time.time()
            FUNCTIONS[name](df, sp, sex, args.imputations, np.random.default_rng(args.seed))
            print(f"  ({name}: {time.time() - start:.0f}s)")


if __name__ == "__main__":
    main()
