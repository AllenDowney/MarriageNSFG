"""Tests for interval bounds and the imputation-based survival estimators."""

import numpy as np
import pytest
import pandas as pd

from nsfg.intervals import (
    _stable_slice,
    add_bounds,
    design_curves,
    impute_times,
)


def frame(cycle, ager, mardat01=None, married=False, cmintvw=1400.0, n=1):
    return pd.DataFrame(
        {
            "cycle": [cycle] * n,
            "ager": [float(ager)] * n,
            "cmintvw": [cmintvw] * n,
            "mardat01": [mardat01] * n,
            "agemarry": [np.nan if mardat01 is None else 25.0] * n,
            "evrmarry": [married] * n,
        }
    )


class TestBounds:
    """Interval width should reflect what each cycle actually published."""

    def test_coarse_cycle_censored_spans_one_year(self):
        b = add_bounds(frame(12, 30))
        assert np.isclose(b.t_hi[0] - b.t_lo[0], 1.0)

    def test_coarse_cycle_married_spans_two_years(self):
        b = add_bounds(frame(12, 40, mardat01=2000, married=True))
        assert np.isclose(b.t_hi[0] - b.t_lo[0], 2.0)

    def test_fine_cycle_spans_one_month(self):
        b = add_bounds(frame(9, 30.5))
        assert np.isclose(b.t_hi[0] - b.t_lo[0], 1 / 12, atol=1e-9)

    def test_bounds_contain_the_midpoint_convention(self):
        # the readers' -6/+6 midpoint must lie inside the honest interval
        b = add_bounds(frame(12, 40, mardat01=2000, married=True))
        midpoint = ((2000 - 1900) * 12 + 6 - (1400 - 40 * 12 - 6)) / 12
        assert b.t_lo[0] <= midpoint <= b.t_hi[0]

    def test_times_are_never_negative(self):
        b = add_bounds(frame(12, 15, mardat01=1900, married=True))
        assert (b.t_lo >= 0).all()


class TestImputation:
    """Draws must land inside the interval and actually vary."""

    def test_draws_stay_inside_the_interval(self):
        b = add_bounds(frame(12, 30, n=500))
        t = impute_times(b, np.random.default_rng(0))
        assert (t >= b.t_lo).all() and (t <= b.t_hi).all()

    def test_draws_break_ties(self):
        b = add_bounds(frame(12, 30, n=500))
        t = impute_times(b, np.random.default_rng(0))
        # the input is 500 identical integer ages; the output should not be
        assert t.nunique() > 400


class TestDesignCurvesStopping:
    """The curve should stop where its standard error becomes anomalous."""

    def _cohort(self, n_married, n_censored, seed=0):
        rng = np.random.default_rng(seed)
        married = pd.DataFrame(
            {
                "cycle": 12,
                "ager": 40.0,
                "cmintvw": 1400.0,
                "mardat01": rng.integers(1985, 1995, n_married).astype(float),
                "agemarry": 25.0,
                "evrmarry": True,
            }
        )
        censored = pd.DataFrame(
            {
                "cycle": 12,
                "ager": rng.integers(20, 40, n_censored).astype(float),
                "cmintvw": 1400.0,
                "mardat01": np.nan,
                "agemarry": np.nan,
                "evrmarry": False,
            }
        )
        df = add_bounds(pd.concat([married, censored], ignore_index=True))
        # no published design: each respondent its own PSU
        df["caseid"] = np.arange(len(df))
        df["finalwgt"], df["stratum"], df["psu"], df["birth_index"] = 1.0, np.nan, np.nan, 90
        return df

    def test_returns_a_curve(self):
        out = design_curves(
            self._cohort(200, 300), n_imputations=10, rng=np.random.default_rng(0)
        )[90]
        assert {"fraction", "sd", "low", "high"} <= set(out.columns)
        assert out.index.name == "age"

    def test_truncates_where_the_spread_is_large(self):
        cohort = self._cohort(200, 300)
        wide = design_curves(
            cohort, n_imputations=10, sd_ratio=1e9, rng=np.random.default_rng(0)
        )[90]
        tight = design_curves(
            cohort, n_imputations=10, sd_ratio=0.01, sd_floor=0, rng=np.random.default_rng(0)
        )[90]
        assert len(tight) < len(wide)


class TestStableSlice:
    """The stopping rule separates a degenerate tail from a small cohort."""

    def test_uniformly_imprecise_curve_is_not_truncated(self):
        # a small cohort: wide everywhere, but the tail is no worse
        sd = np.full(20, 2.0)
        covered = np.ones(20, dtype=bool)
        assert _stable_slice(covered, sd, 3.0, 2.0) == slice(None, 20)

    def test_degenerate_tail_is_truncated(self):
        # precise, then the risk set empties
        sd = np.concatenate([np.full(15, 0.4), np.full(5, 9.6)])
        covered = np.ones(20, dtype=bool)
        assert _stable_slice(covered, sd, 3.0, 2.0) == slice(None, 15)

    def test_nothing_covered_gives_an_empty_slice(self):
        covered = np.zeros(5, dtype=bool)
        assert _stable_slice(covered, np.full(5, np.nan), 3.0, 2.0) == slice(0, 0)


