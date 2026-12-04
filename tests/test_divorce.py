"""Tests for first-marriage spells, the joint date draw and the cumulative
incidence estimate (nsfg.divorce, nsfg.intervals)."""

import numpy as np
import pandas as pd
import pytest

from nsfg.divorce import (
    coarsen_spells,
    cumulative_incidence,
    impute,
    incidence_curves,
    schemes,
    spells,
    std_band,
)
from nsfg.intervals import draw_marriage_dates, mar1diss_category


def frame(rows):
    base = dict(evrmarry=True, finalwgt=1.0, stratum=1.0, psu=1.0, cmbirth=900.0,
                marend01=np.nan, mardis01=np.nan, mar1diss=np.nan, mardat01=np.nan)
    out = pd.DataFrame([base | r for r in rows])
    out["caseid"] = np.arange(len(out))
    out["ager"] = np.floor((out.cmintvw - out.cmbirth) / 12)
    return out


def cm(year, month):
    return (year - 1900) * 12 + month


class TestSpells:
    def test_month_level_end_and_interview(self):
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
        assert (sp.agemarry == 25).all() and (sp.band == "25-29").all()

    def test_year_level_at_mid_year_and_cut_at_interview(self):
        # married and ended in 2016, interviewed in March 2016: mid-year would
        # be after the interview, so both are cut there
        march = cm(2016, 3)
        sp = spells(frame([
            dict(cycle=10, cmmarrhx=cm(2010, 6), mardat01=2010.0, cmintvw=march,
                 mardis01=2016.0, marend01=2.0, mar1diss=5.0),
            dict(cycle=10, cmmarrhx=cm(2016, 6), mardat01=2016.0, cmintvw=march),
        ]))
        assert sp.duration.iloc[0] == (march - cm(2010, 6)) / 12
        assert sp.duration.iloc[1] == 0 and sp.followup.iloc[1] == 0
        assert sp.coarse.all() and sp.category.iloc[0] == 5 and np.isnan(sp.category.iloc[1])
        assert sp.end_year.iloc[0] == 2016 and sp.mar_year.iloc[1] == 2016

    def test_end_dates_and_records_left_out(self):
        sp = spells(frame([
            # 2002: an end date without a type counts as separation or divorce
            dict(cycle=6, cmmarrhx=1100.0, cmintvw=1230.0, mardis01=1150.0, cmmarend=1150.0),
            # 1982: the end comes from cmmarend
            dict(cycle=3, cmmarrhx=900.0, cmintvw=992.0, cmmarend=960.0, marend01=3.0),
            # an end type with no date: left out
            dict(cycle=3, cmmarrhx=900.0, cmintvw=992.0, marend01=1.0),
            # an end before the wedding: left out
            dict(cycle=5, cmmarrhx=1000.0, cmintvw=1150.0, cmmarend=990.0, marend01=2.0),
        ]))
        assert sp.cycle.tolist() == [6, 3]
        assert sp.ended.tolist() == [1, 2] and sp.duration.tolist()[1] == 5.0
        assert sp.attrs["dropped"] == {"end type, no date": 1, "end before wedding": 1}

    def test_weights_scaled_by_cycle(self):
        sp = spells(frame([
            dict(cycle=7, cmmarrhx=1200.0, cmintvw=1300.0, finalwgt=w) for w in [1.0, 3.0]
        ]))
        assert sp.weight.tolist() == [0.5, 1.5]


