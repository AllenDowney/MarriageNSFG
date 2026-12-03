"""Weighted estimates with design-based standard errors, pooled over cycles.

This replaces bootstrap resampling (Task 16). Resampling respondents in
proportion to their weight and then averaging gets the point estimate right,
but its spread reflects the raw sample size: it misses the precision lost to
unequal weights and to the clustered sample, so its bands are too narrow.
Here the point estimate is the weighted one, and its variance comes from
Taylor linearization over the survey's strata and PSUs, the method of R's
`survey` package, which these functions match to machine precision (see
tests/test_design.py). One difference: svykm(se = TRUE) estimates the curve
as exp(-cumulative hazard), not the product limit; `km` gives the product
limit, as lifelines and the notebooks did, and matches svykm when asked for
its form.

Pooling: weights are scaled within each cycle to average 1, so each cycle
counts in proportion to its sample size, as in `resample_by_cycle`. Strata
are unique by cycle and cycles are independent samples. A stratum with a
single PSU is centered at the grand mean, which is 0 for a linearized
statistic (R: options(survey.lonely.psu = "adjust")).

1988 and 1995 publish no strata or PSUs. Their respondents are treated as
their own PSUs, one stratum per cycle, which accounts for the weights but not
the clustering, and that part of the variance is multiplied by the clustering
ratio measured on the cycles that do have a design, for the same statistic:
(their design variance) / (their variance with respondents as PSUs).

Usage:

    design = Design(df)
    design.mean("parity", by=["age_group", "birth_index"])
    design.km("duration", "observed", grid, by="birth_index")
    design.cumulative_incidence("duration", "ended", grid, by="decade")
"""

import numpy as np
import pandas as pd
from scipy.stats import t as student_t


