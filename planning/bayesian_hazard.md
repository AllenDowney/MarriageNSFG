# A Bayesian model of first-marriage rates by cohort

Design for Task 23 on `PROJECT_BOARD.md`. Written 2026-12-02, and revised the same day after one external review; the changes are listed in [Revisions](#revisions). Nothing in it has been tried yet. It is meant to be read on its own, by a reviewer who doesn't know this repository, so it starts with the data and the current method.

## Summary

This project estimates, for each birth cohort of Americans, the share who have married by each age, from the National Survey of Family Growth (NSFG). The current estimates are weighted Kaplan-Meier curves with design-based standard errors, and for the recent cycles, whose dates are published only to the year, multiple imputation of the dates within their intervals.

The proposal is a Bayesian alternative. It models the age-specific rate of first marriage (the hazard) in each cohort as a smooth curve over age, with a second-order random walk (RW2) prior on the log rate, one walk per cohort. The coarse dates enter the likelihood through the mechanism that produced them instead of being imputed. The RW2 implementation would come from another project, [OvertonParadox](https://github.com/AllenDowney/OvertonParadox), where it is fitted with PyMC and has a reparameterization that makes it sample well.

The work has two separate contributions, and the plan keeps them apart so that the second can't hold up the first:

1. Better estimates of past first-marriage rates from a complex survey with interval-censored dates: smooth rates, the coarse dates modeled properly, and a transparent account of where the data run out.
2. Forecasts for the cohorts not yet observed at older ages, which depend on assumptions that have to be tested by hindcasting.

The plan is in six stages (see [Plan](#plan)), with a first result that can be published after the third, before the harder problems of design-adjusted uncertainty and forecasting.

## The data

The NSFG is a national survey of the household population of the United States, run by the National Center for Health Statistics (NCHS, part of CDC). It interviews women and, since 2002, men, at ages 15 to 44 (to 49 from 2015), and asks for the dates of marriages, cohabitations, pregnancies and births. This project uses eleven cycles:

| Cycle | Years | Women | Men |
|---|---|---|---|
| 3 | 1982 | 7,969 | |
| 4 | 1988 | 8,450 | |
| 5 | 1995 | 10,847 | |
| 6 | 2002 | 7,643 | 4,928 |
| 7 | 2006–2010 | 12,279 | 10,403 |
| 8 | 2011–2013 | 5,601 | 4,815 |
| 9 | 2013–2015 | 5,699 | 4,506 |
| 10 | 2015–2017 | 5,554 | 4,540 |
| 11 | 2017–2019 | 6,141 | 5,206 |
| 12 | 2022–2023 | 5,586 | 4,371 |
| 13 | 2024–2025 | 5,782 | 4,624 |

Pooled across cycles and grouped by decade of birth, the women's data look like this (respondents with a usable age or marriage date):

| Born in | Respondents | Ever married | Ages observed | Share with coarse dates | Cycles |
|---|---|---|---|---|---|
| 1940s | 3,596 | 3,275 | 33–45 | 0% | 2 |
| 1950s | 10,622 | 8,660 | 23–46 | 0% | 4 |
| 1960s | 15,192 | 9,008 | 15–50 | 4% | 9 |
| 1970s | 18,122 | 10,376 | 15–50 | 24% | 10 |
| 1980s | 17,919 | 7,667 | 15–45 | 41% | 9 |
| 1990s | 12,086 | 2,215 | 15–35 | 59% | 7 |
| 2000s | 3,601 | 83 | 15–25 | 100% | 5 |

The men's are similar from the 1960s on, about half the size. Each cohort is seen by several cycles at different ages. The youngest cohorts are seen only at young ages, and that is where the questions of interest are: how much later, and how much less, the people born in the 1990s and 2000s are marrying.

### Design

The NSFG is a multistage area probability sample: primary sampling units (counties or groups of counties), then segments, then households, with some groups oversampled (in various cycles: Black and Hispanic respondents, and teenagers). Each respondent has a final weight that accounts for the selection probability, nonresponse and post-stratification to Census totals. The weights vary a lot; their Kish design effect within a cycle is 1.2 to 2.5. The public files give each respondent's sampling stratum and PSU (as pseudo-strata and pseudo-PSUs) from 2002 on, and for 1982. The 1988 and 1995 files give neither.

### Coarse dates

Through cycle 9 the public files give dates as century months (months since January 1900), so age at first marriage is known to about a month. From cycle 10, to protect confidentiality, NCHS publishes the month of the interview, the respondent's age at interview in completed years, and the calendar year of the first marriage, but no birth date and no month of marriage. About 23,000 women and 19,000 men have coarse dates, and they are most of the data on the youngest cohorts.

What that leaves is:

- The birth date lies in a one-year window ending at the interview date minus the completed age.
- The marriage date lies in a calendar year.
- So age at marriage, the difference, lies in an interval two years wide. If birth and marriage dates are each roughly uniform within their windows, the difference has a triangular distribution over the interval, peaked in the middle, not a uniform one.
- A never-married respondent's age at interview lies in a one-year interval.
- The birth window usually spans two calendar years, so the decade of birth is uncertain for respondents born near a decade boundary. About a fifth of the coarse respondents have a reconstructed birth year within a year of one, but when the cycles with exact dates are coarsened, only 2.4% of women and 2.7% of men land in the wrong decade (Task 24).

## Target population and retrospective sampling assumptions

The NSFG samples people who are alive, living in US households (not institutions), and in the eligible age range at the time of interview, and asks them about their past. A cohort's marriage history is therefore reconstructed from the members of that cohort who survived, stayed in or came to the US, and live in households when interviewed. The estimand this supports is the marriage history of the cohort as it is constituted at the interviews, not of everyone born in those years.

The two differ by selection on:

- Mortality: probably minor for first marriage before 45.
- Migration: likely more important. Immigrants are a growing share of the younger cohorts, and some of their marriages happened before they came. Emigrants are missing entirely.
- Institutionalization: the household population excludes, for example, people in prison, which affects young men in particular.

Where these processes are associated with marriage, the reconstructed history is biased for the birth cohort. This is true of the current Kaplan-Meier estimates as well; the Bayesian model doesn't introduce it, but the write-up should state it. If the NSFG's nativity questions are consistent enough across cycles, restricting to US-born respondents is a natural sensitivity analysis.

Pooling the cycles is a further assumption. The current method normalizes the weights to a mean of 1 within each cycle, so each cycle counts in proportion to its sample size. That treats the cycles as independent measurements of one cohort history. It is a reasonable convention, but the result is a weighted mixture of the cycles' populations. It is not a design-consistent estimate for a single national population unless the cycles agree, which is something to check (see [Differences between cycles](#differences-between-cycles)).

## The current method

The published estimates (`scripts/estimate_marriage.py`, `nsfg/intervals.py`, `nsfg/design.py` in this repository) are, for each cohort:

1. **Weighted Kaplan-Meier.** The survival curve for "never married by age $t$", with the final weights normalized to mean 1 within each cycle.
2. **Design-based standard errors.** By Taylor linearization: the influence function of the KM estimator, totalled by PSU within strata (strata made unique by cycle), with the usual between-PSU variance formula. For 1988 and 1995, which have no design information, each respondent is treated as its own PSU, and that part of the variance is scaled up by a clustering ratio: the design variance divided by the variance with respondents as PSUs, measured on the cycles that have both. Both variances use the weights, so the ratio measures clustering alone. This was checked against R's `survey` package to $10^{-12}$.
3. **Multiple imputation of the coarse dates.** Forty times, each coarse event or censoring time is drawn within its interval, the curve and its design-based variance are computed, and the forty are combined by Rubin's rules. A coarse age at marriage is drawn from the triangular distribution its two year-wide dates imply, and the age at interview uniformly within its year. (Until 2026-12-02 the age at marriage was drawn uniformly too; Task 24.)
4. **A stopping rule.** Each curve stops where its standard error becomes anomalous relative to the rest of the curve (the risk set has run out), rather than ending on a few respondents.

Some current results, as percent ever married with 90% intervals: women born in the 1990s, 61.9% (58.1–65.7) by age 35; men born in the 1990s, 57.6% (53.0–62.3) by 34. The design-based intervals are 1.2 to 1.9 times as wide as those from the weighted bootstrap the project used before, which ignored the clustering.

### What it doesn't do well

- **The hazard is noisy.** KM gives the cumulative curve well, but its implied age-specific rates are noisy, and the rates are the quantity with a demographic interpretation: when in life people marry, and how that changes across cohorts.
- **The imputation ignores the hazard.** It draws each coarse age at marriage from the distribution the coarsening implies (triangular over the two-year interval), but not from the model's hazard, which changes steeply over two years in the early twenties. Coarsening the cycles that have exact dates shows the effect is small beyond 19, but every imputation overstates the share married just before 18 by up to about a point, because it smears the step up in the rate at the 18th birthday. The triangular draw cuts that error by about 30% compared with the uniform one it replaced (Task 24).
- **No borrowing.** Each cohort and each age is estimated separately, so the youngest cohorts, observed for only a few years, get wide intervals and stop early.
- **No forecast.** The curves stop at the oldest age observed, so they can't say what share of the youngest cohorts will have married by 45.

## The proposed model

### Hazard

Divide age into bins $a = 1, \ldots, A$, one year wide from age 10 to 50 ($A = 40$). In cohort $c$, the hazard of first marriage is constant within a bin:

$$
\lambda_{c,a} = \exp\left(\alpha_c + f_c(a)\right),
$$

where $f_c$ is an RW2 over age. This is a piecewise-exponential survival model: the cumulative hazard $H_c(t)$ is linear within each bin, and the survival function is $S_c(t) = \exp(-H_c(t))$. The share married by age $t$ is $1 - S_c(t)$.

$f_c$ is anchored at a reference age, $f_c(25) = 0$, so that $\alpha_c$ is the log rate at 25, where every cohort has data. Centering $f_c$ over all of ages 10–50 instead, as OvertonParadox does, would make $\alpha_c$ an average over many ages the youngest cohorts haven't reached, and its prior a constraint on unobserved rates. Anchoring changes the meaning of the coordinates, not the efficient basis.

First-marriage rates step up at 18, presumably the age of marriage without parental consent: in the cycles with exact dates, women's first marriages go from about 150 a month at 17 years 9–11 months to 313 at 18 years 0 months, and stay at 240–300 a month. An RW2 would smooth across that jump. With annual bins whose edges fall on integer ages, the bin starting at 18 can take the jump without bending the walk much; a finer grid would need a break in the walk at 18.

At the boundaries, $S_c(10) = 1$. Three respondents report a first marriage before age 10 (one woman, two men), which are probably recording errors; they would be set aside, with the count reported. Interviews run to age 50, the upper edge of the grid.

A log link on a rate, rather than a logit on a discrete-time probability, makes the interval-censored likelihood below exact for intervals that don't line up with the bins.

### The RW2 prior

Each $f_c$ is the RW2 from OvertonParadox (`overton/apc.py`, function `rw2`): the second differences of $f_c$ are independent $\mathcal N(0, \sigma^2)$, with a free initial slope $v_0 \sim \mathcal N(0, s_0^2)$. In the non-centered form,

$$
z \sim \mathcal N(0, I_{A-2}), \qquad f = \sigma P L z + v_0 r,
$$

where $L$ is the double-cumulative-sum map from innovations to levels, $P = I - \frac1A \mathbf 1 \mathbf 1^\top$ removes the mean, and $r$ is the mean-centered linear ramp. The prior penalizes curvature, not level or slope, so in the absence of data the log hazard continues in a straight line with growing uncertainty.

That project found the non-centered form slow under NUTS: the posterior is strongly correlated in the innovation coordinates, because a smooth shape the data pin down is a weighted sum of many innovations, and the smoothest shapes trade off against the free slope. Its fix is a change of variables that leaves the model unchanged: rotate the innovations into the eigenbasis of the walk's covariance, $w = M^+ P L z$, and split the walk's linear trend out as its own coordinate, $\beta = v_0 + \sigma a^\top w$. The walk is then $f = \sigma M_\perp w + \beta r$, with $w \sim \mathcal N(0, I)$, a flat prior on $\beta$, and $v_0$'s prior added as a potential. It cut the time per fit by 6 to 20 times, with the same posterior to Monte Carlo error. The derivation is in OvertonParadox's [`jb/rw2_reparameterization.md`](https://github.com/AllenDowney/OvertonParadox/blob/main/jb/rw2_reparameterization.md), and it covers exactly this case: a Gaussian RW2 with a free initial slope. All the walks here have the same length, so the basis is computed once.

The smoothing scale $\sigma$ is shared by all cohorts, separately for women and men. The information about curvature varies enormously across cohorts, and a separate $\sigma$ for a cohort observed for ten years would be poorly identified. If posterior predictive checks show real differences in smoothness, the next step is a hierarchical scale, $\log \sigma_c \sim \mathcal N(\mu_\sigma, \tau_\sigma^2)$.

The RW2 is a discretized integrated Wiener process, so its innovation scale depends on the bin width: $\sigma_\Delta = \kappa \Delta^{3/2}$ for bins $\Delta$ years wide. The prior is set on $\kappa$, and the initial slope's prior in log rate per year, so that changing the grid (annual against quarterly bins) doesn't silently change the smoothness prior.

### Likelihood

Respondent $i$ in cohort $c$ contributes one of four terms:

- **Married, date known to the month (cycles 3–9):** treated as an exact event time $t_i$, contributing $\lambda_c(t_i) S_c(t_i)$.
- **Never married, age known to the month (cycles 3–9):** right-censored at $t_i$, contributing $S_c(t_i)$.
- **Married, date coarse (cycles 10–13):** write the birth date as $B_i + b$, where $B_i$ is the start of the one-year window the interview date and completed age allow and $b$, uniform on $[0, 1)$, is the unknown offset within it; the marriage is in calendar year $[Y_i, Y_i + 1)$. Given $b$, age at marriage lies in the one-year interval $[Y_i - B_i - b,\ Y_i + 1 - B_i - b)$, and the contribution is the average over $b$:
  $$
  L_i = \int_0^1 \left[ S_{c(b)}(Y_i - B_i - b) - S_{c(b)}(Y_i + 1 - B_i - b) \right] db.
  $$
  The triangular shape over the two-year interval comes out of this integral. Taking $S(l) - S(u)$ over the whole two-year interval would instead treat it all as equally possible. The marriage also can't follow the interview, which truncates the marriage window when it is the interview year. Where the window of $b$ crosses a decade boundary, the cohort $c(b)$ changes inside the integral.
- **Never married, age coarse (cycles 10–13):** the same birth offset puts the age at interview in a one-year interval, and the contribution is the average of $S_{c(b)}$ over it, which has a closed form for piecewise-exponential hazards.

The integral over $b$ can be done exactly (the hazard is piecewise constant) or on a grid of twelve monthly offsets; either is cheap. Whether all this matters, compared with the simple two-year interval, is an empirical question that the coarsening experiment answers (see [Validation](#validation)).

For numerical stability, an interval term is computed as $\log L = -H(l) + \operatorname{log1mexp}(H(u) - H(l))$ rather than by subtracting survival probabilities, and the integrated survival uses `expm1`.

For computation, the exact events and exact censorings reduce to weighted event counts and weighted exposure per cohort and bin (the Poisson form of the piecewise-exponential likelihood), and the coarse respondents group by their distinct combinations of interview month, age and marriage year. The fit uses these aggregates, but the code keeps the mapping back to respondents, because the design-based score variance is computed from PSU totals of respondent-level scores.

### Sharing across cohorts

The first model has independent walks: each cohort has its own $\alpha_c$ and $f_c$, and they share only $\sigma$. Each curve is then a smoothed version of what that cohort's data say. With independent walks, the 2000s cohort (observed to 25) would be extrapolated by continuing the log hazard's slope at 20–25, when the rate of first marriage is still rising, which is not a credible forecast. So with independent walks, results are reported only over the ages the data support (see [Where the data run out](#where-the-data-run-out)).

Models that share information across cohorts, to compare later:

- **A shifted common schedule.** $\log \lambda_c(a) = \alpha_c + g(a - \delta_c)$, with $g$ a common RW2 age schedule, $\delta_c$ a cohort's shift in timing, and $\alpha_c$ its change in level. This separates the two demographic stories, marriage delayed ($\delta_c$) and marriage forgone ($\alpha_c$), and so may forecast better than a purely descriptive model. It needs identifying constraints (for example $\delta$ and $\alpha$ zero for a reference cohort), and evaluating $g$ between grid points, by interpolation. It would be fitted first without deviations, then with a deviation term $d_c(a)$ if the checks call for it. It is close in spirit to the Coale–McNeil model, which describes a cohort's first-marriage schedule by its level, timing and spread.
- **A shared shape plus deviations.** $f_c(a) = g(a) + d_c(a)$, with $d_c$ RW2s with a smaller scale, summing to zero across cohorts at each age. The RW2 doesn't penalize a deviation's linear trend, so the deviations' slopes need their own shrinkage. Without it, a young cohort can still extrapolate a steep trend.
- **Smoothing across adjacent cohorts.** Keep decade cohorts, but give the cohort parameters ($\alpha_c$, $\delta_c$, or the deviations) an RW prior over cohorts, so the 1980s inform the 1990s more than the 1940s do. This captures much of the next option at a fraction of its cost.
- **Single-year cohorts with smoothing in both directions.** Birth year instead of decade, with the log hazard a smooth surface over age and birth year (RW2 in each direction and a Kronecker-product interaction, Knorr-Held's type IV). This removes the decade boundaries, but it is a much larger model and the lowest priority.

### Weights and design

There are three separate goals here, and their solutions interact:

1. Correcting the point estimates for unequal selection probabilities (the weights).
2. Getting the sampling variability right under the clustered design.
3. Regularizing the estimates with prior knowledge that marriage rates are smooth in age.

The first two are survey-statistics problems and the third is a Bayesian one.

The first stage fits two versions side by side:

- **Weighted pseudo-likelihood**, $\sum_i \tilde w_i \log L_i$, with the weights normalized within cycle as in the current method. Its posterior is too narrow: it ignores the variance from unequal weights and the clustering.
- **The same with the weights scaled to an effective sample size**: each cycle's weights scaled to sum to $n_k / \text{deff}_k$, with $\text{deff}_k$ the Kish weighting effect times the clustering ratio. These measure different things (see the current method, step 2), so this doesn't count the unequal weighting twice. One number per cycle can't be right for every age and cohort, but it is simple and easy to compare.

Scaling the weights changes more than the interval widths: it changes how much the prior counts against the data, so it can change the fitted shape and the posterior of $\sigma$. The difference between the two fits shows how much.

Design-adjusted uncertainty is a separate stage, treated as a methodological question rather than a solved one. The obvious candidate, rescaling the posterior draws so their covariance matches the design-based sandwich (Williams and Savitsky 2021), is risky here. Let $H_L$ and $H_P$ be the negative Hessians of the weighted log-likelihood and the log prior, and $J$ the design-based covariance of the likelihood score. The sandwich $(H_L + H_P)^{-1} J (H_L + H_P)^{-1}$ describes the repeated-sampling variability of a regularized estimator. In a direction the data say almost nothing about, $J$ is nearly zero, so the sandwich variance goes to zero there. That is exactly where the posterior should keep the prior's uncertainty: sparse ages, ages with no data, and the youngest cohorts, where the model is supposed to help most.

The candidate to investigate instead adjusts only the likelihood's information. In a Gaussian approximation, the design-adjusted likelihood information is the Godambe information $G_L = H_L J^{-1} H_L$, and the regularized covariance is $(G_L + H_P)^{-1}$. That keeps the prior's uncertainty in directions without data. The same idea, adjusting a misspecified likelihood's curvature before combining it with a prior, has been used for composite likelihoods (Chandler and Bate 2007; Ribatet, Cooley and Davison 2012). It isn't a drop-in solution:

- $J$ comes from PSU score totals centered within strata, so its rank is bounded by the design degrees of freedom, roughly the number of PSUs minus the number of strata in each cycle. With hundreds of hazard parameters, $J$ may be singular. Before anything else, compute the design degrees of freedom overall and by cohort, the eigenvalues of $J$, and their sensitivity to how 1988 and 1995 (no design information) are treated.
- Doing the adjustment on a few estimands that matter (shares married at selected ages, rates in age bands), rather than on the whole parameter vector, may be more stable.
- The hyperparameters, the choice of coordinates, and the effect on the posterior mean all need attention.

Modeling the design (multilevel regression and post-stratification on the variables the weights depend on) remains the most principled option. It is also the most work, because it needs population tables by cohort for every cycle and the NSFG's nonresponse adjustments can't be reproduced from the public files. It is out of scope for now.

### Differences between cycles

A cohort is observed by several cycles, which differ in mode, questionnaire and sample design. The survey cycle is when a respondent reports a marriage history, which is not when the marriages happened. A marriage at 22 in 1992 can be reported in 1995, 2002 or 2006–2010. So differences in how cycles report the same history can, to a degree, be told apart from real change over time, and this is not the usual age-period-cohort identification problem.

Before modeling anything, compare the cumulative share married, by cohort, across the cycles that observe the same ages. Persistent differences could come from recall, question wording, survey mode, population composition, or the retrospective selection above, and a multiplicative cycle effect on the whole hazard would be the right model for only some of these. Cycle effects are a sensitivity analysis, not an automatic correction.

### Priors

- $\alpha_c$, the log rate at 25: normal, centered near the log of a typical first-marriage rate at that age, with a scale wide enough to cover rates from about 0.01 to 0.5 per year.
- $\kappa$, the RW2 scale: exponential.
- $v_0$, the initial slope: normal. For interpolation $\kappa$ matters most, but for extrapolation the slope prior matters as much, because the RW2 is an integrated random walk whose uncertainty grows quickly away from the data, and exponentiating the log hazard amplifies it.

The prior predictive check comes before any fit, and it looks at demographic quantities, not just at whether the hazard curves look smooth: the share married by 18, 25, 35 and 45; the age and height of the peak hazard; the distribution of age at marriage; and the probability of implausibly large rates at very young or old ages. A smooth hazard curve can still imply an absurd distribution of marriage ages.

## Where the data run out

The current stopping rule is written down in advance, but it is based on the curve's own standard error. In a Bayesian model that won't do, because a strong prior can give narrow intervals at ages with no data at all. Instead, for each cohort and age, report the empirical support:

- weighted exposure;
- the number of first marriages observed;
- the effective size of the risk set;
- the number of PSUs contributing, or the design degrees of freedom.

For independent walks, the published range ends where the support falls below a minimum fixed in advance. For a forecasting model, the ages beyond it are shown, and marked as extrapolation.

## What it would produce

For each cohort, with posterior intervals:

- the age-specific first-marriage rate, as a smooth curve;
- the share married by each age, comparable with the current published curves;
- the median and mean age at first marriage among those married by 45, always reported next to the share married by 45. A cohort that marries less can have a younger mean age at marriage, if the people who would have married late don't marry by 45;
- differences between cohorts in any of these, from the joint posterior;
- for the models that share across cohorts, and only if the hindcasts justify it, forecasts of the share married by 40 or 45 for cohorts not yet observed at those ages.

The forecast is of the share married by 45, not the share who will ever marry. The model ends at 50, and a lifetime probability would need assumptions about the tail, such as a cure-fraction model.

## Forecasting

A forecast for the youngest cohorts is only as good as the assumption that carries the hazard past the observed ages, so that assumption has to be tested, not argued for. The data allow it: older cohorts can be treated as if they were young.

- **Age holdout:** censor a target cohort's histories at a chosen age (for example, the 1970s and 1980s cohorts at 25), fit, and compare the forecast through 40 or 45 with what was observed.
- **Historical holdout:** drop every survey cycle after a given date, so the model knows only what was known then. This is the realistic test, because it also keeps later information out of the common age schedule.

Candidates: independent walks, shared shape plus deviations, the shifted common schedule, and Coale–McNeil as a parametric benchmark. Score them on bias, prediction error and interval coverage at several ages.

In the figures, the estimates over observed ages and the forecasts are drawn differently (solid and dashed, or different shading). The forecasts are also shown under more than one forecasting model, because the uncertainty within one model doesn't include the uncertainty about which model is right.

## Validation

| Experiment | What it tests |
|---|---|
| Fixed design, simulated event times | The likelihood and its implementation |
| Simulation-based calibration under the prior | The Bayesian computation |
| Coarsening the exact-date cycles by the cycle-10 rules | The coarse-date likelihood, and how much information the coarsening loses |
| Repeated sampling from a simulated finite population | Design-adjusted uncertainty |
| Hazards outside the prior's family | Smoothing bias and robustness |
| Historical holdout | Forecasting |

The coarsening experiment comes first, because it is cheap and uses the real joint distribution of birth, marriage and interview dates and weights. Cycles 3–9 have month-level dates. Coarsen them as NCHS coarsens cycles 10–13, then compare three estimates with the one from the real dates: multiple imputation (the current method), the simple two-year interval likelihood, and the birth-offset likelihood above. Task 24 has already done this for the imputation, and `scripts/check_coarsening.py` can be extended to the likelihoods.

The finite-population simulation has to reproduce what makes design-based uncertainty necessary. Generate a population with marriage rates that vary across clusters and demographic groups, sample it with unequal inclusion probabilities, and compute weights. Simulating independent event times for the real respondents with their real weights would not do that. Include scenarios where the hazards are correctly specified but the sampling is informative, and where the hazards are misspecified.

Comparing with the current Kaplan-Meier estimates is a diagnostic, not a pass/fail test. A smoothed estimator is meant to differ from an unsmoothed one, and across dozens of ages and several cohorts some pointwise differences beyond a nominal interval are expected. Large or systematic differences need explaining.

Also: posterior predictive checks (weighted KM curves from replicated data, by cohort and by cycle within cohort, against the observed ones); sensitivity to the age grid, the priors, the weight handling, the cohort structure and cycle effects; and sampler diagnostics ($\hat R$, effective sample size, divergences, and tree depth: OvertonParadox's slow fits first showed up as every draw hitting the maximum tree depth).

## The same model for first births

The project also estimates age at first birth by cohort (`notebooks/agebaby_lifelines.md`). The same machinery applies, with two differences. First, NCHS publishes the age at first birth itself in completed years from cycle 10, so its interval is one year and the birth-offset integral isn't needed. Second, the priors and the extrapolation need rethinking: first-birth rates at older ages are bounded by biology in a way first-marriage rates are not. Age-specific fertility rates in the demographer's sense count all births, which would need the pregnancy file and a model for repeated events; that is out of scope.

## Computation

PyMC, sampled with nutpie, as in OvertonParadox. With decade cohorts and annual bins, independent walks have about 8 × 40 = 320 parameters, and the likelihood is a sum over a few hundred cells plus a few thousand coarse groups, so a fit should take minutes. Neither PyMC nor nutpie is in this project's environment yet. The model code would go in a new module, `nsfg/hazard.py`, copying `rw2_trend_basis` and `rw2` from OvertonParadox instead of importing that project. Besides OvertonParadox's check that the two forms have the same log density, test that they have the same prior covariance and gradients, and the same posterior on a small survival example.

## Plan

Each stage produces something useful even if a later one turns out to be hard.

1. **The likelihood.** The piecewise-exponential likelihood, the aggregation, the coarse-date terms and their numerical stability. Tests against known solutions, and the coarsening experiment on cycles 3–9.
2. **Independent cohort models.** The RW2 with the reparameterization, the prior predictive checks, a shared $\sigma$ by sex, fitted with both the normalized and the effective-sample-size weights.
3. **Descriptive validation.** Comparison with the KM estimates, cycle discrepancies, the support thresholds, sensitivity to priors and grids. The first result that could be published.
4. **Design-adjusted uncertainty.** The finite-population simulation, the score covariance and its rank, the curvature-adjusted likelihood, interval calibration.
5. **Cohort models that share information.** The shifted schedule, adjacent-cohort smoothing, shared shape plus deviations, and the hindcasts. The second result that could be published, if the hindcasts justify forecasting.
6. **Extensions.** Single-year cohorts, first births, and reusable components.

## Questions for reviewers

1. **Design-adjusted uncertainty with a smoothing prior.** Is the Godambe-adjusted likelihood plus the prior the right construction, and in which coordinates should the adjustment be made? How should a rank-deficient score covariance be handled: by adjusting only a few chosen estimands, or by a reduced-rank $J$?
2. **The target population.** Is restricting to US-born respondents a reasonable sensitivity analysis for migration, or is there a better way to bound its effect on reconstructed cohort histories?
3. **The shifted schedule.** What identifying constraints make $\alpha_c$ and $\delta_c$ interpretable, and is a common RW2 schedule flexible enough, or should the spread of the schedule also vary by cohort, as it does in Coale–McNeil?
4. **The support threshold.** What minimum support should end a published curve, and should it be stated in exposure, events, or design degrees of freedom?

## Revisions

Revised 2026-12-02 after one external review. The main changes:

- Survey weights: the plan no longer treats the sandwich adjustment as the eventual default. It would remove prior uncertainty where the data are thin. Design-adjusted uncertainty is now its own stage, with a curvature-adjusted likelihood as the candidate and the rank of the score covariance as the first thing to check. The first fits use normalized and effective-sample-size weights side by side.
- A new section on the target population and the assumptions behind retrospective histories and pooled cycles. "Design-consistent" was too strong.
- The coarse-date likelihood now follows the coarsening mechanism: an integral over the unknown birth date, which gives the triangular distribution of age at marriage and the uncertain cohort membership. It is tested by coarsening the cycles with exact dates, which also tests the current method (Task 24).
- The intercept is anchored at age 25; $\sigma$ is shared by sex; the RW2 scale is defined per year so grids can be compared; prior predictive checks are on demographic quantities; the slope prior's role in extrapolation is noted.
- The shifted common schedule and smoothing across adjacent cohorts are added, and deviations get explicit slope shrinkage.
- Forecasts now require hindcasts (age and historical holdouts) and are framed as the share married by 45.
- Cycle effects are distinguished from period effects, and start as a sensitivity analysis after comparing overlapping histories.
- Agreement with Kaplan-Meier is a diagnostic, not a pass/fail test; validation is a set of distinct experiments; the stopping rule is replaced by reported empirical support.
- Implementation details: `log1mexp`, a mapping from aggregates back to respondents, age boundaries, and further tests of the copied RW2.
- The plan is now in six stages, with two points where results could be published.

## References

- Chandler, R. E., and Bate, S. (2007). Inference for clustered data using the independence loglikelihood. *Biometrika* 94(1), 167–183.
- Coale, A. J., and McNeil, D. R. (1972). The distribution by age of the frequency of first marriage in a female cohort. *Journal of the American Statistical Association* 67(340), 743–749.
- Fosse, E., and Winship, C. (2019). Analyzing age-period-cohort data: a review and critique. *Annual Review of Sociology* 45, 467–492.
- Friedman, M. (1982). Piecewise exponential models for survival data with covariates. *Annals of Statistics* 10(1), 101–113.
- Gelman, A. (2007). Struggles with survey weighting and regression modeling. *Statistical Science* 22(2), 153–164.
- Kish, L. (1965). *Survey Sampling*. Wiley.
- Knorr-Held, L. (2000). Bayesian modelling of inseparable space-time variation in disease risk. *Statistics in Medicine* 19, 2555–2567.
- Ribatet, M., Cooley, D., and Davison, A. C. (2012). Bayesian inference from composite likelihoods, with an application to spatial extremes. *Statistica Sinica* 22, 813–845.
- Rubin, D. B. (1987). *Multiple Imputation for Nonresponse in Surveys*. Wiley.
- Rue, H., and Held, L. (2005). *Gaussian Markov Random Fields: Theory and Applications*. Chapman & Hall/CRC.
- Savitsky, T. D., and Toth, D. (2016). Bayesian estimation under informative sampling. *Electronic Journal of Statistics* 10(1), 1677–1708.
- Schmid, V. J., and Held, L. (2007). Bayesian age-period-cohort modeling and prediction: BAMP. *Journal of Statistical Software* 21(8).
- Williams, M. R., and Savitsky, T. D. (2021). Uncertainty estimation for pseudo-Bayesian inference under complex sampling. *International Statistical Review* 89(1), 72–107.
