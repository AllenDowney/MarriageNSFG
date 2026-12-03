#!/usr/bin/env python3
"""Selection by the survey's age limits, and support, for the divorce analysis
(Task 25, stage 2).

The NSFG interviews people up to 44 (49 from 2015-2017), so a marriage is
followed for t years only if the respondent married by 44 - t (or 49 - t).
These tables show how much that matters, from first marriages with an end date
(women from 1982, men from 2002; nsfg.divorce.spells):

    follow-up    share of each band of age at marriage followed at least t
                 years, by decade of marriage: the censoring, which depends
                 on age at marriage by design
    composition  the bands' shares among the marriages still at risk at t,
                 weighted, against their shares at the wedding
    rates        separations and divorces per 100 person-years, by band and
                 duration: whether the bands that survive to long durations
                 differ in risk
    tilt         the bands' mix at risk at t, observed and as it would be
                 without censoring, and the ratio of the hazards they imply
    support      for each decade of marriage and duration: marriages at risk,
                 unweighted and weighted, the effective size, dissolutions in
                 the next year, PSUs and cycles contributing, and the share
                 from cycles with the 49 limit
    range        the longest duration each estimate can be reported to, by
                 the rule below: marginal, by band, and standardized over
                 four bands, three (under 25, 25-29, 30+), or the two under 30

The reporting rule, fixed here before any curve is drawn: a cell (decade of
marriage, band or all, duration t) is supported if at least MIN_AT_RISK
marriages are at risk at t, with an effective size of at least MIN_EFFECTIVE,
from at least MIN_PSUS PSUs. A standardized curve is supported at t only
where every band is.

Counts and weighted shares only; nothing respondent-level is written.

    python scripts/divorce_support.py
    python scripts/divorce_support.py --sex female --markdown
    python scripts/divorce_support.py --impute joint   # dates drawn, not mid-year
"""

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nsfg.divorce import (  # noqa: E402
    AGE_LABELS,
    DECADES,
    DURATIONS,
    MIN_AT_RISK,
    _cell,
    impute,
    rates,
    reporting_range,
    selection,
    spells,
)
from nsfg.paths import interim  # noqa: E402

SOURCES = {"female": "FemMarriageData.parquet", "male": "MaleMarriageData.parquet"}


def followup(sp):
    """Share of each band's marriages followed at least t years, by decade."""
    rows = []
    for (decade, band), g in sp.groupby(["decade", "band"], observed=True):
        row = {"decade": decade, "band": band, "n": len(g)}
        for t in DURATIONS[1:]:
            row[t] = np.average(g.followup >= t, weights=g.weight)
        rows.append(row)
    return pd.DataFrame(rows).set_index(["decade", "band"])


def composition(sp):
    """Bands' weighted shares among marriages at risk at t, by decade."""
    rows = []
    for decade, g in sp.groupby("decade"):
        for t in DURATIONS:
            at = g[g.duration >= t]
            if len(at) < MIN_AT_RISK:
                continue
            share = at.groupby("band", observed=False).weight.sum() / at.weight.sum()
            rows.append(
                {"decade": decade, "t": t, "n": len(at)}
                | share.reindex(AGE_LABELS).fillna(0).to_dict()
                | {"mean age": np.average(at.agemarry, weights=at.weight)}
            )
    return pd.DataFrame(rows).set_index(["decade", "t"])


def support(sp):
    """The support measures by decade of marriage and duration."""
    rows = []
    for decade, g in sp.groupby("decade"):
        for t in DURATIONS:
            rows.append({"decade": decade, "t": t} | _cell(g, t))
    return pd.DataFrame(rows).set_index(["decade", "t"])


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--sex", choices=list(SOURCES), nargs="*", default=list(SOURCES))
    parser.add_argument("--markdown", action="store_true")
    parser.add_argument("--impute", choices=["joint", "triangular", "uniform"],
                        help="one imputation of the coarse dates instead of mid-year")
    parser.add_argument("--seed", type=int, default=17)
    args = parser.parse_args()

    def show(title, table, digits=2):
        table = table.round(digits).convert_dtypes().astype(object)
        table = table.where(table.notna(), "")
        print(f"\n{title}\n")
        print(table.to_markdown() if args.markdown else table.to_string())

    for sex in args.sex:
        sp = spells(pd.read_parquet(interim(SOURCES[sex])))
        if args.impute:
            sp = impute(sp, np.random.default_rng(args.seed), args.impute)
        cycles = f"cycles {sp.cycle.min()}-{sp.cycle.max()}"
        print(f"\n=== {sex}: {len(sp)} first marriages, {cycles}; left out: {sp.attrs.get('dropped')}")
        show(f"{sex}: share followed at least t years", followup(sp))
        show(f"{sex}: bands among marriages at risk at t", composition(sp))
        show(f"{sex}: separations and divorces per 100 person-years", rates(sp), 1)
        show(f"{sex}: the risk set's tilt toward young marriages", selection(sp))
        show(f"{sex}: support", support(sp), 1)
        show(f"{sex}: longest supported duration, years", reporting_range(sp))


if __name__ == "__main__":
    main()
