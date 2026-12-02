#!/usr/bin/env python3
"""Selection by the survey's age limits, and support, for the divorce analysis
(Task 25, stage 2).

The NSFG interviews people up to 44 (49 from 2015-2017), so a marriage is
followed for t years only if the respondent married by 44 - t (or 49 - t).
These tables show how much that matters, from first marriages with an end date
(women and men from 2002; nsfg.divorce.spells):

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

from nsfg.divorce import AGE_LABELS, COARSE, impute, spells  # noqa: E402
from nsfg.paths import interim  # noqa: E402

SOURCES = {"female": "FemMarriageData.parquet", "male": "MaleMarriageData.parquet"}
DURATIONS = [0, 2, 5, 10, 15, 20, 25, 30]
SEGMENTS = [0, 2, 5, 10, 15, 20, 35]
DECADES = [1980, 1990, 2000, 2010, 2020]
MIN_AT_RISK, MIN_EFFECTIVE, MIN_PSUS = 50, 30, 10


def _effective(w):
    """Kish's effective sample size."""
    return w.sum() ** 2 / (w**2).sum() if len(w) else 0.0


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


def rates(sp):
    """Separations and divorces per 100 person-years, by band and duration,
    pooled over decades; widowhood and the interview censor."""
    rows = []
    for band, g in sp.groupby("band", observed=True):
        row = {"band": band}
        for lo, hi in zip(SEGMENTS[:-1], SEGMENTS[1:]):
            exposure = (g.duration.clip(upper=hi) - lo).clip(lower=0)
            event = (g.ended == 1) & (g.duration >= lo) & (g.duration < hi)
            years = (exposure * g.weight).sum()
            row[f"{lo}-{hi}"] = 100 * (event * g.weight).sum() / years if years else np.nan
        rows.append(row)
    return pd.DataFrame(rows).set_index("band")


def _cell(g, t):
    at = g[g.duration >= t]
    next_year = at[(at.ended == 1) & (at.duration < t + 1)]
    return {
        "at risk": len(at),
        "weighted": at.weight.sum(),
        "effective": _effective(at.weight),
        "events next year": len(next_year),
        "PSUs": at.groupby(["cycle", "stratum", "psu"]).ngroups,
        "cycles": at.cycle.nunique(),
        "limit 49": np.average(at.cycle >= COARSE, weights=at.weight) if len(at) else np.nan,
    }


def _supported(cell):
    return (
        cell["at risk"] >= MIN_AT_RISK
        and cell["effective"] >= MIN_EFFECTIVE
        and cell["PSUs"] >= MIN_PSUS
    )


def support(sp):
    """The support measures by decade of marriage and duration."""
    rows = []
    for decade, g in sp.groupby("decade"):
        for t in DURATIONS:
            rows.append({"decade": decade, "t": t} | _cell(g, t))
    return pd.DataFrame(rows).set_index(["decade", "t"])


def _survival(g, t):
    """Weighted actuarial probability of a first marriage lasting t years,
    any end counting, within g."""
    s = 1.0
    for k in range(t):
        at = g[g.duration >= k]
        year = at.duration < k + 1
        ended = (at.weight * (year & (at.ended > 0))).sum()
        censored = (at.weight * (year & (at.ended == 0))).sum()
        exposed = at.weight.sum() - censored / 2
        if exposed <= 0:
            return np.nan
        s *= 1 - ended / exposed
    return s


def selection(sp, min_band=20):
    """How far the age limits tilt the risk set, by decade and duration.

    observed   the bands' weighted shares among marriages at risk at t
    expected   the shares with no censoring: each band's share at the wedding
               times its own probability of lasting t years (within a band,
               censoring by the age limit is close to independent of the
               outcome)
    The hazard index weights the pooled band rates for the duration segment
    by each mix; their ratio is how much the marginal hazard at t is raised
    by the selection. Shown where every band with a share at the wedding of
    2% or more has at least `min_band` marriages at risk."""
    band_rates = rates(sp)
    rows = []
    for decade in DECADES:
        g = sp[sp.decade == decade]
        wedding = g.groupby("band", observed=False).weight.sum().reindex(AGE_LABELS)
        wedding = wedding / wedding.sum()
        present = [b for b in AGE_LABELS if wedding[b] >= 0.02]
        for t in DURATIONS[1:]:
            at = g[g.duration >= t]
            counts = at.band.value_counts().reindex(AGE_LABELS).fillna(0)
            if (counts[present] < min_band).any():
                break
            observed = at.groupby("band", observed=False).weight.sum().reindex(AGE_LABELS)
            observed = (observed / observed.sum()).fillna(0)
            surv = pd.Series({b: _survival(g[g.band == b], t) for b in present})
            expected = (wedding[present] * surv) / (wedding[present] * surv).sum()
            expected = expected.reindex(AGE_LABELS).fillna(0)
            segment = next(c for c in band_rates.columns if int(c.split("-")[1]) > t)
            h = band_rates[segment].reindex(AGE_LABELS).fillna(0)
            rows.append(
                {"decade": decade, "t": t}
                | {f"obs {b}": observed[b] for b in AGE_LABELS}
                | {f"exp {b}": expected[b] for b in AGE_LABELS}
                | {"hazard ratio": (observed * h).sum() / (expected * h).sum()}
            )
    return pd.DataFrame(rows).set_index(["decade", "t"])


# bands of age at marriage for standardization: the four of nsfg.divorce, and
# coarser ones for where a band runs out of support
SCHEMES = {
    "four bands": {b: [b] for b in AGE_LABELS},
    "three bands": {"<25": ["<20", "20-24"], "25-29": ["25-29"], "30+": ["30+"]},
    "under 30": {"<25": ["<20", "20-24"], "25-29": ["25-29"]},
}


def _longest(h):
    """The longest whole-year duration supported in h, None if not even 0."""
    t = -1
    while t < 40 and _supported(_cell(h, t + 1)):
        t += 1
    return t if t >= 0 else None


def reporting_range(sp):
    """The longest supported duration, in whole years, by decade: marginal,
    each band, and standardized under each scheme (every band supported)."""
    rows = []
    for decade in DECADES:
        g = sp[sp.decade == decade]
        row = {"decade": decade, "marginal": _longest(g)}
        row |= {b: _longest(g[g.band == b]) for b in AGE_LABELS}
        for name, scheme in SCHEMES.items():
            ranges = [_longest(g[g.band.isin(members)]) for members in scheme.values()]
            row[name] = None if None in ranges else min(ranges)
        rows.append(row)
    return pd.DataFrame(rows).set_index("decade")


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
        print(f"\n=== {sex}: {len(sp)} first marriages, cycles 6-13")
        show(f"{sex}: share followed at least t years", followup(sp))
        show(f"{sex}: bands among marriages at risk at t", composition(sp))
        show(f"{sex}: separations and divorces per 100 person-years", rates(sp), 1)
        show(f"{sex}: the risk set's tilt toward young marriages", selection(sp))
        show(f"{sex}: support", support(sp), 1)
        show(f"{sex}: longest supported duration, years", reporting_range(sp))


if __name__ == "__main__":
    main()
