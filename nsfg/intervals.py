"""Honest bounds on age at first marriage, and estimators that respect them.

From cycle 10 (2015-2017) the public-use files stopped publishing century-month
birth and marriage dates. What remains is the *year* of first marriage
(`mardat01`) and the *integer* age at interview (`ager`). The readers turn those
back into century months by taking midpoints -- `cmbirth = cmintvw - ager*12 - 6`
and `cmmarrhx = (mardat01 - 1900)*12 + 6`.

Those midpoints are the right point estimate, but treating the result as an
exactly observed time is wrong in two ways:

1. It invents precision. Age at marriage is known only to within about two
   years, because both endpoints are year-resolution.
2. It creates ties. Every censored respondent in a cycle lands on one of a dozen
   integer ages, so the risk set drops in large blocks and the Kaplan-Meier tail
   moves in visible steps.

This module computes what is actually known -- an interval for each respondent
(`add_bounds` for first marriage, `add_birth_bounds` for first birth) -- and
estimates curves that respect it. `impute_times` draws a time within each
interval (a coarse marriage age from the triangular distribution its two
year-wide dates imply, anything else uniformly); repeated, that is multiple
imputation, and the discretization uncertainty ends up in the spread across
draws instead of being hidden by a midpoint. `design_curves` combines the draws with design-based standard errors
by Rubin's rules, and stops each curve where its standard error becomes
anomalous (`_stable_slice`). `bootstrap_curve` is the earlier estimator, kept
for comparison.

Turnbull's NPMLE, the textbook estimator for interval-censored data, was tried
and rejected: it degenerates at an exhausted tail like Kaplan-Meier, and it
does not finish on a large cohort (Task 18).

Cycles 3-9 carry real century months, so their intervals are one month wide and
the imputation reduces to the ordinary Kaplan-Meier result.
"""

import warnings

import numpy as np
import pandas as pd

# from this cycle on, birth and marriage dates are year-resolution
COARSE_FROM_CYCLE = 10

# a month, in years -- the resolution of the cycles that still have century months
MONTH = 1.0 / 12.0


def add_bounds(df, cycle_col="cycle"):
    """Add [lo, hi) bounds on the survival time for each respondent.

    For the married, the time of interest is age at first marriage. For everyone
    else it is age at interview, at which point they are right-censored.

    Adds three columns:
      `t_lo`, `t_hi` -- bounds on the time, in years
      `observed`     -- whether the marriage was observed

    returns: a copy of df
    """
    out = df.copy()
    married = out.evrmarry.astype(bool)
    coarse = out[cycle_col] >= COARSE_FROM_CYCLE

    # --- age at interview ------------------------------------------------
    # coarse cycles report an integer age, so the true age is somewhere in
    # [ager, ager + 1). Finer cycles carry century months, so it is known to
    # the month. floor() is belt and braces: the readers leave `ager` integer
    # in the coarse cycles, but they did not always, and a half-year offset
    # sneaking back in would otherwise pass unnoticed.
    age_lo = np.where(coarse, np.floor(out.ager), out.ager - MONTH / 2)
    age_hi = np.where(coarse, np.floor(out.ager) + 1.0, out.ager + MONTH / 2)

    # --- age at first marriage -------------------------------------------
    # birth is in [cmintvw - (ager+1)*12, cmintvw - ager*12)
    # marriage is in [(mardat01-1900)*12, (mardat01-1900)*12 + 12)
    # so the difference spans almost two years
    birth_lo = out.cmintvw - (np.floor(out.ager) + 1) * 12
    birth_hi = out.cmintvw - np.floor(out.ager) * 12
    mar_lo = (out.mardat01 - 1900) * 12
    mar_hi = mar_lo + 12

    coarse_marry_lo = (mar_lo - birth_hi) / 12.0
    coarse_marry_hi = (mar_hi - birth_lo) / 12.0

    marry_lo = np.where(coarse, coarse_marry_lo, out.agemarry - MONTH / 2)
    marry_hi = np.where(coarse, coarse_marry_hi, out.agemarry + MONTH / 2)

    out["t_lo"] = np.where(married, marry_lo, age_lo)
    out["t_hi"] = np.where(married, marry_hi, age_hi)
    out["observed"] = married
    out["coarse"] = coarse
    # a coarse marriage age is a difference of two year-wide dates (impute_times)
    out["triangular"] = coarse & married

    # a marriage cannot precede birth, and cannot follow the interview
    out["t_lo"] = out.t_lo.clip(lower=0)
    return out