class Design:
    """The survey design of a pooled NSFG frame.

    df: respondents from any cycles, with weight, stratum and PSU columns
        (NaN stratum where a cycle publishes none). Pass the whole sample and
        select with `mask`, so every PSU is counted, including those with no
        one in the subpopulation.
    """

    def __init__(
        self,
        df,
        weight="finalwgt",
        stratum="stratum",
        psu="psu",
        cycle="cycle",
        caseid="caseid",
    ):
        self.df = df
        self.weight = (df[weight] / df.groupby(cycle)[weight].transform("mean")).to_numpy(float)
        self.has_design = df[stratum].notna().to_numpy()
        cyc = df[cycle].astype(int).astype(str)
        h = np.where(
            self.has_design,
            cyc + ":" + df[stratum].astype("Int64").astype(str),
            cyc + ":none",
        )
        c = np.where(
            self.has_design,
            h + ":" + df[psu].astype("Int64").astype(str),
            h + ":" + df[caseid].astype("Int64").astype(str),
        )
        self.h_codes, h_names = pd.factorize(h)
        self.c_codes, _ = pd.factorize(c)
        # PSUs per stratum, in the whole sample
        pairs = pd.DataFrame({"h": self.h_codes, "c": self.c_codes}).drop_duplicates()
        self.n_h = np.bincount(pairs["h"], minlength=len(h_names))
        self.h_designed = ~pd.Index(h_names).str.endswith(":none")
        self.cycle_codes, _ = pd.factorize(cyc)
        designed = self.h_designed
        self.dof = int(self.n_h[designed].sum() - designed.sum())

    def quantile(self, conf):
        return student_t.ppf(1 - (1 - conf) / 2, self.dof)

    def _within(self, u, h, c, n_h):
        """Per-stratum variance of PSU totals; u is (len(rows), k)."""
        k = u.shape[1]
        n_c = c.max() + 1 if len(c) else 0
        tot = np.zeros((n_c, k))
        np.add.at(tot, c, u)
        c_h = np.zeros(n_c, dtype=int)
        c_h[c] = h
        s1 = np.zeros((len(n_h), k))
        s2 = np.zeros((len(n_h), k))
        np.add.at(s1, c_h, tot)
        np.add.at(s2, c_h, tot**2)
        nh = n_h[:, None].astype(float)
        lonely = nh == 1
        safe = np.where(nh < 2, 2.0, nh)
        within = np.where(lonely, s2, (s2 - s1**2 / safe) * safe / (safe - 1))
        # a stratum with no PSUs here (a cycle left out) contributes nothing
        return np.where(nh == 0, 0.0, within)

    def variance(self, u, rows):
        """Design variance of k linearized statistics.

        u: (len(rows), k), each row's contribution; rows not listed contribute 0
        rows: positions in df
        returns: (variance array of length k, clustering ratio used for 1988/1995)
        """
        h = self.h_codes[rows]
        c = self.c_codes[rows]
        within = self._within(u, h, c, self.n_h)
        designed = within[self.h_designed].sum(axis=0)
        undesigned = within[~self.h_designed].sum(axis=0)
        ratio = 1.0
        if undesigned.any():
            # the designed cycles' variance with respondents as PSUs, one
            # stratum per cycle, to measure what clustering adds
            d = self.has_design[rows]
            cyc = self.cycle_codes[rows][d]
            n_cyc = np.bincount(self.cycle_codes[self.has_design], minlength=self.cycle_codes.max() + 1)
            srs = self._within(u[d], cyc, np.arange(d.sum()), n_cyc).sum()
            if srs > 0:
                ratio = designed.sum() / srs
        return designed + ratio * undesigned, ratio

    def _linearize(self, var, by, mask):
        """Weighted cell means of `var` and each respondent's contribution to them.

        returns: (cell index, means, respondents per cell, rows, u) with u of
            shape (len(rows), number of cells)
        """
        df = self.df
        ok = df[[var] + by].notna().all(axis=1).to_numpy() & ~np.isnan(self.weight)
        if mask is not None:
            ok &= np.asarray(mask, dtype=bool)
        rows = np.flatnonzero(ok)
        codes, index = pd.MultiIndex.from_frame(df.iloc[rows][by]).factorize()
        index = index.set_names(by)
        y = df[var].to_numpy(float)[rows]
        w = self.weight[rows]
        k = len(index)
        W = np.bincount(codes, weights=w, minlength=k)
        m = np.bincount(codes, weights=w * y, minlength=k) / W
        u = np.zeros((len(rows), k))
        u[np.arange(len(rows)), codes] = w * (y - m[codes]) / W[codes]
        return index, m, np.bincount(codes, minlength=k), rows, u

    def _frame(self, est, se, n, index, by, conf, proportion, ratio, min_n):
        q = self.quantile(conf)
        out = pd.DataFrame(
            {"mean": est, "se": se, "low": est - q * se, "high": est + q * se, "n": n},
            index=index if len(by) > 1 else index.get_level_values(0),
        )
        if proportion:
            out["low"] = out["low"].clip(lower=0)
            out["high"] = out["high"].clip(upper=1)
        out = out[out["n"] >= (min_n or 0)].sort_index()
        out.attrs["clustering_ratio"] = ratio
        return out

    def mean(self, var, by, conf=0.84, mask=None, min_n=10):
        """Weighted mean of `var` in each cell of `by`, with a design-based interval.

        min_n: drop cells with fewer respondents than this; a cell of one has
            a standard error of 0, and a handful is not much better
        returns: DataFrame indexed by `by`: mean, se, low, high, n (respondents)
        """
        by = [by] if isinstance(by, str) else list(by)
        index, m, n, rows, u = self._linearize(var, by, mask)
        v, ratio = self.variance(u, rows)
        y = self.df[var].to_numpy(float)[rows]
        proportion = bool(np.isin(y, (0, 1)).all())
        return self._frame(m, np.sqrt(v), n, index, by, conf, proportion, ratio, min_n)

    def difference(self, var1, var2, by, conf=0.84, mask=None, min_n=10):
        """mean(var2) - mean(var1) in each cell, for two answers from the same
        respondents, so the interval accounts for their correlation.

        returns: DataFrame like `mean`'s; n is the smaller of the two counts
        """
        by = [by] if isinstance(by, str) else list(by)
        i1, m1, n1, r1, u1 = self._linearize(var1, by, mask)
        i2, m2, n2, r2, u2 = self._linearize(var2, by, mask)
        index = i1.intersection(i2)
        c1, c2 = i1.get_indexer(index), i2.get_indexer(index)
        rows = np.union1d(r1, r2)
        u = np.zeros((len(rows), len(index)))
        u[np.searchsorted(rows, r2)] += u2[:, c2]
        u[np.searchsorted(rows, r1)] -= u1[:, c1]
        v, ratio = self.variance(u, rows)
        return self._frame(
            m2[c2] - m1[c1], np.sqrt(v), np.minimum(n1[c1], n2[c2]), index, by, conf, False, ratio, min_n
        )

    def km(
        self, duration, observed, grid, by=None, conf=0.84, mask=None, min_at_risk=10, _breslow=False
    ):
        """Weighted Kaplan-Meier fraction with the event by each age in `grid`.

        The standard error comes from the curve's influence function: for
        respondent i, d S(t) / d w_i = S(t) * sum over event times t_j <= t of
        (Y_ij h_j - dN_ij) / (Y_j (1 - h_j)), with Y the weighted risk set and
        h the hazard, summed over PSUs as in `mean`.

        min_at_risk: drop ages where fewer respondents than this are still at
            risk; None keeps every age
        _breslow: exp(-cumulative hazard) instead of the product limit, which
            is what R's svykm(se = TRUE) computes; for tests against it
        returns: DataFrame indexed by (by, t), or t: fraction, se, low, high, at_risk
        """
        df = self.df
        grid = np.asarray(grid, dtype=float)
        ok = df[[duration, observed]].notna().all(axis=1).to_numpy() & ~np.isnan(self.weight)
        if mask is not None:
            ok &= np.asarray(mask, dtype=bool)
        groups = [(None, np.flatnonzero(ok))] if by is None else [
            (key, np.flatnonzero(ok & (df[by] == key).to_numpy()))
            for key in np.sort(df.loc[ok, by].dropna().unique())
        ]
        q = self.quantile(conf)
        frames = []
        for key, rows in groups:
            T = df[duration].to_numpy(float)[rows]
            E = df[observed].to_numpy(bool)[rows]
            w = self.weight[rows]
            S_g, infl, at_risk_n = _km_influence(T, E, w, grid, _breslow)
            v, _ = self.variance(w[:, None] * infl, rows)
            se = np.sqrt(v)
            frac = 1 - S_g
            f = pd.DataFrame(
                {
                    "fraction": frac,
                    "se": se,
                    "low": np.clip(frac - q * se, 0, 1),
                    "high": np.clip(frac + q * se, 0, 1),
                    "at_risk": at_risk_n,
                },
                index=pd.Index(grid, name="t"),
            )
            if min_at_risk:
                f = f[f["at_risk"] >= min_at_risk]
            if by is not None:
                f = pd.concat({key: f}, names=[by])
            frames.append(f)
        return pd.concat(frames)


    def _incidence_groups(self, duration, ended, by, mask):
        df = self.df
        ok = df[[duration, ended]].notna().all(axis=1).to_numpy() & ~np.isnan(self.weight)
        if mask is not None:
            ok &= np.asarray(mask, dtype=bool)
        if by is None:
            return [(None, np.flatnonzero(ok))]
        return [
            (key, np.flatnonzero(ok & (df[by] == key).to_numpy()))
            for key in np.sort(df.loc[ok, by].dropna().unique())
        ]

    def cumulative_incidence(
        self, duration, ended, grid, by=None, cause=1, conf=0.84, mask=None, min_at_risk=10
    ):
        """Weighted Aalen-Johansen cumulative incidence of one cause of exit,
        with competing causes, by each duration in `grid` (Task 25).

        The standard error comes from the estimate's influence function
        (`_aj_influence`), summed over PSUs as in `mean` and `km`. With no
        competing cause it is one minus the product-limit curve, and its
        standard error is `km`'s.

        ended: 0 censored, 1, 2, ... the cause of exit
        returns: DataFrame indexed by (by, t), or t: fraction, se, low, high,
            at_risk (unweighted)
        """
        grid = np.asarray(grid, dtype=float)
        q = self.quantile(conf)
        frames = []
        for key, rows in self._incidence_groups(duration, ended, by, mask):
            T = self.df[duration].to_numpy(float)[rows]
            E = self.df[ended].to_numpy(int)[rows]
            w = self.weight[rows]
            F, infl, at_risk_n = _aj_influence(T, E, w, grid, cause)
            v, _ = self.variance(w[:, None] * infl, rows)
            frames.append(_curve_frame(F, np.sqrt(v), at_risk_n, grid, q, min_at_risk, by, key))
        return pd.concat(frames) if frames else _empty_curve(by)

    def standardized_incidence(
        self, duration, ended, grid, stratum, reference, by=None, cause=1, conf=0.84,
        mask=None, min_at_risk=10,
    ):
        """Cumulative incidence standardized over `stratum` (bands of age at
        marriage): sum over strata a of reference[a] * F_a(t), with F_a the
        Aalen-Johansen estimate within the stratum. The reference shares are
        fixed, so the variance is that of a fixed linear combination; it keeps
        the covariance between strata, whose respondents share PSUs, by
        summing their influences before the PSU totals.

        stratum: column naming each respondent's stratum
        reference: {stratum: share}, summing to 1; respondents in other
            strata are left out
        returns: DataFrame like `cumulative_incidence`'s; at_risk is the
            smallest stratum's
        """
        grid = np.asarray(grid, dtype=float)
        q = self.quantile(conf)
        labels = self.df[stratum].astype(object).to_numpy()
        frames = []
        for key, rows in self._incidence_groups(duration, ended, by, mask):
            T_all = self.df[duration].to_numpy(float)[rows]
            E_all = self.df[ended].to_numpy(int)[rows]
            w_all = self.weight[rows]
            lab = labels[rows]
            F = np.zeros(len(grid))
            u = np.zeros((len(rows), len(grid)))
            at_risk = np.full(len(grid), np.iinfo(np.int64).max)
            for a, share in reference.items():
                sel = lab == a
                if not sel.any():
                    F[:] = np.nan
                    at_risk[:] = 0
                    continue
                F_a, infl, n_a = _aj_influence(T_all[sel], E_all[sel], w_all[sel], grid, cause)
                F = F + share * F_a
                u[sel] = share * w_all[sel, None] * infl
                at_risk = np.minimum(at_risk, n_a)
            keep = np.isin(lab, list(reference))
            v, _ = self.variance(u[keep], rows[keep])
            frames.append(_curve_frame(F, np.sqrt(v), at_risk, grid, q, min_at_risk, by, key))
        return pd.concat(frames) if frames else _empty_curve(by)


