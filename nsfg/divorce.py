"""First marriages as spells, for the divorce analysis (Task 25).

One row per ever-married respondent whose first marriage has a date: when it
began, how long it was followed, and how it ended. A marriage leaves the risk
set when it ends, by separation or divorce or by widowhood, or at the
interview.

The end date is MARDIS01: the husband's or wife's death, or the earlier of the
divorce and the date the couple stopped living together. It is in the extracts
from 2002 only, so women's 1982-1995 cycles are left out until pdt-nsfg
provides it there (pdt-nsfg #11).

From cycle 10 the marriage and its end are years. Here both are put at mid-year,
as `_dates_and_ages` does for the marriage, and a spell is cut at the
interview; that is good enough for the descriptive diagnostics of stage 2, and
stage 3 replaces it with joint draws of the dates.
"""

import numpy as np
import pandas as pd

from nsfg.marriage import RECONSTRUCTED, RELEASE_CYCLE

# the first cycle whose dates are years
COARSE = min(RELEASE_CYCLE[r] for r in RECONSTRUCTED)

# bands of age at first marriage
AGE_BANDS = [0, 20, 25, 30, np.inf]
AGE_LABELS = ["<20", "20-24", "25-29", "30+"]

# the oldest respondent the survey interviews: 44, then 49 from 2015-2017
AGE_LIMIT = {cycle: 44 if cycle < COARSE else 49 for cycle in RELEASE_CYCLE.values()}


def spells(df):
    """First-marriage spells from a MarriageNSFG frame (female or male).

    df: FemMarriageData or MaleMarriageData

    returns: DataFrame with, for each first marriage,
        cycle, finalwgt, stratum, psu
        married      marriage year (with a fraction where the month is known)
        decade       decade of marriage, 1960, 1970, ...
        agemarry, band   age at first marriage and its band
        followup     years from the marriage to the interview
        duration     years from the marriage to its end, or to the interview
        ended        0 intact at interview, 1 separation or divorce, 2 widowhood
        coarse       the dates are years
    """
    ever = df[df.evrmarry & df.cmmarrhx.notna() & (df.cycle >= 6)].copy()
    coarse = ever.cycle >= COARSE

    # the end of the marriage as a century month; mid-year where it's a year
    end = ever.mardis01.where(~coarse, (ever.mardis01 - 1900) * 12 + 6)
    start = ever.cmmarrhx
    followup = ((ever.cmintvw - start) / 12).clip(lower=0)
    duration = ((end.fillna(ever.cmintvw) - start) / 12).clip(lower=0)
    duration = np.minimum(duration, followup)

    # an end date without a type (men in 2002, pdt-nsfg #12) counts as a
    # separation or divorce: NCHS's own recode, MAREND1, types 2 of the 129 as widowed
    ended = np.select(
        [ever.marend01 == 3, ever.mardis01.notna()], [2, 1], default=0
    )

    out = pd.DataFrame(
        {
            "cycle": ever.cycle,
            "finalwgt": ever.finalwgt,
            "stratum": ever.stratum,
            "psu": ever.psu,
            "married": 1900 + (start - 1) / 12,
            "agemarry": ever.agemarry,
            "followup": followup,
            "duration": duration,
            "ended": ended,
            "coarse": coarse,
        }
    )
    out["decade"] = (out.married // 10 * 10).astype(int)
    out["band"] = pd.cut(out.agemarry, AGE_BANDS, right=False, labels=AGE_LABELS)
    # weights scaled to average 1 within each cycle, as nsfg.design pools them
    out["weight"] = out.finalwgt / out.groupby("cycle").finalwgt.transform("mean")
    return out.reset_index(drop=True)