def add_birth_bounds(df, cycle_col="cycle"):
    """Add [lo, hi) bounds on age at first birth, as add_bounds does for marriage.

    The time of interest is `agebaby1` for women who have had a child
    (`parous`) and age at interview for everyone else, who are right-censored.
    From cycle 10 both are completed years, so each is known only to the year:
    [a, a + 1). Earlier cycles carry them to the month.

    Adds `t_lo`, `t_hi` and `observed` (= parous).

    returns: a copy of df
    """
    out = df.copy()
    parous = out.parous.astype(bool)
    coarse = out[cycle_col] >= COARSE_FROM_CYCLE
    age = np.where(parous, out.agebaby1, out.ager)
    out["t_lo"] = np.where(coarse, np.floor(age), age - MONTH / 2)
    out["t_hi"] = np.where(coarse, np.floor(age) + 1.0, age + MONTH / 2)
    out["t_lo"] = out.t_lo.clip(lower=0)
    out["observed"] = parous
    return out


def impute_times(df, rng, method="uniform"):
    """Draw one time inside each respondent's interval.

    Married respondents get a draw from [t_lo, t_hi); censored respondents get a
    draw from their age interval. This replaces the midpoint convention with a
    draw, so repeated calls spread the discretization uncertainty rather than
    concealing it.

    method: "uniform" draws uniformly across every interval. "triangular"
        draws the rows add_bounds marks `triangular`, the coarse marriage
        ages, as the sum of two uniforms: the marriage date within its year
        minus the birth date within its one-year window, which is triangular
        over the two-year interval (Task 24). Other rows, and frames without
        the column (add_birth_bounds), are uniform.
    returns: Series of times
    """
    lo = df.t_lo.to_numpy(dtype=float)
    hi = df.t_hi.to_numpy(dtype=float)
    width = np.where(np.isfinite(hi - lo), hi - lo, 0.0)
    u = rng.random(len(df))
    if method == "triangular":
        if "triangular" in df:
            two = df["triangular"].to_numpy(bool)
            u = np.where(two, (u + rng.random(len(df))) / 2, u)
    elif method != "uniform":
        raise ValueError(f"unknown method {method!r}")
    return pd.Series(lo + u * width, index=df.index)


def impute_joint(df, rng):
    """Draw each coarse respondent's dates the way NCHS coarsened them.

    From cycle 10 the birth date is known only to a one-year window (interview
    date minus completed age) and the marriage date to a calendar year. One
    draw of the birth date sets three things at once: the age at marriage
    (with a marriage date drawn within its year, and no later than the
    interview), the age at interview of the never married, and the decade of
    birth, which near a decade boundary can differ from the one the readers
    assign. Respondents with month-level dates keep their uniform draw and
    their cohort. (Task 24)

    df: after add_bounds, with cmintvw, ager, mardat01 and birth_index
    returns: (Series of times, Series of birth_index)
    """
    times = impute_times(df, rng).to_numpy()
    cohort = df["birth_index"].to_numpy(dtype=float).copy()
    rows = np.flatnonzero(df["coarse"].to_numpy(bool))
    sub = df.iloc[rows]
    interview = sub["cmintvw"].to_numpy(float)
    age = np.floor(sub["ager"].to_numpy(float))
    birth = interview - (age + 1) * 12 + 12 * rng.random(len(rows))  # months since 1900
    married = sub["observed"].to_numpy(bool)
    mar_lo = (sub["mardat01"].to_numpy(float) - 1900) * 12
    mar_hi = np.minimum(mar_lo + 12, interview)
    mar_hi = np.where(mar_hi > mar_lo, mar_hi, mar_lo + 12)  # inconsistent dates: keep the year
    marriage = mar_lo + rng.random(len(rows)) * (mar_hi - mar_lo)
    t = np.where(married, marriage - birth, interview - birth) / 12
    times[rows] = np.clip(t, 0, None)
    cohort[rows] = np.floor(np.floor(birth / 12) / 10) * 10
    return pd.Series(times, index=df.index), pd.Series(cohort, index=df.index)


# NCHS's MAR1DISS from 2015-2017: 1 = 0-12 months, 2 = 13-24, 3 = 25-36,
# 4 = 37-48, 5 = more than 48
MAR1DISS_EDGES = np.array([12, 24, 36, 48])


