"""Tests for first-marriage spells (nsfg.divorce)."""

import numpy as np
import pandas as pd

from nsfg.divorce import spells


def frame(rows):
    base = dict(evrmarry=True, finalwgt=1.0, stratum=1.0, psu=1.0, agemarry=24.0,
                marend01=np.nan, mardis01=np.nan)
    return pd.DataFrame([base | r for r in rows])


def test_month_level_end_and_interview():
    sp = spells(frame([
        # divorced after 5 years
        dict(cycle=7, cmmarrhx=1200.0, cmintvw=1300.0, mardis01=1260.0, marend01=1.0),
        # intact, followed to the interview
        dict(cycle=7, cmmarrhx=1200.0, cmintvw=1300.0),
        # widowed
        dict(cycle=7, cmmarrhx=1200.0, cmintvw=1300.0, mardis01=1230.0, marend01=3.0),
    ]))
    assert sp.duration.tolist() == [5.0, 100 / 12, 2.5]
    assert sp.ended.tolist() == [1, 0, 2]
    assert (sp.followup == 100 / 12).all()


def test_year_level_dates_at_mid_year_and_cut_at_interview():
    # married and ended in 2016, interviewed in March 2016: mid-year would be
    # after the interview, so both are cut there
    march_2016 = (2016 - 1900) * 12 + 3
    sp = spells(frame([
        dict(cycle=10, cmmarrhx=(2010 - 1900) * 12 + 6, cmintvw=march_2016,
             mardis01=2016.0, marend01=2.0),
        dict(cycle=10, cmmarrhx=(2016 - 1900) * 12 + 6, cmintvw=march_2016),
    ]))
    assert sp.duration.iloc[0] == (march_2016 - ((2010 - 1900) * 12 + 6)) / 12
    assert sp.duration.iloc[1] == 0 and sp.followup.iloc[1] == 0
    assert sp.coarse.all()


def test_untyped_end_counts_as_dissolution_and_early_cycles_left_out():
    sp = spells(frame([
        dict(cycle=6, cmmarrhx=1100.0, cmintvw=1230.0, mardis01=1150.0),
        dict(cycle=5, cmmarrhx=1000.0, cmintvw=1150.0),
    ]))
    assert len(sp) == 1 and sp.ended.iloc[0] == 1


def test_bands_and_weights():
    sp = spells(frame([
        dict(cycle=7, cmmarrhx=1200.0, cmintvw=1300.0, agemarry=a, finalwgt=w)
        for a, w in [(19.9, 1.0), (20.0, 3.0), (29.99, 2.0), (30.0, 2.0)]
    ]))
    assert sp.band.astype(str).tolist() == ["<20", "20-24", "25-29", "30+"]
    assert sp.weight.mean() == 1.0
