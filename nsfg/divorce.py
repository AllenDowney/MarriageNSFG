"""First marriages as spells, for the divorce analysis (Task 25).

One row per ever-married respondent whose first marriage has a date: when it
began, how long it was followed, and how it ended. A marriage leaves the risk
set when it ends, by separation or divorce or by widowhood, or at the
interview.

The end date is MARDIS01: the husband's or wife's death, or the earlier of the
divorce and the date the couple stopped living together. It is in the extracts
from 2002 only, so women's 1982-1995 cycles are left out until pdt-nsfg
provides it there (pdt-nsfg #11).

From cycle 10 the marriage and its end are years, and the birth date is known
only from the completed age at interview. `spells` keeps what was published
(`mar_year`, `end_year`, `ager`, the MAR1DISS `category`) and puts the dates at
mid-year, as the readers do for the marriage; `impute` draws them instead,
jointly (`nsfg.intervals.draw_marriage_dates`) or by the simpler methods the
coarsening experiment compares (`scripts/check_divorce_coarsening.py`).
`coarsen_spells` turns month-level spells into what cycle 10 would publish, for
that experiment.

`cumulative_incidence` is the weighted Aalen-Johansen point estimate; its
design-based variance is stage 4.
"""

import numpy as np
import pandas as pd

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
        mar_year, end_year, ager, category   as published (category: men's
                     MAR1DISS from 2015-2017, else NaN)
        decade       decade of marriage, 1960, 1970, ... (from the year, so
                     it doesn't move under imputation)
        agemarry, band   age at first marriage and its band
        followup     years from the marriage to the interview
        duration     years from the marriage to its end, or to the interview
        ended        0 intact at interview, 1 separation or divorce, 2 widowhood
        coarse       the dates are years
    """
    ever = df[df.evrmarry & df.cmmarrhx.notna() & (df.cycle >= 6)].copy()
    coarse = ever.cycle >= COARSE

    # an end date without a type (men in 2002, pdt-nsfg #12) counts as a
    # separation or divorce: NCHS's own recode, MAREND1, types 2 of the 129
    # as widowed
    ended = np.select([ever.marend01 == 3, ever.mardis01.notna()], [2, 1], default=0)
    category = ever.mar1diss.where(coarse & ever.mar1diss.between(1, 5))

    out = pd.DataFrame(
        {
            "cycle": ever.cycle,
            "finalwgt": ever.finalwgt,
            "stratum": ever.stratum,
            "psu": ever.psu,
            "interview": ever.cmintvw,
            "cmbirth": ever.cmbirth,
            "cmmarrhx": ever.cmmarrhx,
            "end_cm": ever.mardis01.where(~coarse, _mid_year(ever.mardis01)),
            "mar_year": ever.mardat01.where(coarse, 1900 + (ever.cmmarrhx - 1) // 12),
            "end_year": ever.mardis01.where(coarse, 1900 + (ever.mardis01 - 1) // 12),
            "ager": np.floor(ever.ager),
            "category": category,
            "ended": ended,
            "coarse": coarse,
        }
    )
    out["decade"] = (out.mar_year // 10 * 10).astype(int)
    # weights scaled to average 1 within each cycle, as nsfg.design pools them
    out["weight"] = out.finalwgt / out.groupby("cycle").finalwgt.transform("mean")
    return _derive(out).reset_index(drop=True)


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
