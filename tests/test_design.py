"""Tests for design-based standard errors (nsfg.design).

The expected values come from R's survey package (4.x) on the synthetic
sample below, with options(survey.lonely.psu = "adjust"):

    des <- svydesign(ids = ~c, strata = ~h, weights = ~w, data = d, nest = TRUE)
    svyby(~y, ~group, des, svymean)
    svykm(Surv(duration, observed) ~ 1, subset(des, group == g), se = TRUE)

where w is finalwgt scaled to average 1 within each cycle, h is cycle:stratum
and c is h:psu.
"""

import numpy as np
import pandas as pd
import pytest
from lifelines import KaplanMeierFitter

from nsfg.design import Design


def synthetic():
    """Two designed cycles, one with a single-PSU stratum; RandomState, whose
    stream numpy keeps stable across versions."""
    rs = np.random.RandomState(0)
    rows = []
    caseid = 0
    for cycle, layout in [(6, {1: 2, 2: 3, 3: 1}), (7, {1: 2, 2: 2, 3: 3})]:
        for stratum, n_psu in layout.items():
            for psu in range(1, n_psu + 1):
                shift = rs.normal(0, 0.5)
                for _ in range(rs.randint(15, 30)):
                    caseid += 1
                    group = rs.randint(0, 2)
                    T = rs.uniform(15, 40) + 3 * group + shift
                    age = rs.uniform(20, 45)
                    rows.append(
                        dict(
                            cycle=cycle,
                            caseid=caseid,
                            stratum=stratum,
                            psu=psu,
                            finalwgt=float(np.round(rs.lognormal(8, 0.6))),
                            group=group,
                            y=float(rs.rand() < 0.3 + 0.1 * group + 0.1 * shift),
                            count=float(rs.poisson(1.5 + shift)),
                            duration=float(min(T, age)),
                            observed=bool(T <= age),
                        )
                    )
    return pd.DataFrame(rows)


R_MEAN = {
    "y": [(0.273143703868414, 0.0481346864175332), (0.373965962332171, 0.0372979121171174)],
    "count": [(1.63405130707360, 0.139332326551369), (1.80261858271839, 0.179280456169768)],
}

# svykm(se = TRUE): exp(-cumulative hazard), at ages 20, 25, 30, 35
R_KM = {
    0: [
        (0.192818165731313, 0.0341412842595549),
        (0.349619129579906, 0.0491236562530286),
        (0.506044863940568, 0.0519191766122874),
        (0.687104445759252, 0.0500172535806677),
    ],
    1: [
        (0.0717304969433025, 0.0255509246403696),
        (0.1716372626677189, 0.0470143572133973),
        (0.4753167769043048, 0.0594810006129352),
        (0.6867703522848347, 0.0678461182545693),
    ],
}
GRID = [20.0, 25.0, 30.0, 35.0]


@pytest.fixture(scope="module")
def sample():
    return synthetic()


@pytest.mark.parametrize("var", ["y", "count"])
def test_mean_matches_r(sample, var):
    t = Design(sample).mean(var, "group")
    expected = np.array(R_MEAN[var])
    np.testing.assert_allclose(t["mean"].to_numpy(), expected[:, 0], rtol=1e-12)
    np.testing.assert_allclose(t["se"].to_numpy(), expected[:, 1], rtol=1e-12)


def test_breslow_km_matches_r(sample):
    k = Design(sample).km("duration", "observed", GRID, by="group", min_at_risk=None, _breslow=True)
    for g, expected in R_KM.items():
        expected = np.array(expected)
        np.testing.assert_allclose(k.loc[g, "fraction"].to_numpy(), expected[:, 0], rtol=1e-12)
        np.testing.assert_allclose(k.loc[g, "se"].to_numpy(), expected[:, 1], rtol=1e-12)


