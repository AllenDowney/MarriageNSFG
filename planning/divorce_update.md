# Updating the divorce analysis

Design for Task 25 on `PROJECT_BOARD.md`. Written 2026-12-02 from a review of the 2017 analysis (`notebooks/archive/divorce.md`) and of what the current pipeline and data provide, and revised the same day after one external review; the changes are listed in [Revisions](#revisions). Nothing in it has been built yet.

## Summary

The divorce analysis is from 2017, doesn't run, and has problems beyond its age: its event and its duration measured different things, it ignored the survey design, and it covered only 2002–2017. Bringing it up to date is more than passing a new outcome through the marriage analysis's pipeline. Divorce adds two statistical problems that first marriage doesn't have:

1. **Selection by the survey's age limits.** The NSFG interviews people up to 44 (49 from 2015), so long marriage durations are observed only for people who married young. Age at marriage is the strongest known predictor of divorce, so the risk set at long durations is not a random sample of the marriages that reached them.
2. **Competing risks.** A first marriage can end in separation or divorce, or in widowhood. The quantity readers want is the share that ended in separation or divorce, which is a cumulative incidence, not one minus a Kaplan-Meier curve.

The data side also needs work first: three variables changed meaning across releases or were missing. pdt-nsfg fixed two of them (#9, #10) in data release data-2026-12-02, which this repo now uses.

## The 2017 analysis

Written in January 2017 (commits 600babe, 88ddc48), later extended to the 2015–2017 cycle, and archived unmaintained in the Task 1 reorganization. It estimated, for each decade of birth, the share of first marriages still intact by years since the wedding, for women, men, and both together.

- **Data:** women from 2002, 2006–2010, 2011–2013, 2013–2015 and 2015–2017; men from 2006–2010, 2011–2013 and 2013–2015.
- **Duration:** NCHS's recode MAR1DISS, months from the first marriage to its dissolution or to the interview, for every respondent.
- **Event:** `divorced` (MAREND01 = 1). A marriage that ended in separation without a divorce, or in widowhood, was censored at MAR1DISS.
- **Estimator:** the old resample-by-weight bootstrap with Think Stats' hazard-function code, plotted as the median and an interval of the resampled curves.
- **Adjustments tried:** propensity matching on age at first marriage to the 1980s cohort, and an `error_rate` perturbation.
- **Outputs:** fraction still married by duration (0–30 years) by birth cohort, and table rows at 6 or 7, 16 and 26 years. The notebook's own notes say it didn't account for the sampling weights or age at marriage, and was "vulnerable to small errors in tail".

None of it runs now: `thinkstats2` and the old estimation and reader functions have been removed from the package. Its results weren't kept, so the only comparison with it is to re-derive its choices with the new estimator.

## Findings from the review

These affect the current extracts, whether or not the update goes ahead.

1. **Men's `mar1diss` mixes units** (pdt-nsfg #9). From 2015–2017 NCHS publishes men's MAR1DISS in five categories (1 = 0–12 months, 2 = 13–24, 3 = 25–36, 4 = 37–48, 5 = more than 4 years) under the name that held months before. `MaleMarriageData.mar1diss` holds months for 2006–2015 and codes 1–5 after. Nothing uses it yet. pdt-nsfg now marks the change and `load` gives a caution when it stacks the two, but still returns one column, so the analysis must choose releases or recode the months to the five categories.
2. **Women's `cmdivorcx` changes meaning at cycle 10.** Through cycle 9 it is the legal divorce date (`first_divorce_date`). From cycle 10 `read_female` fills it from MARDIS01, which NCHS defines as the earlier of the divorce and the date the couple stopped living together. It should stop being filled from MARDIS01; a column for the end of the marriage in practice is a different column.
3. **The 2017 event and duration disagreed.** MAR1DISS runs to MARDIS01, the earlier of separation and divorce. So a divorced woman's duration ran to her separation, while a woman separated but not yet divorced was censored at hers: two identical separations were classed differently depending on whether the divorce happened before the interview.
4. **Women lose MAR1DISS from 2015.** The duration has to come from the marriage and dissolution dates, both years in those cycles.
5. **pdt-nsfg had no men's MARDIS01** (pdt-nsfg #10), though NCHS's 2022–2023 male codebook has it (416 men). It is now in every male release from 2002 and in `MaleMarriageData.mardis01`, a century month through 2013–2015 and a year after. Its counts match the men's end codes in every cycle except 2002, where 129 men have a date but no MARREND4; that is for the comparison of end codes in stage 1.
6. **No widowhood date found for 1982–1995.** pdt-nsfg's metadata has the type of dissolution (1982 F18_1, 1988 F23M1, 1995 MAREND01), the divorce date and the separation date for the first husband, but no date of the husband's death. 1982 and 1988 skip from the type question (F18_1, F23M1) to the divorce date, so there may be a death-date variable in the files that pdt-nsfg doesn't carry. To check against the codebooks.

## What the data provide

First marriages in the current extracts, by decade of marriage:

| Married in | Women | Ended in divorce or separation | Widowed | Longest followed | Coarse dates |
|---|---|---|---|---|---|
| 1960s | 2,996 | 1,349 | 136 | 30 years | 0% |
| 1970s | 7,088 | 2,933 | 140 | 31 | 0% |
| 1980s | 7,820 | 2,880 | 109 | 36 | 4% |
| 1990s | 8,569 | 3,415 | 132 | 33 | 18% |
| 2000s | 8,991 | 2,872 | 102 | 26 | 40% |
| 2010s | 5,001 | 924 | 36 | 16 | 83% |
| 2020s | 798 | 42 | 3 | 6 | 100% |

Men, from 2002 only: 4,126 first marriages in the 1990s (1,868 ended), 6,280 in the 2000s (1,863), 3,602 in the 2010s (588). The widowed shares are of marriages sampled, by interview; they aren't cumulative incidences.

The first stage of the work is to replace this with a full availability matrix, by cycle and sex, of what each needed fact rests on and at what precision. What is known so far:

| Needed | Women | Men |
|---|---|---|
| First marriage date | month to 2013–2015, year after | month to 2013–2015, year after |
| How it ended | every cycle | 2002 (MARREND4, recoded), 2006 on |
| Separation date | 1982–1995 | to check |
| Legal divorce date | 1982 to 2013–2015 | 2002 to 2013–2015 (CMDIVW) |
| End in practice (MARDIS01) | month 2002 to 2013–2015, year after | month 2002 to 2013–2015, year after |
| Widowhood date | MARDIS01 from 2002; 1982–1995 unknown | to check |
| Duration (MAR1DISS) | months 2002 to 2013–2015 | months 2006 to 2013–2015, categories after |
| Interview date | month | month |

Men's and women's codes for how the marriage ended also need checking against each other, rather than assuming MAREND01 and the recoded MARREND4 agree. A male cycle that can't support the primary event definition is left out of the primary analysis, with the reason given, rather than filled in with legal divorce.

## Estimands

### The event

The primary event is the end of the first marriage in practice: the earlier of separation and divorce, which is what MARDIS01 records from 2002 and what can be built for 1982–1995 from the separation and divorce dates. It is the only definition available in every cycle, and the 2017 inconsistency (finding 3) can't arise. Figures are labeled "percent of first marriages that ended in separation or divorce, by years since the wedding", not "divorce rate", which readers take for legal divorce or an annual rate.

Two things to check before committing:

- **Reconciliation.** Whether the separation dates are the final separation or the first, and whether NCHS's instruments treat a separation followed by reconciliation as an end. The early cycles' variables are specific to the first husband ("R and first husband stopped living together"); whether they and MARDIS01 measure the same separation needs the questionnaires.
- **Comparability.** Legal divorce alone, through 2013–2015, as a secondary analysis, for comparison with other research and to measure how much the definition matters.

### Competing risks

At any duration a first marriage is intact, ended by separation or divorce, or ended by widowhood, and the interview censors it. With cause-specific hazards $\lambda_D$ and $\lambda_W$, the probability of being intact is $S(t) = \exp(-H_D(t) - H_W(t))$, and the cumulative incidence of dissolution is

$$
F_D(t) = \int_0^t S(u)\,\lambda_D(u)\,du,
$$

with $S + F_D + F_W = 1$. The primary estimate is $F_D$, by the Aalen–Johansen estimator. One minus Kaplan-Meier with widowhood censored estimates a net probability from the cause-specific hazard, whose reading as "what would happen without widowhood" needs further assumptions. Both are computed at first, and the difference reported; if it is negligible, that is worth saying.

### Grouping and age at marriage

Three time scales are tied together: marriage year = birth year + age at marriage; calendar year = marriage year + duration; attained age = age at marriage + duration. Grouping by decade of marriage describes the marriages that began in a period; grouping by decade of birth describes a generation. Decade of marriage is the primary grouping, and birth decade a secondary view that connects with the first-marriage analysis and the 2017 work.

Age at marriage is part of the primary strategy, not a secondary explanation, for two reasons: the selection problem below, and because changes in it are part of the story. Three estimates, each answering its own question:

| Estimate | Question |
|---|---|
| Marginal cumulative incidence | How often did marriages in this cohort end, at the ages people actually married? |
| Age-specific cumulative incidence | How did dissolution change among people who married at similar ages? |
| Age-standardized cumulative incidence | How would cohorts differ with the same distribution of age at marriage? |

Bands of age at marriage: under 20, 20–24, 25–29, 30 and over. Standardization averages the age-specific curves with a fixed reference distribution, $F_c^{\text{std}}(t) = \sum_a \pi_a F_{c,a}(t)$, with $\pi$ the pooled distribution across cohorts rather than one cohort's. Its design-based variance keeps the covariance between the age-specific estimates, which share PSUs. A standardized curve extends only to durations where every band with positive weight has adequate support; beyond that, standardization becomes extrapolation. If that shortens the reporting range a lot, that's a finding.

Decades of marriage are coarse at the young end: the 2020s cohort holds marriages from the first half of the decade, and its longest durations come only from its earliest marriages, as do the 2010s' to a lesser degree. Decades stay for presentation, with a check of sensitivity to marriage year within the decade.

## Selection by the survey's age limits

The NSFG interviews people aged 15–44 (15–49 from 2015). A marriage is observed at duration $t$ only if the respondent was still within the age limit at an interview at least $t$ years after the wedding, which requires an age at marriage of at most 44 (or 49) minus $t$. Two women married in 1990, one at 19 and one at 31: by the 2006–2010 survey the first is 35–39 and in scope, with 16–20 years of marriage observed; the second is 47–51 and out of scope. At long durations the risk set is made of people who married young, and they have higher dissolution rates. Pooled Kaplan-Meier or Aalen–Johansen then assumes censoring independent of the outcome when it isn't. Weights don't fix this, because people outside the age range have no chance of selection in that cycle. And the change of the limit to 49 in 2015 changes the follow-up available for a given age at marriage between cycles.

Before any curves: a diagnostic of the distribution of age at marriage among the marriages at risk at each duration, by marriage cohort and survey cycle. Estimating within bands of age at marriage removes most of this selection (within a band, the age limit is close to a fixed censoring duration), which is the main reason the age-specific estimates are primary. The rest of the retrospective selection, from migration, mortality and changes in the household population (as in the first-marriage plan, Task 23), remains and is stated.

## Coarse dates

From cycle 10 the marriage and its end are both known only to the year, and the interview to the month; the respondent's age is in completed years. One unknown marriage date enters several derived quantities: the duration, the time from marriage to interview, the age at marriage, and through it the age band. Imputing each quantity separately can make a record inconsistent, so the imputation draws the underlying dates jointly, subject to every published constraint, and derives the quantities from them. That generalizes `impute_joint` from Task 24 into a reusable component of `nsfg/intervals.py`, rather than another duration-specific function.

Constraints and the cases the tests cover:

| Case | Required behavior |
|---|---|
| Marriage and dissolution in the same year | A nonnegative duration: the draw is conditioned on the marriage preceding the end, which changes the distribution from the triangle |
| Dissolution in the interview year | No later than the interview |
| Men's MAR1DISS category | Duration within the category |
| Age at marriage near a band boundary | Band membership varies with the draw |
| Month-level dates | Zero-month durations treated consistently |
| Conflicting information | Flagged and counted, not silently clipped |

The triangular shape, here as in Task 24, is a working assumption about dates within their published years, not a property shown for the real conditional distribution. The coarsening experiment tests it.

## Validation

The coarsening experiment is a prerequisite for publishing anything from the cycles with coarse dates. Coarsen the 2002–2013 marriage and dissolution dates by the 2015 rules (`scripts/check_coarsening.py`, extended), and compare, against the real dates:

| Method | Role |
|---|---|
| Real month-level dates | Reference |
| Midpoint of the interval | Simple baseline |
| Uniform duration draw | Baseline |
| Triangular duration draw | Task 24's method |
| Joint constrained date draw | Proposed |

Errors are examined at durations of six months, one, two, five and ten years and beyond, since a two-year interval is large next to a short duration, and for the age-specific and standardized estimates as well as the marginal ones.

Coarsening is deterministic: the published year and age are functions of the real dates, so coarsening the same data again gives the same result, and a single run shows bias but not whether Rubin's rules give calibrated intervals. Calibration needs variation in the sample: coarsen bootstrap resamples of PSUs, or simulate.

For the Aalen–Johansen estimator: synthetic tests with constant cause-specific hazards, where the truth is $F_D(t) = \frac{\lambda_D}{\lambda_D + \lambda_W}\left(1 - e^{-(\lambda_D + \lambda_W) t}\right)$; and a reference for the design-based variance. R's `survey` package has no competing-risk estimator, so agreement of a weighted point estimate with `survival::survfit` (multi-state, with weights) checks only the point estimate. The variance can be checked against replicate weights (`survey::svrepdesign` with `withReplicates` around the multi-state `survfit`) or against our own jackknife over PSUs.

## Where the data run out

The 2020s cohort is shown, but only over durations with adequate support; early dissolution is an outcome in its own right, and there is no reason to wait for ten years of follow-up. For each marriage cohort and duration, report: marriages at risk, unweighted and weighted; the effective risk-set size; dissolutions observed; contributing PSUs and survey cycles; and the distribution of age and year at marriage. The published range follows from these, by rules fixed in advance, with `_stable_slice` as a supplement rather than the rule.

The summary table, with cells left blank where the support isn't there:

| Married in | 2 years | 5 years | 10 years | 20 years |
|---|---|---|---|---|
| 1980s | | | | |
| 1990s | | | | |
| 2000s | | | | if supported |
| 2010s | | | if supported | |
| 2020s | if supported | if supported | | |

## Plan

1. **Data semantics and availability.** pdt-nsfg #9 and #10 (fixed, data-2026-12-02); stop filling `cmdivorcx` from MARDIS01, with a separate column for the end in practice; the separation and widowhood definitions (finding 6 and the reconciliation question); men's and women's end codes compared; feasibility checks (end after marriage, no later than interview). Deliverable: corrected extracts, in their own commit with the hash comparison, and the availability matrix.
2. **Selection and support.** The age-at-marriage composition of the risk sets by duration, marriage cohort and cycle, and the support measures. Deliverable: the diagnostics that set the estimation and reporting strategy.
3. **Date imputation.** Joint constrained draws in `nsfg/intervals.py`, tested on the cases above, and the coarsening experiment against the alternatives.
4. **Competing risks.** Weighted Aalen–Johansen with design-based variance in `nsfg/design.py`, tested on constant hazards, against `survfit`, and against replicate-weight or jackknife variances; compared with censored Kaplan-Meier.
5. **Estimates.** Marginal, age-specific and age-standardized cumulative incidence by decade of marriage, women and men, with the support limits; `scripts/estimate_divorce.py`, figures in `figures/`, and `notebooks/divorce.md` replacing the archived notebook, which stays as a record. The first result that could be published.
6. **Secondary analyses.** Legal divorce through 2013–2015; birth cohorts; sensitivity to pooling, to marriage year within decade and to the standardization; the comparison with 2017.

The comparison with 2017, if done, changes one thing at a time, so each change can be attributed: the new design-based estimator with the 2017 choices; then the event and duration corrected; then competing risks; then the earlier and later cycles; then marriage cohorts; then standardization. Rebuilding the 2017 bootstrap itself isn't worth it; the comparison starts from the new estimator and says so.

## Questions

- Do the separation variables mean the same thing in 1982–1995 and in MARDIS01, and how does each treat reconciliation?
- Is there a widowhood date for 1982–1995? If not, a widowed marriage in those cycles ended at an unknown time between the wedding and the interview, an interval-censored competing event.
- Can men's data from 2015 support the primary event once MARDIS01 is available, or do those cycles stay out of the men's primary analysis?
- How large is the age-limit selection in practice, and how much of the reporting range survives standardization?

## Relation to other tasks

- Task 23: the Bayesian model extends to two cause-specific hazards, $\lambda_D$ and $\lambda_W$, as piecewise-constant RW2s over duration. A dissolution known to lie in $[l, u]$ contributes $\int_l^u S(t)\lambda_D(t)\,dt$, not $S(l) - S(u)$, which would include both event types; with piecewise-constant hazards the integral has a closed form. A model could take duration, marriage year and age at marriage together, which may be its main advantage over stratified estimates. Out of scope here.
- Task 24: the coarsening experiment and the joint draw are the starting point for stage 3.
- Task 22: pdt-nsfg #9 and #10, and any concept for the end of a first marriage, follow the route of #4 and #5. The MAR1DISS case suggests a check pdt-nsfg could run on every variable that appears in several releases: compare question wording, universe, units, codes and derivation before treating them as one variable.

## Revisions

Revised 2026-12-02 after one external review. The main changes:

- Two statistical problems are now central: selection by the survey's age limits, with a diagnostic before any curves, and competing risks, with Aalen–Johansen cumulative incidence as the primary estimate.
- Age at marriage moved from a secondary analysis to the primary strategy: marginal, age-specific and age-standardized estimates, with a pooled reference distribution and common support. The claim that grouping by decade of marriage doesn't mix ages at marriage was wrong and is gone.
- Coarse dates are imputed as underlying dates drawn jointly under all constraints, including same-year marriages and dissolutions, which the plain triangle got wrong.
- The data stage comes first and includes an availability matrix; `cmdivorcx` stops being filled from MARDIS01; male cycles that can't support the event are left out rather than substituted. Two new open questions: reconciliation, and widowhood dates before 2002 (finding 6, from checking pdt-nsfg's metadata).
- Validation: the coarsening experiment compares five methods at short durations too, and is required before publishing coarse-cycle results; interval calibration needs resampling, since coarsening the same data again is deterministic; the competing-risk variance needs its own reference, since R's `survey` has none.
- Reporting rests on support measures, with a two-year column added; the comparison with 2017 changes one thing at a time.
