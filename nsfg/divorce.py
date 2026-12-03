"""First marriages as spells, for the divorce analysis (Task 25).

One row per ever-married respondent whose first marriage has a date: when it
began, how long it was followed, and how it ended. A marriage leaves the risk
set when it ends, by separation or divorce or by widowhood, or at the
interview.

The end date is NCHS's date for the end of the first marriage: the spouse's
death, or the earlier of the divorce and the date the couple stopped living
together. For women it is `cmmarend` (pdt-nsfg's first_marriage_end_date:
1982 and 1988 DISFIRST, then MARDIS01) through 2013-2015; for men, MARDIS01
from 2002; from 2015-2017, for both, MARDIS01's year. Women are taken from
1982, men from 2002.

Records that can't be placed are left out and counted (`spells(...).attrs`):
an end type with no end date (110 women, all in 1982), which can't be
censored at the interview because the marriage did end; and an end before the
wedding (4 women in 1995, where NCHS's own dates disagree).

From cycle 10 the marriage and its end are years, and the birth date is known
only from the completed age at interview. `spells` keeps what was published
(`mar_year`, `end_year`, `ager`, the MAR1DISS `category`) and puts the dates at
mid-year, as the readers do for the marriage; `impute` draws them instead,
jointly (`nsfg.intervals.draw_marriage_dates`) or by the simpler methods the
coarsening experiment compares (`scripts/check_divorce_coarsening.py`).
`coarsen_spells` turns month-level spells into what cycle 10 would publish, for
that experiment.

`cumulative_incidence` is the weighted Aalen-Johansen point estimate;
`incidence_curves` adds the design-based variance (`nsfg.design`) and combines
imputations by Rubin's rules (stage 4).
"""

import warnings

import numpy as np
import pandas as pd
from scipy.stats import t as student_t

from nsfg.intervals import _year_window, draw_marriage_dates, mar1diss_category
from nsfg.marriage import RECONSTRUCTED, RELEASE_CYCLE

# the first cycle whose dates are years
COARSE = min(RELEASE_CYCLE[r] for r in RECONSTRUCTED)

# bands of age at first marriage
AGE_BANDS = [0, 20, 25, 30, np.inf]
AGE_LABELS = ["<20", "20-24", "25-29", "30+"]

# the oldest respondent the survey interviews: 44, then 49 from 2015-2017
AGE_LIMIT = {cycle: 44 if cycle < COARSE else 49 for cycle in RELEASE_CYCLE.values()}

METHODS = ["midpoint", "uniform", "triangular", "joint"]

# standardization schemes (stage 2): merged bands and the bands they hold
SCHEMES = {
    "under 30": {"<25": ["<20", "20-24"], "25-29": ["25-29"]},
    "three bands": {"<25": ["<20", "20-24"], "25-29": ["25-29"], "30+": ["30+"]},
}


def _mid_year(year):
    return (year - 1900) * 12 + 6


def _derive(sp):
    """Duration, follow-up, age at marriage and band from the dates."""
    start = sp.cmmarrhx
    sp["followup"] = ((sp.interview - start) / 12).clip(lower=0)
    duration = ((sp.end_cm.fillna(sp.interview) - start) / 12).clip(lower=0)
    sp["duration"] = np.minimum(duration, sp.followup)
    sp["agemarry"] = (start - sp.cmbirth) / 12
    sp["band"] = pd.cut(sp.agemarry, AGE_BANDS, right=False, labels=AGE_LABELS)
    return sp