@pytest.mark.filterwarnings("ignore::lifelines.exceptions.StatisticalWarning")
def test_product_limit_matches_lifelines(sample):
    d = sample.copy()
    d["w"] = d["finalwgt"] / d.groupby("cycle")["finalwgt"].transform("mean")
    k = Design(sample).km("duration", "observed", GRID, by="group", min_at_risk=None)
    for g, group in d.groupby("group"):
        kmf = KaplanMeierFitter().fit(group["duration"], group["observed"], weights=group["w"])
        expected = 1 - kmf.survival_function_at_times(GRID).to_numpy()
        np.testing.assert_allclose(k.loc[g, "fraction"].to_numpy(), expected, rtol=1e-12)


def test_km_equals_share_where_nobody_is_censored(sample):
    """Before the first censoring, the curve is the weighted share with the
    event, so its estimate and standard error must equal `mean`'s."""
    d = sample.copy()
    first = d.loc[~d["observed"], "duration"].min()
    t = np.floor(first) - 0.5
    d["by_t"] = (d["observed"] & (d["duration"] <= t)).astype(float)
    design = Design(d)
    share = design.mean("by_t", "group")
    k = design.km("duration", "observed", [t], by="group", min_at_risk=None)
    np.testing.assert_allclose(k["fraction"].to_numpy(), share["mean"].to_numpy(), rtol=1e-12)
    np.testing.assert_allclose(k["se"].to_numpy(), share["se"].to_numpy(), rtol=1e-12)


def test_cycle_without_design_scaled_by_clustering_ratio(sample):
    """A cycle with no strata or PSUs (1988, 1995) has respondents as PSUs,
    and that part of the variance is scaled by the designed cycles' ratio of
    design variance to respondents-as-PSUs variance."""
    d = sample.copy()
    d.loc[d["cycle"] == 7, ["stratum", "psu"]] = np.nan
    t = Design(d).mean("y", "group")

    w = d["finalwgt"] / d.groupby("cycle")["finalwgt"].transform("mean")
    parts = {}
    for g, rows in d.groupby("group").groups.items():
        sub = d.loc[rows]
        ws = w[rows]
        m = (ws * sub["y"]).sum() / ws.sum()
        u = ws * (sub["y"] - m) / ws.sum()

        def var(totals, n):
            return n / (n - 1) * ((totals - totals.sum() / n) ** 2).sum() if n > 1 else (totals**2).sum()

        # cycle 6 by its design; PSUs with no one in the group count as zeros
        des = 0.0
        for s, grp in sub[sub.cycle == 6].groupby("stratum"):
            n_psu = d[(d.cycle == 6) & (d.stratum == s)]["psu"].nunique()
            tot = u[grp.index].groupby(grp["psu"]).sum()
            tot = np.concatenate([tot.to_numpy(), np.zeros(n_psu - len(tot))])
            des += var(tot, n_psu)
        n6, n7 = (d.cycle == 6).sum(), (d.cycle == 7).sum()
        u6 = np.concatenate([u[sub.cycle == 6].to_numpy(), np.zeros(n6 - (sub.cycle == 6).sum())])
        u7 = np.concatenate([u[sub.cycle == 7].to_numpy(), np.zeros(n7 - (sub.cycle == 7).sum())])
        parts[g] = (des, var(u6, n6), var(u7, n7))
    ratio = sum(p[0] for p in parts.values()) / sum(p[1] for p in parts.values())
    expected = [np.sqrt(des + ratio * srs7) for des, _, srs7 in parts.values()]
    np.testing.assert_allclose(t["se"].to_numpy(), expected, rtol=1e-12)
    assert t.attrs["clustering_ratio"] == pytest.approx(ratio, rel=1e-12)


def test_difference_equals_mean_of_differences(sample):
    """With both answers from the same respondents, mean(b) - mean(a) is the
    mean of b - a, with the same linearization, so the same standard error."""
    d = sample.copy()
    d["diff"] = d["count"] - d["y"]
    design = Design(d)
    diff = design.difference("y", "count", "group")
    direct = design.mean("diff", "group")
    np.testing.assert_allclose(diff["mean"].to_numpy(), direct["mean"].to_numpy(), rtol=1e-12)
    np.testing.assert_allclose(diff["se"].to_numpy(), direct["se"].to_numpy(), rtol=1e-12)