def mar1diss_category(months):
    """NCHS's five-category MAR1DISS for a duration in months (rounded)."""
    return np.searchsorted(MAR1DISS_EDGES, np.round(months), side="left") + 1.0


def _year_window(year, interview):
    """A calendar year in months since 1900, cut at the interview; a year
    after the interview (inconsistent) is kept whole."""
    lo = (year - 1900) * 12
    hi = np.minimum(lo + 12, interview)
    return lo, np.where(hi > lo, hi, lo + 12)


def draw_marriage_dates(interview, ager, mar_year, end_year, category, rng, max_tries=200):
    """Draw a marriage's dates jointly, under every constraint NCHS publishes.

    From cycle 10 a first marriage and its end are known to a calendar year,
    the birth date to the year before the interview that the completed age
    allows, and (men from 2015-2017; women once pdt-nsfg carries it, #11) the
    duration to a MAR1DISS category. One draw of the dates sets every
    quantity derived from them -- the duration, the age at marriage and its
    band, the time to the interview -- so none of them can disagree. Each date
    is uniform within its window; the draw is repeated, for the rows that
    break a constraint, until the end follows the marriage, neither follows
    the interview, and the duration (to the end, or to the interview for an
    intact marriage) falls in its category. With the marriage and its end in
    the same year, that makes the duration's distribution a triangle on one
    side only, not the two-sided triangle of independent draws. (Task 25)

    Rows still unresolved after `max_tries` contradict their own data; they
    are drawn ignoring the category, with the end no earlier than the
    marriage, and flagged.

    interview: century month of the interview
    ager: completed age at interview
    mar_year, end_year: calendar years; end_year NaN for an intact marriage
    category: MAR1DISS category, NaN where it isn't published

    returns: birth, marriage, end (months since 1900, continuous; end NaN for
        an intact marriage) and a boolean array of the flagged rows
    """
    interview = np.asarray(interview, float)
    n = len(interview)
    birth = interview - (np.asarray(ager, float) + 1) * 12 + 12 * rng.random(n)
    mlo, mhi = _year_window(np.asarray(mar_year, float), interview)
    end_year = np.asarray(end_year, float)
    ended = ~np.isnan(end_year)
    elo, ehi = _year_window(end_year, interview)
    category = np.asarray(category, float)

    marriage = np.full(n, np.nan)
    end = np.full(n, np.nan)
    todo = np.arange(n)
    for _ in range(max_tries):
        if not todo.size:
            break
        k = len(todo)
        m = mlo[todo] + rng.random(k) * (mhi - mlo)[todo]
        e = np.where(ended[todo], elo[todo] + rng.random(k) * (ehi - elo)[todo], np.nan)
        stop = np.where(ended[todo], e, interview[todo])
        cat = category[todo]
        ok = (stop >= m) & (np.isnan(cat) | (mar1diss_category(stop - m) == cat))
        marriage[todo[ok]], end[todo[ok]] = m[ok], e[ok]
        todo = todo[~ok]

    flagged = np.zeros(n, bool)
    if todo.size:
        flagged[todo] = True
        k = len(todo)
        m = mlo[todo] + rng.random(k) * (mhi - mlo)[todo]
        e = elo[todo] + rng.random(k) * (ehi - elo)[todo]
        marriage[todo] = m
        end[todo] = np.where(ended[todo], np.maximum(e, m), np.nan)
    return birth, marriage, end, flagged