def spells(df):
    """First-marriage spells from a MarriageNSFG frame (female or male).

    df: FemMarriageData or MaleMarriageData

    returns: DataFrame with, for each first marriage,
        cycle, finalwgt, stratum, psu, weight (scaled to average 1 by cycle)
        interview, cmbirth, cmmarrhx, end_cm   century months; mid-year and
                     the readers' reconstructed birth date where coarse
        mar_year, end_year, ager, category   as published (category:
                     MAR1DISS from 2015-2017, else NaN)
        decade       decade of marriage, 1960, 1970, ... (from the year, so
                     it doesn't move under imputation)
        agemarry, band   age at first marriage and its band
        followup     years from the marriage to the interview
        duration     years from the marriage to its end, or to the interview
        ended        0 intact at interview, 1 separation or divorce, 2 widowhood
        coarse       the dates are years
    """
    ever = df[df.evrmarry & df.cmmarrhx.notna()].copy()
    coarse = ever.cycle >= COARSE
    # the end as a century month where the dates are months, else the year
    month_end = ever.cmmarend if "cmmarend" in ever else ever.mardis01
    year_end = ever.mardis01.where(coarse, 1900 + (month_end - 1) // 12)
    month_end = month_end.where(~coarse)

    typed = ever.marend01.isin([1, 2, 3])
    dated = year_end.notna()
    undated = typed & ~dated
    backwards = (month_end < ever.cmmarrhx) | (year_end < ever.mardat01.where(coarse))
    dropped = {"end type, no date": int(undated.sum()), "end before wedding": int(backwards.sum())}
    keep = ~undated & ~backwards
    ever, coarse, month_end, year_end = ever[keep], coarse[keep], month_end[keep], year_end[keep]

    # an end date without a type (2 men in 2002, 4 women in 1988) counts as a
    # separation or divorce, as almost all ends do
    ended = np.select([ever.marend01 == 3, year_end.notna()], [2, 1], default=0)
    category = ever.mar1diss.where(coarse & ever.mar1diss.between(1, 5))

    out = pd.DataFrame(
        {
            "caseid": ever.caseid,
            "cycle": ever.cycle,
            "finalwgt": ever.finalwgt,
            "stratum": ever.stratum,
            "psu": ever.psu,
            "interview": ever.cmintvw,
            "cmbirth": ever.cmbirth,
            "cmmarrhx": ever.cmmarrhx,
            "end_cm": month_end.where(~coarse, _mid_year(year_end)),
            "mar_year": ever.mardat01.where(coarse, 1900 + (ever.cmmarrhx - 1) // 12),
            "end_year": year_end,
            "ager": np.floor(ever.ager),
            "category": category,
            "ended": ended,
            "coarse": coarse,
        }
    )
    out["decade"] = (out.mar_year // 10 * 10).astype(int)
    # weights scaled to average 1 within each cycle, as nsfg.design pools them
    out["weight"] = out.finalwgt / out.groupby("cycle").finalwgt.transform("mean")
    out = _derive(out).reset_index(drop=True)
    out.attrs["dropped"] = dropped
    return out


def coarsen_spells(sp, categories=True):
    """Month-level spells as cycle 10 would publish them.

    The interview month stays; the marriage and its end become calendar years
    at mid-year, the birth date the readers' reconstruction from the completed
    age, and (with `categories`) the duration its MAR1DISS category, which
    NCHS publishes for women and men from 2015-2017. The true values are kept
    as true_duration, true_agemarry and true_band.

    sp: spells with month-level dates
    returns: a copy, with `coarse` True
    """
    out = sp[~sp.coarse].copy()
    for col in ["duration", "agemarry", "band"]:
        out["true_" + col] = out[col]
    out["ager"] = np.floor((out.interview - out.cmbirth) / 12)
    out["cmbirth"] = out.interview - out.ager * 12 - 6
    out["cmmarrhx"] = _mid_year(out.mar_year)
    out["end_cm"] = _mid_year(out.end_year)
    months = out.true_duration * 12
    out["category"] = mar1diss_category(months) if categories else np.nan
    out["coarse"] = True
    return _derive(out)


def impute(sp, rng, method="joint"):
    """One imputation of the coarse spells' dates; month-level rows unchanged.

    midpoint     mid-year dates, the readers' rule (deterministic)
    uniform      each quantity drawn on its own over its published interval:
                 the duration uniformly over the two years the marriage and
                 end years allow, the age at marriage over its two years
    triangular   the duration as the difference of a marriage and an end
                 drawn independently in their years, and the age at marriage
                 from another, independent marriage date (Task 24's method)
    joint        one draw of the dates under every constraint
                 (`draw_marriage_dates`)

    returns: a copy with cmbirth, cmmarrhx and end_cm (where a method draws
        dates) and duration, followup, agemarry and band redrawn, and `flagged`
        for rows whose published data contradict each other (joint only)
    """
    out = sp.copy()
    out["flagged"] = False
    if method == "midpoint":
        return out
    rows = out.coarse.to_numpy()
    s = out[rows]
    n = len(s)
    interview = s.interview.to_numpy(float)
    ended = s.end_year.notna().to_numpy()

    if method == "joint":
        birth, marriage, end, flagged = draw_marriage_dates(
            interview, s.ager, s.mar_year, s.end_year, s.category, rng
        )
        # continuous months since 1900, where century month c covers
        # [c - 1, c); a month-level date c stands for its month, so the draws
        # are centred on it (+ 0.5) to be comparable with month-level rows
        out.loc[rows, "cmbirth"] = birth + 0.5
        out.loc[rows, "cmmarrhx"] = marriage + 0.5
        out.loc[rows, "end_cm"] = end + 0.5
        out.loc[rows, "flagged"] = flagged
        return _derive(out)

    mlo, mhi = _year_window(s.mar_year.to_numpy(float), interview)
    blo = interview - (s.ager.to_numpy(float) + 1) * 12
    marriage = mlo + rng.random(n) * (mhi - mlo) + 0.5  # centred, as for joint
    if method == "triangular":
        elo, ehi = _year_window(s.end_year.to_numpy(float), interview)
        end = elo + rng.random(n) * (ehi - elo) + 0.5
        months = np.where(ended, end - marriage, interview - marriage)
        age_marriage = mlo + rng.random(n) * (mhi - mlo)
        age = age_marriage - (blo + 12 * rng.random(n))
    elif method == "uniform":
        gap = 12 * (s.end_year.to_numpy(float) - s.mar_year.to_numpy(float))
        lo = np.maximum(gap - 12, 0)
        hi = np.minimum(gap + 12, interview - mlo)
        drawn = lo + rng.random(n) * np.clip(hi - lo, 0, None)
        months = np.where(ended, drawn, interview - marriage)
        age = (mlo - (blo + 12)) + rng.random(n) * ((mhi - mlo) + 12)
    else:
        raise ValueError(f"unknown method {method}")

    followup = np.clip((interview - marriage) / 12, 0, None)
    out.loc[rows, "followup"] = followup
    out.loc[rows, "duration"] = np.minimum(np.clip(months / 12, 0, None), followup)
    out.loc[rows, "agemarry"] = age / 12
    out["band"] = pd.cut(out.agemarry, AGE_BANDS, right=False, labels=AGE_LABELS)
    return out


def cumulative_incidence(duration, ended, weight, grid):
    """Weighted Aalen-Johansen estimate, at each duration in `grid`, of the
    probabilities that a first marriage has ended in separation or divorce
    (F_D), in widowhood (F_W), or is intact (S). Ties: ends at a time come
    before censoring at that time.

    duration: years to the end or the interview
    ended: 0 censored, 1 separation or divorce, 2 widowhood
    weight: survey weights

    returns: DataFrame indexed by grid with columns F_D, F_W, S
    """
    duration = np.asarray(duration, float)
    ended = np.asarray(ended)
    weight = np.asarray(weight, float)
    times, inverse = np.unique(duration, return_inverse=True)
    k = len(times)
    total = np.bincount(inverse, weights=weight, minlength=k)
    d1 = np.bincount(inverse, weights=weight * (ended == 1), minlength=k)
    d2 = np.bincount(inverse, weights=weight * (ended == 2), minlength=k)
    at_risk = total[::-1].cumsum()[::-1]
    with np.errstate(invalid="ignore", divide="ignore"):
        h1 = np.where(at_risk > 0, d1 / at_risk, 0)
        h2 = np.where(at_risk > 0, d2 / at_risk, 0)
    surv = np.cumprod(1 - h1 - h2)
    before = np.concatenate([[1.0], surv[:-1]])
    F_D = np.cumsum(before * h1)
    F_W = np.cumsum(before * h2)
    idx = np.searchsorted(times, np.asarray(grid, float), side="right") - 1
    pick = lambda a, first: np.where(idx >= 0, a[np.clip(idx, 0, None)], first)
    return pd.DataFrame(
        {"F_D": pick(F_D, 0.0), "F_W": pick(F_W, 0.0), "S": pick(surv, 1.0)},
        index=pd.Index(grid, name="t"),
    )


def _estimates(sp, grid, decades, conf):
    """Every estimate for one set of spells, with its design-based se.

    returns: DataFrame indexed by (estimate, decade, t): fraction, se, at_risk
    """
    from nsfg.design import Design

    design = Design(sp.reset_index(drop=True))
    df = design.df
    mask = df.decade.isin(decades).to_numpy()
    frames = {}
    frames["marginal"] = design.cumulative_incidence(
        "duration", "ended", grid, by="decade", conf=conf, mask=mask, min_at_risk=1
    )
    df["_dissolved"] = df.ended == 1
    km = design.km("duration", "_dissolved", grid, by="decade", conf=conf, mask=mask, min_at_risk=1)
    frames["1 - KM, widowhood censored"] = km
    for band in AGE_LABELS:
        frames[f"band {band}"] = design.cumulative_incidence(
            "duration", "ended", grid, by="decade", conf=conf,
            mask=mask & (df.band == band).to_numpy(), min_at_risk=1,
        )
    for name, scheme in SCHEMES.items():
        merged = {b: m for m, members in scheme.items() for b in members}
        df["_std"] = df.band.astype(object).map(merged)
        counts = df[df._std.notna()].groupby("_std").weight.sum()
        reference = (counts / counts.sum()).to_dict()
        frames[name] = design.standardized_incidence(
            "duration", "ended", grid, "_std", reference, by="decade", conf=conf,
            mask=mask, min_at_risk=1,
        )
    out = pd.concat(frames, names=["estimate"])[["fraction", "se", "at_risk"]]
    return out


def incidence_curves(sp, n_imputations=20, rng=None, grid=None, decades=None,
                     method="joint", conf=0.90):
    """Cumulative incidence of separation or divorce by decade of marriage,
    with design-based intervals that carry the uncertainty in coarse dates.

    Each imputation draws the coarse dates (`impute`) and computes, with
    `nsfg.design`: the marginal Aalen-Johansen estimate; one minus Kaplan-Meier
    with widowhood censored, for comparison; the estimate within each band of
    age at marriage; and the standardized estimates of SCHEMES, with the
    pooled distribution of their bands as reference. The draws are combined
    by Rubin's rules, as in `nsfg.intervals.design_curves`.

    sp: spells
    returns: DataFrame indexed by (estimate, decade, t): fraction, se, low,
        high, at_risk (fewest at risk over the draws), dof, and
        imputation_var, the part of se**2 from the draws ((1 + 1/M) B)
    """
    from nsfg.design import Design

    rng = np.random.default_rng() if rng is None else rng
    grid = np.arange(0, 31) if grid is None else np.asarray(grid, float)
    decades = sorted(sp.decade.unique()) if decades is None else decades
    draws = 1 if method == "midpoint" else n_imputations
    results = [_estimates(impute(sp, rng, method), grid, decades, conf) for _ in range(draws)]
    index = results[0].index
    for r in results[1:]:
        index = index.union(r.index)
    F = np.array([r.reindex(index).fraction for r in results])
    V = np.array([r.reindex(index).se ** 2 for r in results])
    n = np.array([r.reindex(index).at_risk for r in results])
    M = len(results)
    dof = Design(sp.reset_index(drop=True)).dof
    with np.errstate(invalid="ignore", divide="ignore"), warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        Q = np.nanmean(F, axis=0)
        U = np.nanmean(V, axis=0)
        B = np.nanvar(F, axis=0, ddof=1) if M > 1 else np.zeros_like(Q)
        T = U + (1 + 1 / M) * B
        r = (1 + 1 / M) * B / U
        nu = np.where(r > 0, (M - 1) * (1 + 1 / r) ** 2, np.inf)
        nu = np.minimum(nu, dof)
    q = student_t.ppf(1 - (1 - conf) / 2, nu)
    se = np.sqrt(T)
    return pd.DataFrame(
        {
            "fraction": Q,
            "se": se,
            "low": np.clip(Q - q * se, 0, 1),
            "high": np.clip(Q + q * se, 0, 1),
            "at_risk": np.nanmin(np.where(np.isnan(F), np.nan, n), axis=0),
            "dof": nu,
            "imputation_var": (1 + 1 / M) * B,
        },
        index=index,
    )