def _km_influence(T, E, w, grid, breslow=False):
    """Weighted KM survival at `grid`, each unit's influence on it, and the
    unweighted number still at risk at each grid age."""
    times = np.unique(T[E])
    Ts = np.sort(T)
    at_risk_n = len(T) - np.searchsorted(Ts, grid, "left")
    if len(times) == 0:
        # no events: the curve stays at 1 and nobody moves it
        return np.ones(len(grid)), np.zeros((len(T), len(grid))), at_risk_n
    ws = w[np.argsort(T)]
    before = np.concatenate([[0.0], np.cumsum(ws)])[np.searchsorted(Ts, times, "left")]
    Y = ws.sum() - before
    d = np.bincount(np.searchsorted(times, T[E]), weights=w[E], minlength=len(times))
    h = d / Y
    if breslow:
        S, a = np.exp(-np.cumsum(h)), 1 / Y
    else:
        S = np.cumprod(1 - h)
        with np.errstate(divide="ignore", invalid="ignore"):
            a = np.where(h < 1, 1 / (Y * (1 - h)), 0.0)
    cum_ya = np.cumsum(h * a)
    g = np.searchsorted(times, grid, "right") - 1  # last event time <= each grid age
    S_g = np.where(g >= 0, S[np.clip(g, 0, None)], 1.0)
    # unit i is at risk at event times up to its own T_i
    last = np.searchsorted(times, T, "right") - 1
    lim = np.minimum(last[:, None], g[None, :])
    yterm = np.where(lim >= 0, cum_ya[np.clip(lim, 0, None)], 0.0)
    own = np.searchsorted(times, T)
    dterm = np.where(
        E[:, None] & (T[:, None] <= grid[None, :]),
        a[np.clip(own, 0, max(len(a) - 1, 0))][:, None] if len(a) else 0.0,
        0.0,
    )
    at_risk_n = len(T) - np.searchsorted(Ts, grid, "left")
    return S_g, S_g[None, :] * (yterm - dterm), at_risk_n


