# A Bayesian model of first-marriage rates by cohort

Design for Task 23 on `PROJECT_BOARD.md`. Written 2026-12-02, before any of it has been tried. It is meant to be read on its own, by a reviewer who doesn't know this repository, so it starts with the data and the current method.

## Summary

This project estimates, for each birth cohort of Americans, the share who have married by each age, from the National Survey of Family Growth (NSFG). The current estimates are weighted Kaplan-Meier curves with design-based standard errors, and for the recent cycles, whose dates are published only to the year, multiple imputation of the dates within their intervals.

The proposal is a Bayesian alternative. It models the age-specific rate of first marriage (the hazard) in each cohort as a smooth curve over age, with a second-order random walk (RW2) prior on the log rate, one walk per cohort. The interval-censored dates enter the likelihood directly instead of being imputed. The RW2 implementation would come from another project, [OvertonParadox](https://github.com/AllenDowney/OvertonParadox), where it is fitted with PyMC and has a reparameterization that makes it sample well.

The things we most want a reviewer's view on are listed under [Questions for reviewers](#questions-for-reviewers). The hardest is how to use the survey weights and the clustered design in a Bayesian model.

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

Through cycle 9 the public files give dates as century months (months since January 1900), so age at first marriage is known to about a month. From cycle 10, to protect confidentiality, NCHS publishes only the respondent's age in completed years and the calendar year of the first marriage. Age at marriage is then known only within an interval up to two years wide, and the age of a never-married respondent at interview only within a one-year interval. About 23,000 women and 19,000 men have coarse dates, and they are most of the data on the youngest cohorts.

## The current method

The published estimates (`scripts/estimate_marriage.py`, `nsfg/intervals.py`, `nsfg/design.py` in this repository) are, for each cohort:

1. **Weighted Kaplan-Meier.** The survival curve for "never married by age $t$", with the final weights normalized to mean 1 within each cycle, so each cycle carries weight in proportion to its sample size.
2. **Design-based standard errors.** By Taylor linearization: the influence function of the KM estimator, totalled by PSU within strata (strata made unique by cycle), with the usual between-PSU variance formula. For 1988 and 1995, which have no design information, each respondent is treated as its own PSU, and that part of the variance is scaled up by the ratio of design to respondent-level variance measured on the cycles that do have it. This was checked against R's `survey` package to $10^{-12}$.
3. **Multiple imputation of the coarse dates.** Forty times, each coarse event or censoring time is drawn uniformly within its interval, the curve and its design-based variance are computed, and the forty are combined by Rubin's rules.
4. **A stopping rule.** Each curve stops where its standard error becomes anomalous relative to the rest of the curve (the risk set has run out), rather than ending on a few respondents.

Some current results, as percent ever married with 90% intervals: women born in the 1990s, 62.5% (58.4–66.6) by age 35; men born in the 1990s, 57.3% (52.8–61.8) by 34. The design-based intervals are 1.2 to 1.9 times as wide as those from the weighted bootstrap the project used before, which ignored the clustering.

### What it doesn't do well

- **The hazard is noisy.** KM gives the cumulative curve well, but its implied age-specific rates are noisy, and the rates are the quantity with a demographic interpretation: when in life people marry, and how that changes across cohorts.
- **Uniform imputation is a crude model of the coarse dates.** Drawing uniformly within a two-year interval ignores that the hazard changes over those two years, which it does steeply in the early twenties.
- **No borrowing.** Each cohort and each age is estimated separately, so the youngest cohorts, observed for only a few years, get wide intervals and stop early.
- **No forecast.** The curves stop at the oldest age observed. The question people ask about the youngest cohorts, what share will ever marry, can't be answered without a model of the ages not yet observed.

## The proposed model

### Hazard

Divide age into bins $a = 1, \ldots, A$, one year wide from age 10 to 50 ($A = 40$). In cohort $c$, the hazard of first marriage is constant within a bin:

$$
\lambda_{c,a} = \exp\left(\alpha_c + f_c(a)\right),
$$

where $\alpha_c$ is the cohort's mean log rate and $f_c$ is a mean-centered RW2 over age. This is a piecewise-exponential survival model: the cumulative hazard $H_c(t)$ is linear within each bin, and the survival function is $S_c(t) = \exp(-H_c(t))$. The share married by age $t$ is $1 - S_c(t)$.

A log link on a rate, rather than a logit on a discrete-time probability, makes the interval-censored likelihood below exact for intervals that don't line up with the bins.

### The RW2 prior

Each $f_c$ is the RW2 from OvertonParadox (`overton/apc.py`, function `rw2`): the second differences of $f_c$ are independent $\mathcal N(0, \sigma^2)$, with a free initial slope $v_0 \sim \mathcal N(0, s_0^2)$, and the walk is centered to mean zero so that $\alpha_c$ is identified. In the non-centered form,

$$
z \sim \mathcal N(0, I_{A-2}), \qquad f = \sigma P L z + v_0 r,
$$

where $L$ is the double-cumulative-sum map from innovations to levels, $P = I - \frac1A \mathbf 1 \mathbf 1^\top$ removes the mean, and $r$ is the mean-centered linear ramp. The prior penalizes curvature, not level or slope, so in the absence of data the log hazard continues in a straight line with growing uncertainty.

That project found the non-centered form slow under NUTS: the posterior is strongly correlated in the innovation coordinates, because a smooth shape the data pin down is a weighted sum of many innovations, and the smoothest shapes trade off against the free slope. Its fix is a change of variables that leaves the model unchanged: rotate the innovations into the eigenbasis of the walk's covariance, $w = M^+ P L z$, and split the walk's linear trend out as its own coordinate, $\beta = v_0 + \sigma a^\top w$. The walk is then $f = \sigma M_\perp w + \beta r$, with $w \sim \mathcal N(0, I)$, a flat prior on $\beta$, and $v_0$'s prior added as a potential. It cut the time per fit by 6 to 20 times, with the same posterior to Monte Carlo error. The derivation is in OvertonParadox's [`jb/rw2_reparameterization.md`](https://github.com/AllenDowney/OvertonParadox/blob/main/jb/rw2_reparameterization.md), and it covers exactly this case: a Gaussian RW2 with a free initial slope. All the walks here have the same length, so the basis is computed once.

### Sharing across cohorts

As first specified, each cohort has its own walk and its own $\alpha_c$, with the smoothing scale $\sigma$ shared by all cohorts (or one per cohort; a review question). The cohorts then share nothing but $\sigma$, and each curve is a smoothed version of what that cohort's data say.

Two alternatives to compare it with:

- **Shared shape plus deviations.** $f_c(a) = g(a) + d_c(a)$, with $g$ an RW2 common to all cohorts and each $d_c$ an RW2 with a smaller scale, constrained to sum to zero across cohorts at each age. A young cohort then borrows the shape of the hazard at older ages from the cohorts that have reached them.
- **Single-year cohorts with smoothing in both directions.** Birth year instead of birth decade, with the log hazard a smooth surface over age and birth year: an RW2 in each direction, and an interaction with a Kronecker-product precision (Knorr-Held's type IV interaction). This removes the arbitrary decade boundaries, but it is a much larger model.

The first matters most for the youngest cohorts. With independent walks, the 2000s cohort (observed to 25) is extrapolated by continuing the log hazard's slope at 20–25, when the rate of first marriage is still rising. That doesn't give a credible forecast. So with independent walks, the results would be reported only over the observed ages, as now. Any forecast would come from the shared-shape model, and it would rest on its assumption that young cohorts' hazards keep the older cohorts' shape.

### Likelihood

Respondent $i$ in cohort $c$ contributes one of three terms:

- **Married, date known to the month (cycles 3–9):** treated as an exact event time $t_i$, contributing $\lambda_{c}(t_i) S_c(t_i)$.
- **Married, date coarse (cycles 10–13):** the event lies in an interval $[l_i, u_i)$, contributing $S_c(l_i) - S_c(u_i)$.
- **Never married:** right-censored at age at interview, contributing $S_c(t_i)$; in cycles 10–13 the age is known only to lie in $[l_i, u_i)$, so the contribution is the average of $S_c$ over that interval, which has a closed form for piecewise-exponential hazards.

The intervals are the ones the current method already computes (`add_bounds` in `nsfg/intervals.py`). Unlike the imputation, this distributes each coarse event within its interval according to the model's own hazard.

For computation, the exact events and the right-censored respondents with exact ages reduce to weighted event counts and weighted exposure per cohort and bin (the Poisson form of the piecewise-exponential likelihood). The coarse respondents keep a term each, grouped by distinct cohort and interval.

### Weights and design

This is the part we are least sure of. The options:

1. **Weighted pseudo-likelihood**, $\sum_i \tilde w_i \log L_i$, with the weights normalized within cycle, as in the current method. This gives design-consistent point estimates, but its posterior is too narrow: it ignores both the variance from unequal weights and the clustering.
2. **The same, with the weights scaled down to an effective sample size**: each cycle's weights scaled to sum to $n_k / \text{deff}_k$, where the design effect combines the Kish weighting effect with the clustering ratio the current method already estimates. Simple, but one number per cycle can't be right for every age and cohort.
3. **Pseudo-posterior with a sandwich adjustment**, after Williams and Savitsky (2021): fit option 1, then rescale the posterior draws about their mean so that their covariance matches the design-based sandwich $H^{-1} J H^{-1}$. Here $H$ is the Hessian of the pseudo-log-posterior and $J$ is the design-based variance of the score, from PSU totals within strata. This repository already computes design-based variances of this form (`nsfg/design.py`), including the handling of 1988 and 1995.
4. **Model the design**: include the variables the weights depend on (race and ethnicity, age at interview, and others) in the model and post-stratify to population totals (multilevel regression and post-stratification). This is the most principled option and the most work. It needs population tables by cohort for every cycle, and the NSFG's nonresponse adjustments are not fully reproducible from the public files.

The plan is to start with option 2, move to option 3, and judge both by whether their intervals agree with the current design-based intervals over the ages where both exist. That agreement doesn't prove either one right, but a large disagreement would show something is wrong.

### Differences between cycles

A cohort is observed by several cycles, which differ in mode, questionnaire and sample design. The current method pools cycles within a cohort and assumes they measure the same thing. A cycle-level random effect on the log hazard (zero-sum across cycles) would absorb systematic differences between surveys. But a cohort observed by cycle $k$ is also observed at the ages that cycle reaches, so a cycle effect is partly confounded with real changes over calendar time. This is the age-period-cohort identification problem in a mild form. The plan is to fit without cycle effects first, then use posterior predictive checks by cohort and cycle to see whether they are needed.

### Priors

- $\alpha_c$: normal, centered near the log of a typical first-marriage rate (about $\log 0.05$ per year), with a scale wide enough to cover rates from 0.005 to 0.5.
- $\sigma$: exponential, with its scale set by prior predictive simulation so that typical draws of the hazard have one or two turning points over 40 years, not dozens.
- $v_0$: normal, as in OvertonParadox.

The prior predictive check comes before any fit to data. The prior on $\sigma$ is the one that matters most, because it controls how much the curves are smoothed and how quickly the uncertainty grows beyond the data.

## What it would produce

For each cohort, with posterior intervals:

- the age-specific first-marriage rate, as a smooth curve;
- the share ever married by each age, comparable with the current published curves;
- the median and mean age at first marriage among those who marry by 45;
- differences between cohorts in any of these, from the joint posterior;
- for the shared-shape model only, and labeled as a forecast, the share expected to have married by 40 or 45 for cohorts not yet observed at those ages.

## The same model for first births

The project also estimates age at first birth by cohort (`notebooks/agebaby_lifelines.md`), with the same coarse dates from cycle 10 (`add_birth_bounds`). The model applies unchanged, with the age-specific rate of first birth in place of first marriage. Age-specific fertility rates in the demographer's sense count all births, not only the first. That would need the pregnancy file and a model for repeated events, and it is out of scope here.

## Validation

1. **Fake data.** Simulate respondents with the real data's structure (each respondent's cohort, cycle, interview age, weight, and the coarsening rules of their cycle) from known smooth hazards, fit, and check that the posterior intervals cover the true curves at their nominal rate over repeated simulations. This tests the likelihood and the interval censoring. It doesn't test the weighting unless the simulation also makes the sample informative, which it should for at least one scenario.
2. **Agreement with the current estimates.** Over the ages where the KM curves exist, the posterior median of the share married should lie within the design-based interval, and the interval widths should be comparable. Where they disagree, find out why before trusting either one.
3. **Posterior predictive checks.** Weighted KM curves from replicated data, by cohort and by cycle within cohort, against the observed ones.
4. **Sensitivity.** The age grid (one year against three months), the prior scale on $\sigma$, the weight handling (options 1–3), the cohort structure (independent against shared shape), and cycle effects.
5. **Sampler diagnostics.** $\hat R$, effective sample size, divergences, and tree depth: OvertonParadox's slow fits showed up first as every draw hitting the maximum tree depth.

## Computation

PyMC, sampled with nutpie, as in OvertonParadox. With decade cohorts and annual bins, independent walks have about 8 × 40 = 320 parameters, and the likelihood is a sum over a few hundred cells plus a few thousand distinct coarse intervals, so a fit should take minutes. Neither PyMC nor nutpie is in this project's environment yet. The model code would go in a new module, `nsfg/hazard.py`, copying `rw2_trend_basis` and `rw2` from OvertonParadox, and their check that the two forms have the same log density, instead of importing that project.

## Questions for reviewers

1. **Weights.** Is the sandwich-adjusted pseudo-posterior (option 3) the right default for estimating a smooth curve from a clustered survey with very unequal weights? Is there a better way to combine the design-based variance with a smoothing prior, given that the prior's curvature also enters the Hessian?
2. **Smoothing scale.** Should the RW2 scale $\sigma$ be shared by all cohorts, or one per cohort? The young cohorts have little data to inform their own.
3. **Cohorts.** Decades are what the current figures use. Is it worth the size of the single-year model, with smoothing over birth year, to remove the boundaries?
4. **Forecasting.** Is a forecast of the share ever married for the youngest cohorts defensible from the shared-shape model, or does it amount to assuming the answer? If it is defensible, how should it be presented?
5. **Cycle effects.** Should differences between survey cycles be modeled, given that they are partly confounded with real change over time?
6. **Coarse censoring times.** Averaging $S_c$ over the censoring interval assumes the true age at interview is uniform within the year of age. Is that adequate, or should it come from the interview and birth dates' own distribution?
7. **Anything else.** Is a piecewise-exponential model with an RW2 on the log hazard a reasonable choice for first-marriage rates, compared with, for example, a parametric model of the age schedule of first marriage such as Coale–McNeil?

## References

- Coale, A. J., and McNeil, D. R. (1972). The distribution by age of the frequency of first marriage in a female cohort. *Journal of the American Statistical Association* 67(340), 743–749.
- Fosse, E., and Winship, C. (2019). Analyzing age-period-cohort data: a review and critique. *Annual Review of Sociology* 45, 467–492.
- Friedman, M. (1982). Piecewise exponential models for survival data with covariates. *Annals of Statistics* 10(1), 101–113.
- Gelman, A. (2007). Struggles with survey weighting and regression modeling. *Statistical Science* 22(2), 153–164.
- Kish, L. (1965). *Survey Sampling*. Wiley.
- Knorr-Held, L. (2000). Bayesian modelling of inseparable space-time variation in disease risk. *Statistics in Medicine* 19, 2555–2567.
- Rubin, D. B. (1987). *Multiple Imputation for Nonresponse in Surveys*. Wiley.
- Rue, H., and Held, L. (2005). *Gaussian Markov Random Fields: Theory and Applications*. Chapman & Hall/CRC.
- Savitsky, T. D., and Toth, D. (2016). Bayesian estimation under informative sampling. *Electronic Journal of Statistics* 10(1), 1677–1708.
- Schmid, V. J., and Held, L. (2007). Bayesian age-period-cohort modeling and prediction: BAMP. *Journal of Statistical Software* 21(8).
- Williams, M. R., and Savitsky, T. D. (2021). Uncertainty estimation for pseudo-Bayesian inference under complex sampling. *International Statistical Review* 89(1), 72–107.