def test_km_group_with_no_events(sample):
    """A group where nobody has the event (a cohort too young to marry)."""
    d = sample.copy()
    d.loc[d["group"] == 1, "observed"] = False
    k = Design(d).km("duration", "observed", GRID, by="group", min_at_risk=None)
    assert (k.loc[1, "fraction"] == 0).all()
    assert (k.loc[1, "se"] == 0).all()
    assert (k.loc[0, "fraction"] > 0).all()


class TestCumulativeIncidence:
    """Aalen-Johansen with design-based variance (Task 25). No R reference
    exists (R's survey has no competing-risk estimator), so: with one cause it
    must be `km`, which is checked against R above; its influence function
    must be the derivative of the estimate; and standardizing over one
    stratum must change nothing."""

    def test_one_cause_is_km(self, sample):
        design = Design(sample)
        sample = sample.assign(ended=sample.observed.astype(int))
        design.df = sample
        k = design.km("duration", "observed", GRID, by="group", min_at_risk=1)
        a = design.cumulative_incidence("duration", "ended", GRID, by="group", min_at_risk=1)
        np.testing.assert_allclose(a["fraction"], k["fraction"], rtol=1e-12)
        np.testing.assert_allclose(a["se"], k["se"], rtol=1e-10)

    def test_influence_is_the_derivative(self):
        from nsfg.design import _aj_influence

        rs = np.random.RandomState(4)
        n = 60
        T = np.round(rs.exponential(10, n), 1)  # with ties
        E = rs.choice([0, 1, 2], n, p=[0.4, 0.4, 0.2])
        w = rs.lognormal(0, 0.5, n)
        grid = np.array([2.0, 5.0, 10.0, 20.0])
        F, infl, _ = _aj_influence(T, E, w, grid, cause=1)
        eps = 1e-6
        for i in range(n):
            w2 = w.copy()
            w2[i] += eps
            F2, _, _ = _aj_influence(T, E, w2, grid, cause=1)
            np.testing.assert_allclose((F2 - F) / eps, infl[i], atol=1e-5)

    def test_point_estimate_matches_divorce_module(self):
        from nsfg.design import _aj_influence
        from nsfg.divorce import cumulative_incidence

        rs = np.random.RandomState(5)
        T, E, w = rs.exponential(10, 200), rs.choice([0, 1, 2], 200), rs.lognormal(0, 0.5, 200)
        grid = [1.0, 5.0, 15.0]
        F, _, _ = _aj_influence(T, E, w, grid, cause=2)
        np.testing.assert_allclose(F, cumulative_incidence(T, E, w, grid).F_W)

    def test_standardized_over_one_stratum_is_the_estimate(self, sample):
        sample = sample.assign(ended=sample.observed.astype(int), band="all")
        design = Design(sample)
        a = design.cumulative_incidence("duration", "ended", GRID, by="group", min_at_risk=1)
        s = design.standardized_incidence(
            "duration", "ended", GRID, "band", {"all": 1.0}, by="group", min_at_risk=1
        )
        np.testing.assert_allclose(s["fraction"], a["fraction"])
        np.testing.assert_allclose(s["se"], a["se"])

    def test_standardized_is_the_weighted_sum(self, sample):
        sample = sample.assign(ended=sample.observed.astype(int))
        design = Design(sample)
        by_group = design.cumulative_incidence("duration", "ended", GRID, by="group", min_at_risk=1)
        s = design.standardized_incidence(
            "duration", "ended", GRID, "group", {0: 0.3, 1: 0.7}, min_at_risk=1
        )
        expected = 0.3 * by_group.loc[0, "fraction"] + 0.7 * by_group.loc[1, "fraction"]
        np.testing.assert_allclose(s["fraction"], expected)
        # the groups share PSUs, so the variance is not the sum of the parts
        independent = np.sqrt(0.09 * by_group.loc[0, "se"] ** 2 + 0.49 * by_group.loc[1, "se"] ** 2)
        assert not np.allclose(s["se"], independent)