class TestDrawMarriageDates:
    """The plan's cases for the joint draw (planning/divorce_update.md)."""

    def draw(self, n=20000, interview=cm(2017, 6), ager=30, mar_year=2010.0,
             end_year=np.nan, category=np.nan, seed=1):
        full = lambda v: np.full(n, v, dtype=float)
        return draw_marriage_dates(full(interview), full(ager), full(mar_year),
                                   full(end_year), full(category),
                                   np.random.default_rng(seed))

    def test_same_year_end_never_precedes_marriage(self):
        birth, marriage, end, flagged = self.draw(mar_year=2012.0, end_year=2012.0)
        months = end - marriage
        assert (months >= 0).all() and not flagged.any()
        # one-sided triangle on [0, 12]: mean 4, not the two-sided triangle's 0
        assert months.mean() == pytest.approx(4, abs=0.1)
        assert (months <= 12).all()

    def test_end_in_interview_year_no_later_than_interview(self):
        interview = cm(2016, 3)
        _, marriage, end, _ = self.draw(interview=interview, end_year=2016.0)
        assert (end <= interview).all() and (end >= (2016 - 1900) * 12).all()

    def test_marriage_in_interview_year_no_later_than_interview(self):
        interview = cm(2016, 3)
        _, marriage, _, _ = self.draw(interview=interview, mar_year=2016.0)
        assert (marriage <= interview).all()

    def test_category_respected(self):
        # married 2010, ended 2012: 12 to 36 months apart; category 2 is 13-24
        _, marriage, end, flagged = self.draw(end_year=2012.0, category=2.0)
        assert (mar1diss_category(end - marriage) == 2).all() and not flagged.any()

    def test_category_for_an_intact_marriage_uses_the_interview(self):
        interview = cm(2012, 6)
        _, marriage, _, _ = self.draw(interview=interview, mar_year=2010.0, category=3.0)
        assert (mar1diss_category(interview - marriage) == 3).all()

    def test_conflicting_category_flagged_not_clipped(self):
        # ended five years after the marriage year, but category 1 (0-12 months)
        _, marriage, end, flagged = self.draw(n=50, end_year=2015.0, category=1.0)
        assert flagged.all() and (end >= marriage).all()

    def test_birth_within_the_completed_age_and_band_varies(self):
        interview = cm(2017, 6)
        birth, marriage, _, _ = self.draw(interview=interview, ager=34, mar_year=2012.0)
        assert ((interview - birth) / 12 >= 34).all() and ((interview - birth) / 12 < 35).all()
        # age at marriage triangular on 28.5 to 30.5, so P(30 or over) = 0.125:
        # the band varies with the draw
        age = (marriage - birth) / 12
        assert (age >= 30).mean() == pytest.approx(0.125, abs=0.01)


class TestCoarsenAndImpute:
    def month_spells(self, n=400, seed=3):
        rng = np.random.default_rng(seed)
        married = cm(2000, 1) + rng.integers(0, 120, n).astype(float)
        interview = married + rng.integers(0, 120, n)
        end = married + rng.integers(0, 60, n)
        ended = end <= interview
        return spells(frame([
            dict(cycle=8, cmmarrhx=m, cmintvw=i, cmbirth=m - 300 - k,
                 mardis01=e if x else np.nan, marend01=1.0 if x else np.nan)
            for m, i, e, x, k in zip(married, interview, end, ended, rng.integers(0, 60, n))
        ]))

    def test_coarsen_keeps_truth_and_publishes_years(self):
        sp = self.month_spells()
        co = coarsen_spells(sp)
        assert co.coarse.all()
        assert (co.true_duration == sp.duration).all()
        assert (co.cmmarrhx == (co.mar_year - 1900) * 12 + 6).all()
        assert (co.category == mar1diss_category(sp.duration * 12)).all()

    @pytest.mark.parametrize("method", ["midpoint", "uniform", "triangular", "joint"])
    def test_imputed_spells_are_feasible(self, method):
        co = coarsen_spells(self.month_spells())
        im = impute(co, np.random.default_rng(0), method)
        assert (im.duration >= 0).all() and (im.duration <= im.followup + 1e-9).all()
        assert im.band.notna().all()

    def test_joint_respects_published_years_and_category(self):
        co = coarsen_spells(self.month_spells())
        im = impute(co, np.random.default_rng(0), "joint")
        assert not im.flagged.any()
        year = lambda c: 1900 + np.floor((c - 0.5) / 12)
        assert (year(im.cmmarrhx) == im.mar_year).all()
        ended = im.end_year.notna()
        assert (year(im.end_cm[ended]) == im.end_year[ended]).all()
        # derived quantities agree with the drawn dates
        assert np.allclose(im.agemarry, (im.cmmarrhx - im.cmbirth) / 12)