def _empty_curve(by):
    """No respondents in the selection: no rows, the usual columns."""
    names = ["t"] if by is None else [by, "t"]
    index = pd.MultiIndex.from_arrays([[]] * len(names), names=names) if by else pd.Index([], name="t")
    return pd.DataFrame(columns=["fraction", "se", "low", "high", "at_risk"], index=index, dtype=float)


def _curve_frame(F, se, at_risk, grid, q, min_at_risk, by, key):
    f = pd.DataFrame(
        {
            "fraction": F,
            "se": se,
            "low": np.clip(F - q * se, 0, 1),
            "high": np.clip(F + q * se, 0, 1),
            "at_risk": at_risk,
        },
        index=pd.Index(grid, name="t"),
    )
    if min_at_risk:
        f = f[f["at_risk"] >= min_at_risk]
    if by is not None:
        f = pd.concat({key: f}, names=[by])
    return f


def _aj_influence(T, E, w, grid, cause=1):
    """Weighted Aalen-Johansen cumulative incidence of `cause` at `grid`, each
    unit's influence on it, and the unweighted number still at risk.

    With exit times t_k, weighted risk set Y_k, all-cause hazard h_k and
    cause hazard h1_k, survival S_k = prod (1 - h_j) and F(t) = sum over
    t_k <= t of S_{k-1} h1_k. Differentiating with respect to unit i's weight,

        dF(G) = sum over k <= G of
                S_{k-1} dh1_k - (F(G) - F_k) dh_k / (1 - h_k),

    with dh1_k = (dN1_ik - Y_ik h1_k) / Y_k and dh_k likewise for any cause.
    The terms in Y_ik run over the times unit i is at risk, so they are
    cumulative sums read at the earlier of its own time and G; the terms in
    dN_ik are its own exit. An all-cause hazard of 1 contributes nothing, as
    in `_km_influence`.

    T: exit times; E: 0 censored, else the cause; w: weights
    returns: (F at grid, influence of shape (len(T), len(grid)), at risk)
    """
    T = np.asarray(T, float)
    E = np.asarray(E)
    grid = np.asarray(grid, float)
    times, own = np.unique(T, return_inverse=True)
    k = len(times)
    total = np.bincount(own, weights=w, minlength=k)
    Y = total[::-1].cumsum()[::-1]
    d = np.bincount(own, weights=w * (E > 0), minlength=k)
    d1 = np.bincount(own, weights=w * (E == cause), minlength=k)
    h, h1 = d / Y, d1 / Y
    S = np.cumprod(1 - h)
    S_prev = np.concatenate([[1.0], S[:-1]])
    F = np.cumsum(S_prev * h1)
    with np.errstate(divide="ignore", invalid="ignore"):
        inv = np.where(h < 1, 1 / ((1 - h) * Y), 0.0)
    C1 = np.cumsum(S_prev * h1 / Y)
    C2 = np.cumsum(h * inv)
    C3 = np.cumsum(F * h * inv)

    g = np.searchsorted(times, grid, "right") - 1  # last exit time <= each grid point
    F_g = np.where(g >= 0, F[np.clip(g, 0, None)], 0.0)
    lim = np.minimum(own[:, None], g[None, :])
    at = np.clip(lim, 0, None)
    risk = np.where(lim >= 0, -C1[at] + F_g[None, :] * C2[at] - C3[at], 0.0)
    jump = (S_prev[own] * (E == cause) / Y[own])[:, None] - (
        F_g[None, :] - F[own][:, None]
    ) * ((E > 0) * inv[own])[:, None]
    jump = np.where(own[:, None] <= g[None, :], jump, 0.0)
    at_risk_n = len(T) - np.searchsorted(np.sort(T), grid, "left")
    return F_g, risk + jump, at_risk_n


def independent_difference(est1, est2, conf=0.84, dof=None):
    """est2 - est1 for estimates from separate samples (women and men), whose
    variances add. est1, est2: DataFrames from `Design.mean`.

    dof: degrees of freedom for the interval; by default the normal quantile
    """
    index = est1.index.intersection(est2.index)
    a, b = est1.loc[index], est2.loc[index]
    se = np.sqrt(a["se"] ** 2 + b["se"] ** 2)
    q = student_t.ppf(1 - (1 - conf) / 2, dof) if dof else student_t.ppf(1 - (1 - conf) / 2, np.inf)
    est = b["mean"] - a["mean"]
    return pd.DataFrame(
        {"mean": est, "se": se, "low": est - q * se, "high": est + q * se, "n": np.minimum(a["n"], b["n"])}
    )