class TestDesignCurves:
    """design_curves combines imputations by Rubin's rules."""

    def test_exact_times_reduce_to_one_design_curve(self):
        """With zero-width intervals every imputation is the same, so the
        between-draw variance is 0 and the result is Design.km's."""
        from nsfg.design import Design
        from nsfg.intervals import design_curves
        from tests.test_design import synthetic

        d = synthetic().rename(columns={"group": "birth_index"})
        d["t_lo"] = d["t_hi"] = d["duration"]
        grid = np.array([20.0, 25.0, 30.0])
        curves = design_curves(d, n_imputations=3, grid=grid, sd_floor=100, rng=np.random.default_rng(0))
        k = Design(d).km("duration", "observed", grid, by="birth_index", min_at_risk=1)
        for g, curve in curves.items():
            np.testing.assert_allclose(curve["fraction"], 100 * k.loc[g, "fraction"].to_numpy(), rtol=1e-12)
            np.testing.assert_allclose(curve["sd"], 100 * k.loc[g, "se"].to_numpy(), rtol=1e-12)


class TestBirthBounds:
    """Age at first birth is completed years from cycle 10, month-resolution before."""

    def test_coarse_cycle_spans_one_year(self):
        from nsfg.intervals import add_birth_bounds

        df = pd.DataFrame({"cycle": [11, 11], "parous": [True, False], "agebaby1": [23.0, np.nan], "ager": [30.0, 19.0]})
        b = add_birth_bounds(df)
        np.testing.assert_allclose(b.t_lo, [23.0, 19.0])
        np.testing.assert_allclose(b.t_hi, [24.0, 20.0])
        assert list(b.observed) == [True, False]

    def test_fine_cycle_spans_one_month(self):
        from nsfg.intervals import MONTH, add_birth_bounds

        df = pd.DataFrame({"cycle": [7], "parous": [True], "agebaby1": [23.25], "ager": [30.5]})
        b = add_birth_bounds(df)
        assert b.t_hi.iloc[0] - b.t_lo.iloc[0] == pytest.approx(MONTH)
        assert b.t_lo.iloc[0] < 23.25 < b.t_hi.iloc[0]


class TestCoarsen:
    """Month-level respondents rendered as cycles 10-13 publish them (Task 24)."""

    def _resp(self):
        from nsfg.marriage import digitize_resp

        # interviewed December 1999 (cm 1200), born 30 years and 5 months before
        df = pd.DataFrame(
            {
                "cycle": [9, 9],
                "cmintvw": [1200.0, 1200.0],
                "cmbirth": [835.0, 835.0],
                "cmmarrhx": [1100.0, np.nan],  # April 1991
                "evrmarry": [True, False],
            }
        )
        df["ager"] = (df.cmintvw - df.cmbirth) / 12
        df["agemarry"] = (df.cmmarrhx - df.cmbirth) / 12
        df["year"] = ((df.cmbirth - 1) // 12).astype(np.int32)
        digitize_resp(df)
        return df

    def test_publishes_completed_age_and_marriage_year(self):
        from nsfg.intervals import coarsen

        c = coarsen(self._resp())
        assert list(c.ager) == [30.0, 30.0]
        assert c.mardat01.iloc[0] == 1991 and np.isnan(c.mardat01.iloc[1])
        # rebuilt by the readers' rule: mid-year birth and marriage
        assert c.cmbirth.iloc[0] == 1200 - 30 * 12 - 6
        assert c.cmmarrhx.iloc[0] == (1991 - 1900) * 12 + 6
        assert c.true_agemarry.iloc[0] == pytest.approx((1100 - 835) / 12)

    def test_bounds_contain_the_truth(self):
        from nsfg.intervals import coarsen

        b = add_bounds(coarsen(self._resp()), cycle_col="coarse_cycle")
        truth = [b.true_agemarry.iloc[0], b.true_ager.iloc[1]]
        assert (b.t_lo.to_numpy() <= truth).all() and (truth <= b.t_hi.to_numpy()).all()
        np.testing.assert_allclose(b.t_hi - b.t_lo, [2.0, 1.0])


class TestTriangularAndJoint:
    """The coarse marriage age is a difference of two uniform dates."""

    def test_triangular_puts_less_weight_near_the_ends(self):
        b = add_bounds(frame(12, 40, mardat01=2000, married=True, n=20000))
        t = impute_times(b, np.random.default_rng(0), method="triangular")
        assert b.triangular.all()
        x = (t - b.t_lo) / (b.t_hi - b.t_lo)
        # a uniform puts 25% in each outer quarter; the triangle 12.5%
        assert abs((x < 0.25).mean() - 0.125) < 0.01
        assert abs((x > 0.75).mean() - 0.125) < 0.01

    def test_joint_draws_stay_consistent(self):
        from nsfg.intervals import impute_joint

        n = 5000
        # interviewed June 2000 at 30, so born between June 1969 and June 1970
        married = frame(12, 30, mardat01=1995, married=True, cmintvw=1206.0, n=n)
        single = frame(12, 30, cmintvw=1206.0, n=n)
        df = add_bounds(pd.concat([married, single], ignore_index=True))
        df["birth_index"] = 70.0
        t, cohort = impute_joint(df, np.random.default_rng(0))
        assert (t >= df.t_lo - 1e-9).all() and (t <= df.t_hi + 1e-9).all()
        assert set(cohort.unique()) == {60.0, 70.0}
        # the never married are 30 at interview, between 30 and 31
        assert t[n:].between(30, 31).all()