class TestCumulativeIncidence:
    def test_constant_hazards(self):
        rng = np.random.default_rng(7)
        n, lam_d, lam_w = 200_000, 0.04, 0.01
        t_d, t_w = rng.exponential(1 / lam_d, n), rng.exponential(1 / lam_w, n)
        censor = rng.uniform(0, 40, n)
        duration = np.minimum.reduce([t_d, t_w, censor])
        ended = np.select([duration == t_d, duration == t_w], [1, 2], 0)
        grid = [1, 5, 10, 20]
        est = cumulative_incidence(duration, ended, np.ones(n), grid)
        rate = lam_d + lam_w
        truth = lam_d / rate * (1 - np.exp(-rate * np.array(grid)))
        assert np.allclose(est.F_D, truth, atol=0.005)
        assert np.allclose(est.F_D + est.F_W + est.S, 1)

    def test_without_competing_events_is_one_minus_km(self):
        duration = np.array([1, 2, 2, 3, 4, 5.0])
        ended = np.array([1, 0, 1, 1, 0, 1])
        est = cumulative_incidence(duration, ended, np.ones(6), [0.5, 2, 3, 5])
        # KM: 5/6 at 1; at 2, 1 of 5 -> 4/6; at 3, 1 of 3 -> 4/9; at 5, 1 of 1 -> 0
        assert np.allclose(1 - est.F_D, [1, 4 / 6, 4 / 9, 0])

    def test_weights(self):
        est = cumulative_incidence([1, 2], [1, 0], [3.0, 1.0], [1])
        assert est.F_D.iloc[0] == pytest.approx(0.75)


class TestIncidenceCurves:
    def spells(self, seed=3, n=600):
        rng = np.random.default_rng(seed)
        married = cm(1995, 1) + rng.integers(0, 180, n).astype(float)
        interview = married + rng.integers(12, 160, n)
        end = married + rng.integers(0, 150, n)
        ended = end <= interview
        return spells(frame([
            dict(cycle=8, cmmarrhx=m, cmintvw=i, cmbirth=m - 240 - k,
                 mardis01=e if x else np.nan, marend01=1.0 if x else np.nan,
                 stratum=float(j % 10), psu=float(j // 10 % 2 + 1), finalwgt=float(1 + j % 3))
            for j, (m, i, e, x, k) in enumerate(
                zip(married, interview, end, ended, rng.integers(0, 150, n)))
        ]))

    def test_month_level_has_no_imputation_variance(self):
        sp = self.spells()
        c = incidence_curves(sp, 3, np.random.default_rng(0), grid=[1, 5], method="joint")
        assert np.allclose(c.imputation_var.fillna(0), 0, atol=1e-15)
        marginal = c.loc["marginal"]
        expected = cumulative_incidence(
            sp.duration[sp.decade == 2000], sp.ended[sp.decade == 2000],
            sp.weight[sp.decade == 2000], [1, 5]).F_D
        np.testing.assert_allclose(marginal.loc[2000].fraction, expected)

    def test_coarse_draws_add_variance(self):
        co = coarsen_spells(self.spells())
        c = incidence_curves(co, 5, np.random.default_rng(0), grid=[1, 5], method="joint")
        m = c.loc["marginal"]
        assert (m.imputation_var > 0).any() and (m.se > 0).all()
        assert (m.low <= m.fraction).all() and (m.fraction <= m.high).all()


def test_std_band_edges_and_labels():
    ages = pd.Series([18.0, 20.99, 21.0, 24.99, 25.0, 29.9, 30.0])
    got = std_band(ages, [0, 21, 25, 30]).fillna("-").tolist()
    assert got == ["<21", "<21", "21-24", "21-24", "25-29", "25-29", "-"]
    assert std_band(pd.Series([31.0]), schemes([0, 24, 27, 30])["with 30+"])[0] == "30+"