def coarsen(df):
    """Month-level respondents as cycles 10-13 would publish them (Task 24).

    Keeps the interview month and replaces the rest with what NCHS publishes
    from cycle 10: age at interview in completed years and the calendar year
    of the first marriage. The birth and marriage dates, age at marriage and
    the cohort are then rebuilt by the readers' own rule
    (`marriage._dates_and_ages`), exactly as for a real coarse cycle. The true
    values are kept as `true_agemarry`, `true_ager` and `true_birth_index`.

    df: respondents with month-level dates (cycles 3-9)
    returns: a copy, with `coarse` True, for add_bounds(..., cycle_col="coarse_cycle")
    """
    from nsfg.marriage import RECONSTRUCTED, _dates_and_ages

    out = df.copy()
    out["true_agemarry"] = out["agemarry"]
    out["true_ager"] = out["ager"]
    out["true_birth_index"] = out["birth_index"]
    out["ager"] = np.floor((out["cmintvw"] - out["cmbirth"]) / 12)
    # century month 1 is January 1900
    out["mardat01"] = (1900 + (out["cmmarrhx"] - 1) // 12).where(out["evrmarry"])
    _dates_and_ages(out, pd.Series(RECONSTRUCTED[0], index=out.index))
    out["coarse_cycle"] = 10
    return out


def _stable_slice(covered, sd, sd_ratio, sd_floor):
    """Where to stop a curve, given how precise it is elsewhere.

    Neither criterion works on its own:

    * An absolute threshold cannot tell "the tail has degenerated" from "this
      cohort is small". A 322-person cohort has a spread near two points at
      every age, and truncating it at the first age that exceeds two points
      throws away the whole curve.
    * A purely relative threshold punishes precision. A cohort with a median
      spread of 0.4 points trips a 3x rule at 1.2 points, which is still an
      entirely reportable estimate.

    So a point is dropped only when it is anomalous for this cohort *and*
    imprecise in absolute terms: `sd > max(sd_floor, sd_ratio * median(sd))`.
    A degenerate tail fails both and is cut; a small cohort and a mildly
    widening tail each fail one, and are kept with honestly wide intervals.

    returns: slice of the grid to keep
    """
    if not covered.any():
        return slice(0, 0)
    typical = np.nanmedian(sd[covered])
    if not np.isfinite(typical) or typical <= 0:
        return slice(None)
    limit = max(sd_floor, sd_ratio * typical)
    stable = np.flatnonzero(covered & (sd <= limit))
    return slice(None, stable[-1] + 1) if len(stable) else slice(0, 0)


def bootstrap_curve(
    df,
    n_iter=101,
    sd_ratio=3.0,
    sd_floor=2.0,
    grid=None,
    rng=None,
    weight_col="finalwgt",
    cycle_col="cycle",
    percentiles=(5, 95),
):
    """Fraction married by age, with a confidence interval.

    Each iteration resamples respondents within cycle, with probability
    proportional to the sampling weight, and *then* draws a time from each
    respondent's interval. Bootstrapping the whole procedure means the spread
    across iterations carries both sources of uncertainty at once: sampling
    variability, and not knowing the dates to better than a year.

    Drawing one imputation per bootstrap iteration rather than nesting them is
    deliberate. Nesting would let the two sources be reported separately, at
    B x M times the cost; for a published interval the combined spread is what
    matters.

    The curve stops where the across-iteration spread becomes anomalous for
    this cohort -- see `_stable_slice`.

    returns: DataFrame indexed by age, with `fraction`, `sd`, `low` and `high`
    """
    from lifelines import KaplanMeierFitter

    if rng is None:
        rng = np.random.default_rng()
    if grid is None:
        grid = np.arange(14, 46, 0.25)

    draws = np.empty((n_iter, len(grid)))
    for i in range(n_iter):
        parts = []
        for _, group in df.groupby(cycle_col):
            weights = group[weight_col].to_numpy(dtype=float)
            total = weights.sum()
            if not np.isfinite(total) or total <= 0:
                continue
            idx = rng.choice(
                len(group), size=len(group), replace=True, p=weights / total
            )
            parts.append(group.iloc[idx])
        if not parts:
            draws[i] = np.nan
            continue
        sample = pd.concat(parts, ignore_index=True)

        times = impute_times(sample, rng)
        kmf = KaplanMeierFitter()
        kmf.fit(times, sample.observed)
        curve = (1 - kmf.survival_function_.iloc[:, 0]) * 100
        draws[i] = np.interp(grid, curve.index, curve.values, right=np.nan)

    covered = ~np.all(np.isnan(draws), axis=0)
    out = {k: np.full(len(grid), np.nan) for k in ("fraction", "sd", "low", "high")}
    if covered.any():
        block = draws[:, covered]
        out["fraction"][covered] = np.nanmean(block, axis=0)
        out["sd"][covered] = np.nanstd(block, axis=0)
        out["low"][covered] = np.nanpercentile(block, percentiles[0], axis=0)
        out["high"][covered] = np.nanpercentile(block, percentiles[1], axis=0)

    keep = _stable_slice(covered, out["sd"], sd_ratio, sd_floor)

    return pd.DataFrame(
        {k: v[keep] for k, v in out.items()},
        index=pd.Index(np.asarray(grid)[keep], name="age"),
    )


def design_curves(
    df,
    n_imputations=40,
    conf=0.90,
    sd_ratio=3.0,
    sd_floor=2.0,
    grid=None,
    rng=None,
    by="birth_index",
    impute="triangular",
):
    """Fraction married by age for every group, with a design-based interval
    that also carries the uncertainty in the coarse dates.

    Replaces `bootstrap_curve` (Task 16). Each of `n_imputations` draws a time
    inside each respondent's interval (`impute_times`) and fits the weighted
    Kaplan-Meier curve with its design-based variance (`nsfg.design`); the
    draws are combined by Rubin's rules: the estimate is the mean over draws,
    and its variance is the mean within-draw variance plus (1 + 1/M) times
    the between-draw variance. Only the imputation is random, so a few dozen
    draws do what 101 resamples did.

    df: the whole sample, after add_bounds, with `stratum` and `psu`; pass
        every respondent, so the design counts every PSU
    impute: "triangular" (the default since Task 24) or "uniform"
        (`impute_times`), or "joint" (`impute_joint`), which also redraws a
        coarse respondent's cohort, so `by` must be "birth_index"
    returns: {group: DataFrame indexed by age with fraction, sd, low, high},
        in percent; `sd` is the total standard error, which `_stable_slice`
        uses to cut the tail as it used the bootstrap spread
    """
    from scipy.stats import t as student_t

    from nsfg.design import Design

    if rng is None:
        rng = np.random.default_rng()
    if grid is None:
        grid = np.arange(14 * 4, 46 * 4) / 4  # quarter years, exact
    df = df.copy()
    design = Design(df)
    if impute == "joint":
        groups = np.sort(df[by].dropna().unique())
        if by != "birth_index":
            raise ValueError("impute='joint' redraws birth_index; group by it")
        # a coarse respondent's cohort can move to a neighbouring decade
        groups = np.union1d(groups, np.concatenate([groups - 10, groups + 10]))
    fractions, variances = [], []
    for _ in range(n_imputations):
        if impute == "joint":
            df["_t"], df["_by"] = impute_joint(df, rng)
        else:
            df["_t"], df["_by"] = impute_times(df, rng, impute), df[by]
        est = design.km("_t", "observed", grid, by="_by", min_at_risk=1)
        est.index = est.index.set_names(by, level=0)
        keys = groups if impute == "joint" else est.index.levels[0]
        full = est.reindex(pd.MultiIndex.from_product([keys, grid], names=[by, "t"]))
        fractions.append(full["fraction"].to_numpy() * 100)
        variances.append((full["se"].to_numpy() * 100) ** 2)
    index = full.index
    F, V = np.array(fractions), np.array(variances)
    M = n_imputations
    # ages past a curve's end are NaN in every draw; numpy warns about those
    with np.errstate(invalid="ignore", divide="ignore"), warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        Q = np.nanmean(F, axis=0)
        U = np.nanmean(V, axis=0)
        B = np.nanvar(F, axis=0, ddof=1)
        T = U + (1 + 1 / M) * B
        # Rubin's degrees of freedom, no more than the design's
        r = (1 + 1 / M) * B / U
        nu = np.where(r > 0, (M - 1) * (1 + 1 / r) ** 2, np.inf)
        nu = np.minimum(nu, design.dof)
    q = student_t.ppf(1 - (1 - conf) / 2, nu)
    se = np.sqrt(T)
    out = pd.DataFrame(
        {
            "fraction": Q,
            "sd": se,
            "low": np.clip(Q - q * se, 0, 100),
            "high": np.clip(Q + q * se, 0, 100),
        },
        index=index,
    )
    # a grid age is covered where every draw reached it
    covered_all = ~np.isnan(F).any(axis=0)
    curves = {}
    for key in index.levels[0]:
        sel = (index.get_level_values(0) == key)
        curve = out[sel].droplevel(0)
        covered = covered_all[sel]
        keep = _stable_slice(covered, curve["sd"].to_numpy(), sd_ratio, sd_floor)
        curve = curve.iloc[keep]
        if impute == "joint" and not covered.any():
            continue  # a neighbouring decade no draw reached
        curves[key] = curve[covered[keep]].rename_axis("age")
    return curves
