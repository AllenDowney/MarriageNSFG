# Updating the divorce analysis

Design for Task 25 on `PROJECT_BOARD.md`. Written 2026-12-02 from a review of the 2017 analysis (`notebooks/archive/divorce.md`) and of what the current pipeline and data provide, and revised the same day after one external review; the changes are listed in [Revisions](#revisions). Stages 1–5 were built 2026-12-02 and 03; the results are in the stage sections below, and the published estimates in `notebooks/divorce.md`.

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
4. **Women's MAR1DISS becomes five categories from 2015**, as men's does (finding 1), rather than disappearing as this plan first said. NCHS's 2015–2017 to 2022–2023 files have it (the 2022–2023 codebook: 0–12, 13–24, 25–36, 37–48 months, more than 4 years), but pdt-nsfg's MAR1DISS lineage stops at 2013–2015, so the extracts don't. Where the dates are in months, MAR1DISS is exactly the end (or interview) date minus the marriage date, except for 3 women and 8 men in 2006–2010, so it adds nothing there; in the coarse cycles its categories narrow durations under four years.
5. **pdt-nsfg had no men's MARDIS01** (pdt-nsfg #10), though NCHS's 2022–2023 male codebook has it (416 men). It is now in every male release from 2002 and in `MaleMarriageData.mardis01`, a century month through 2013–2015 and a year after. Its counts match the men's end codes in every cycle except 2002, where 129 men have a date but no MARREND4; that is for the comparison of end codes in stage 1.
6. **Every cycle has NCHS's own date for the end of the first marriage.** This plan first said there was no widowhood date before 2002; that came from pdt-nsfg's metadata, which holds only the variables clients have asked for. NCHS's setup files have a death date (1982 F19_1CM, 1988 F24M1MO, 1995 WNH1DIE), a date the couple stopped living together for divorced women (1982 F20_1CM, 1988 F25M1MO, 1995 WNSTPH1), and a recode for the end of the first marriage: 1982 and 1988 DISFIRST, 1995 MARDIS01. Compared on NCHS's files, DISFIRST equals the death date for every widow with one, the stopped-living-together date (not the divorce date) for every divorced woman with one, and the separation date for every separated woman with one; 1995's MARDIS01 does the same. That is MARDIS01's definition from 2002, which the 2022–2023 recode specification states: the husband's death; for a divorce, the earlier of the divorce and the date they stopped living together; for a separation, the date they stopped living together. So one variable, with one definition, covers 1982 to 2024–2025, and the widowhood dates are in it. pdt-nsfg carries none of DISFIRST, 1995's MARDIS01 or the death dates.
7. **`first_separation_date` changes universe.** In 1982 and 1988 it is the separation date asked of separated women (F22_1CM, F27M1MO: 346 and 308 women); in 1995 WNSTPH1 is asked of divorced women (1,230, none separated). The divorced women's own stopped-living-together dates in 1982 and 1988 (F20_1CM, F25M1MO) aren't in the concept. With DISFIRST and MARDIS01 the analysis doesn't need the concept, but it is wrong as declared.
8. **Men's 2002 end type comes from the wrong question.** `MAREND01_H` recodes MARREND4, "how marriage ended, 1st former wife", which isn't asked of a man still married to, or separated from, his only wife without a divorce. NCHS's 2002 male file has its own recode, MAREND1 ("how R's first marriage ended"), which types 703 of the 705 men with an end date; MARREND4 types 576. pdt-nsfg doesn't carry MAREND1, nor 2002's male MAR1DISS (its lineage starts in 2006).
9. **Feasibility.** In every cycle with an end date: no end before the marriage, none after the interview. Ends in the same month as the marriage: 11–24 women and 7–14 men per month-level cycle; in the same year: 39–73 women and 31–55 men per year-level cycle, the case the joint draw must handle. Three divorced women (2002, 2006–2010) have an end after the divorce date, and 16 in 1995 stopped living together after the divorce; MARDIS01 takes the earlier. An end type with no date: 4 women in 2022–2023, 8 in 2024–2025, 1 man in 2024–2025.
10. **Reconciliation.** The separation in MARDIS01 is the date R and the husband stopped living together, asked only where the marriage is no longer intact (2022–2023: R not currently married to or widowed from him). A separation followed by a reconciliation within an intact marriage is therefore not an end. Which separation is dated when a couple separated, reconciled and separated again isn't stated; 1995 asks the earlier separations separately (LVAPRTH1, TMSLNGH1, times lived apart), which suggests the date is the final one. To confirm in the questionnaires.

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

The availability matrix, by fact and sex, from NCHS's files and the extracts (`scripts/divorce_availability.py` gives the counts by cycle; NCHS's variable in parentheses where it is not yet in the extracts):

| Needed | Women | Men |
|---|---|---|
| First marriage date | month to 2013–2015, year after | month to 2013–2015, year after |
| How it ended | every cycle (MAREND01_H) | 2002 incomplete (finding 8; NCHS's MAREND1), 2006 on |
| End in practice, widowhood included | month 2002 to 2013–2015, year after; 1982–1995 not in the extracts (DISFIRST, DISFIRST, MARDIS01) | month 2002 to 2013–2015, year after |
| Legal divorce date | month 1982 to 2013–2015; none after | month 2002 to 2013–2015 (CMDIVW, first former wife); none after |
| Separation date | the end in practice serves; `first_separation_date` changes universe (finding 7) | the end in practice serves |
| Duration (MAR1DISS) | months 2002 to 2013–2015; categories after (not in the extracts) | months 2006 to 2013–2015 (2002 not in the extracts), categories after |
| Interview date | month | month |

With the end date for 1982–1995 and men's 2002 end type from pdt-nsfg, every cycle supports the primary event, for women from 1982 and men from 2002. Until then, the women's cycles before 2002 and the men's 2002 cycle wait. A male cycle that can't support the primary event definition is left out of the primary analysis, with the reason given, rather than filled in with legal divorce.

## Estimands

### The event

The primary event is the end of the first marriage in practice: the earlier of separation and divorce, which is what MARDIS01 records from 1995 and DISFIRST in 1982 and 1988 (finding 6). It is the only definition available in every cycle, and the 2017 inconsistency (finding 3) can't arise. Figures are labeled "percent of first marriages that ended in separation or divorce, by years since the wedding", not "divorce rate", which readers take for legal divorce or an annual rate.

Two things to check before committing:

- **Reconciliation.** A separation within a marriage that is intact at the interview is not an end (finding 10). Whether the date is the final separation when there were several needs the questionnaires.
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

## Stage 2 results

From `scripts/divorce_support.py` (records from `nsfg.divorce.spells`), 2026-12-02: 24,835 women's and 15,735 men's first marriages from the cycles with an end date, 2002 to 2024–2025. The 1982–1995 cycles wait on pdt-nsfg #11. Dates published as years are put at mid-year for these diagnostics; stage 3 replaces that.

**Censoring depends on age at marriage, as expected.** Of women married in the 1990s, 66% of those who married before 20 are followed for 15 years, against 37% of those who married at 25–29 and 8% of those who married at 30 or over. For the 2000s the shares are 25%, 25% and 12%.

**The early cohorts are also selected at the wedding.** Cycles from 2002 see 1980s marriages only through respondents born in 1958 or later, so that cohort has almost no marriages at 30 or over (0% of women's, 1% of men's), and the 294 women's marriages from the 1970s are 78% under 20. This truncation comes from the age at the interview, not the follow-up, and no weighting or standardization within these data repairs it. The 1970s are dropped; the 1980s wait for the earlier cycles, and until then describe marriages made before 30.

**The bands differ in risk.** Separations and divorces per 100 person-years, pooled over cohorts:

| Married at | 0–2 years, women | 0–2 years, men | 10–15 years, women | 10–15 years, men |
|---|---|---|---|---|
| under 20 | 8.3 | 10.9 | 3.6 | 2.5 |
| 20–24 | 4.3 | 4.7 | 2.7 | 2.7 |
| 25–29 | 2.4 | 2.7 | 1.8 | 1.7 |
| 30 and over | 2.2 | 2.8 | 1.9 | 2.0 |

**The risk set drifts toward young marriages.** Among women married in the 1990s, the mean age at marriage of those still at risk is 23.2 at the wedding and at 10 years, 22.5 at 15, 21.6 at 20 and 20.5 at 25; marriages at 30 and over are 6% of the cohort and none of the risk set at 20 years.

**Where it can be measured, the tilt is small.** Each band's own survival gives the mix the risk set would have without censoring. Weighted by the band rates, the observed mix raises the hazard by at most 3% through 10 years and 5% at 15 years for women (2000s). For men it is 1–3%, except 16% at 15 years for the 2000s, which rests on a rate for men married at 30 and over from few events. The tilt can only be measured while every band has marriages at risk. Beyond that, the marriages at 30 and over have gone from the risk set, and a marginal curve describes marriages made before 30 without saying so.

**Reporting rule.** Fixed now, before any curve is drawn: a cell (decade of marriage, band or all, duration) is supported with at least 50 marriages at risk, a Kish effective size of at least 30, and at least 10 PSUs; a standardized curve, only where every band is. The longest supported duration, in years, women / men:

| Married in | Marginal | Four bands | Three bands (under 25, 25–29, 30+) | Two bands under 30 |
|---|---|---|---|---|
| 1980s | 27 / 23 | – | – | 16 / 14 |
| 1990s | 27 / 25 | 11 / 11 | 11 / 11 | 20 / 19 |
| 2000s | 22 / 21 | 16 / 12 | 16 / 16 | 21 / 20 |
| 2010s | 14 / 14 | 9 / 2 | 12 / 12 | 13 / 12 |
| 2020s | 4 / 4 | – | 3 / 2 | 3 / 2 |

Four bands fail early because marriages before 20 have become rare: 82 men's in the 2010s. Merging them into "under 25" costs little, since the rate for the merged band is dominated by 20–24.

**What this sets for the estimates (adopted 2026-12-02):**

- Standardize over the two bands under 30 (under 25, 25–29), with the pooled distribution of those bands as the reference. It's the comparison across cohorts that the data support over the longest range, 13–21 years for the 1980s to 2010s; its label says it describes marriages made before 30.
- Report three-band standardized curves (adding 30 and over) to their shorter range, 11–16 years.
- Report each marginal curve only to the duration where the tilt is measurable and under 5%: for women about 10 years for the 1990s and 2010s and 15 for the 2000s; for men 10 for the 1990s and 2000s and 5 for the 2010s. Beyond that the under-30 curves take over, rather than a marginal curve whose population has changed.
- Age-specific curves by band, each to its own range.
- The 2020s: 2–4 years, enough for early dissolution.

## Stage 3 results

`nsfg.intervals.draw_marriage_dates` draws the birth, marriage and end dates of a coarse record together, each uniform in its published window, repeating the draw until the end follows the marriage, neither follows the interview, and the duration falls in its MAR1DISS category where one is published. `nsfg.divorce.impute` applies it, or the simpler methods, to the spells; the draws are centred on their months so that durations are comparable with the month-level cycles. Tests (`tests/test_divorce.py`) cover the plan's cases: same-year marriages and ends (duration a one-sided triangle on 0–12 months, mean 4), ends and marriages in the interview year, the category for ended and intact marriages, a band boundary (the band varies with the draw), a contradictory category (flagged, not clipped), and the Aalen–Johansen point estimate against constant hazards.

**Coarsening experiment** (`scripts/check_divorce_coarsening.py`, 20 imputations; tables in `figures/divorce_coarsening_check_{female,male}.csv`): the 14,513 women's and 8,782 men's first marriages with month-level dates (2002 to 2013–2015) coarsened by the 2015 rules, imputed, and compared with the estimates from the real dates, at durations where at least 50 marriages are at risk. Mean absolute difference from the real dates, percentage points, women / men:

| Method | Marginal | Under 30, standardized | By band | Marginal, first 2 years |
|---|---|---|---|---|
| Midpoint (the readers' mid-year dates) | 1.06 / 1.12 | 1.22 / 1.10 | 1.38 / 1.46 | 1.22 / 1.46 |
| Uniform | 0.38 / 0.28 | 0.48 / 0.37 | 0.85 / 0.91 | 0.48 / 0.34 |
| Triangular | 0.34 / 0.28 | 0.43 / 0.41 | 0.72 / 0.80 | 0.40 / 0.33 |
| Joint, with MAR1DISS category | 0.24 / 0.21 | 0.35 / 0.27 | 0.67 / 0.66 | 0.25 / 0.22 |
| Joint, without category | 0.37 / 0.33 | 0.49 / 0.46 | 0.77 / 0.84 | 0.47 / 0.39 |

- Midpoint dates are biased upward by about 1 to 2.5 points from 1 to 5 years: a marriage that ends in the year after the wedding is put exactly 12 months in, so ends pile up at one year. They should not be used for the estimates.
- The joint draw with the category has the smallest errors in every estimate and for both sexes, on average a quarter of the rough standard error (sqrt(F(1 - F)/n_eff)) for the marginal and under-30 curves. Without the category it is no better than the triangular draw: the gain comes from the category, which narrows durations under four years.
- Every stochastic method has a small downward bias, 0.1 to 0.4 points: the draws are uniform within the year, and real weddings are not (they peak in summer). Not corrected for now.
- The largest errors are in thin band cells, for instance women married at 25–29 in the 1980s at 10 years, 5 points with a rough standard error of 6; and 1–1.3 points in the 1980s under-30 curve from 10 years on, for every method including midpoint, which comes from band assignment, not durations.
- No record is flagged as contradictory, in the experiment or in the 6,953 men's coarse records that carry a category.

So the estimates use the joint draw. Men's records have the category; women's will once pdt-nsfg carries MAR1DISS from 2015 (#11), and until then the women's coarse cycles carry the error of the "without category" row.

**Stage 2 again, on joint draws** (`scripts/divorce_support.py --impute joint`, two draws): the supported ranges move by at most two years (women's 1990s under-30 curve 19 instead of 20; men's 2000s 19 instead of 20, 2010s 11 instead of 12). The tilt where it can be measured is much as before: up to 1.07 for women and 1.11–1.16 for men at 15 years in the 2000s. The cutoffs adopted in stage 2 sit near these thresholds, so stage 5 applies the rules to estimates averaged over the imputations, not to one draw.

**Not done here:** calibration of the intervals from Rubin's rules, which needs the design-based variance (stage 4) and resampled PSUs, since coarsening the same data again is deterministic.

## Stage 4 results

`Design.cumulative_incidence` gives the weighted Aalen–Johansen estimate with a design-based standard error, from its influence function (derived in `nsfg.design._aj_influence`) summed over PSUs, as `km` does. `Design.standardized_incidence` combines the estimates within bands with fixed reference shares, keeping the covariance between bands that share PSUs. `nsfg.divorce.incidence_curves` runs both over imputations of the coarse dates and combines them by Rubin's rules: the marginal estimate, one minus Kaplan-Meier with widowhood censored, each band, and the under-30 and three-band standardized estimates, by decade of marriage.

**Tests** (`tests/test_design.py`, `tests/test_divorce.py`). R's `survey` has no competing-risk estimator, and R isn't installed here, so instead:

- With one cause the estimate and its standard error equal `km`'s, which is checked against R's `svykm` to machine precision.
- The influence function equals the finite-difference derivative of the estimate with respect to each unit's weight, with ties and two causes.
- Standardizing over one stratum gives the estimate itself, and over two gives their weighted sum, with a variance that is not the sum of the parts.
- Month-level data have no imputation variance; coarse data have some.

**Jackknife** (`scripts/check_divorce_variance.py`): on the month-level cycles, the linearized standard error over a delete-one-PSU jackknife, for the marginal and under-30 estimates by decade at 1 to 15 years, is 0.97–1.01 for women and 0.98–1.01 for men.

**Calibration** (the same script, 200 PSU resamples of the month-level cycles, each coarsened, imputed 20 times by the joint draw and combined): 90% intervals cover the full sample's real-date estimate in 88% of resamples for women and 89% for men, the same as the real-date intervals on the same resamples (88% and 89%). So the coarse dates cost nothing in coverage. Two details:

- Rubin's between-imputation variance overstates the scatter of the imputed estimate around the same resample's real-date estimate, by a factor of about 1.5 on average (observed over predicted sd 0.62 for women, 0.68 for men) and about 3 in the first two years. The intervals are conservative for the imputation part, which is small next to the sampling variance.
- The stage 3 bias of the uniform-within-year draws shows here too, -0.1 points on average and up to -0.5 in some cells. It is not in the variance, but it is a fraction of the standard error (0.6–2.5 points).

**Competing risks against censoring** (all cycles, 10 joint imputations): one minus Kaplan-Meier with widowhood censored runs above the Aalen–Johansen estimate by 0.03–0.6 points for women and 0.01–0.17 for men, growing with duration and largest for the 1980s marriages, and always less than half a standard error. Widowhood is rare at these ages. The Aalen–Johansen estimate stays the primary one, because it is the right quantity, and the difference is reported once.

## Stage 5 results

Built 2026-12-03 on data-2026-12-02.1: 41,480 women's first marriages from 1982 to 2024–2025 and 15,735 men's from 2002, 40 imputations of the coarse dates by the joint draw, design-based 90% intervals by Rubin's rules (`scripts/estimate_divorce.py`, `make divorce-estimates`). Figures from `scripts/plot_divorce.py` (`make divorce-figures`): `figures/divorce_under30_{female,male}.png`, `divorce_marginal_*.png` and `divorce_bands_*.png`. The reported estimates are in `figures/divorce_by_decade_{female,male}.csv` and the limits in `figures/divorce_limits_*.csv`; `notebooks/divorce.md` shows them.

**Reporting limits** (`nsfg.divorce.reporting_limits`, the median over 11 imputations): the support rule for every estimate, and for the curves of all first marriages also the tilt rule, which starts at 2 years because the age limits can't censor a marriage that young. The functions moved from `scripts/divorce_support.py` into `nsfg/divorce.py` so both scripts use them.

**Stage 2 again, with 1982–1995** (`scripts/divorce_support.py --impute joint`): women's 1960s and 1970s marriages are now supported, and the 1980s cohort has marriages at 30 and over at the wedding (4%, against none from 2002 alone). Its 25–29 band still runs out at 16 years, because the cycles from 2002 don't reach women who married at those ages in the 1980s. Where measurable, the tilt stays at or under 1.05 through 10 years for every decade.

**Percent of first marriages ended in separation or divorce, standardized to ages at marriage under 30**, 90% intervals:

| Married in | 2 years, women | 10 years, women | 15 years, women | 2 years, men | 10 years, men | 15 years, men |
|---|---|---|---|---|---|---|
| 1960s | 6.6 (5.7–7.5) | 26.1 (23.3–28.8) | | | | |
| 1970s | 9.5 (8.7–10.2) | 32.8 (31.5–34.2) | | | | |
| 1980s | 10.4 (9.7–11.1) | 35.8 (34.0–37.5) | 43.3 (41.3–45.4) | 10.6 (8.6–12.6) | 33.7 (29.7–37.7) | |
| 1990s | 10.7 (9.8–11.5) | 34.6 (33.2–36.0) | 42.1 (40.5–43.7) | 11.3 (10.1–12.5) | 32.9 (31.1–34.7) | 39.5 (37.5–41.4) |
| 2000s | 10.5 (9.6–11.4) | 34.2 (32.6–35.8) | 41.5 (39.7–43.4) | 8.7 (7.7–9.7) | 29.0 (27.3–30.8) | 35.2 (33.1–37.3) |
| 2010s | 8.1 (6.8–9.3) | 26.3 (23.8–28.9) | | 7.1 (5.9–8.2) | 23.8 (20.6–27.1) | |
| 2020s | 7.9 (4.0–11.9) | | | 3.2 (0.5–5.9) | | |

- For women, dissolution rose from the 1960s marriages to the 1970s and 1980s, held level through the 2000s, and fell for marriages of the 2010s: 26% by 10 years, against 34% for the 2000s.
- For men, from 2002 only, it fell from the 1990s marriages on. Men's estimates for the 2000s run below women's (29% against 34% at 10 years); they are separate samples and separate reports, and the gap isn't investigated here.
- The 2010s estimates rest almost entirely on the cycles with coarse dates. The coarsening experiment found the joint draw's bias there to be 0.1–0.4 points, far smaller than the drop.
- The curves for all first marriages tell the same story to 10–15 years. One minus Kaplan-Meier with widowhood censored is above the Aalen–Johansen estimate by at most 0.6 points, under half a standard error.
- The jump near 8 years in women's 1980s curves (25–29 band, and through it the under-30 curve) is one 2002 respondent whose weight is 30 times her cycle's mean. The weights are used as published; the interval widens there.
- Left out: women's 1950s marriages (311) and men's 1970s (59), too few to estimate; and the 114 women's records above.

Not done: the June heaping of 1982 and 1988 dates with an unknown month (decoded to June by pdt-nsfg, as in #6), which heaps durations at whole years for those records; no step of that size shows in the curves.

## Stage 6 results

`scripts/divorce_secondary.py`, 2026-12-03, 20 imputations where the dates are coarse. Cells with fewer than 50 marriages at risk are blank: a simpler rule than stage 5's, for checks rather than results. `nsfg.divorce.over_imputations` now holds the Rubin's-rules loop that `incidence_curves` used, so any estimator can run over imputations (checked identical on the published estimates); spells gain `how` (NCHS's end type) and `birth_decade`.

**Legal divorce** (cycles to 2013–2015, which have a divorce date). A separated, not divorced, marriage counts as intact until the interview; widowhood competes. Not every divorced respondent has a divorce date (women 59% in 1995 and 79% in 2002, 95–98% otherwise; men 83–88%), so a missing date is drawn as the end in practice plus a lag sampled from the observed lags (median 9 months for women, 8 for men), redrawn on each imputation. At 10 years, all first marriages, percent:

| Married in | Women, separation or divorce | Women, legal divorce | Men, separation or divorce | Men, legal divorce |
|---|---|---|---|---|
| 1960s | 27.8 | 23.5 | | |
| 1970s | 34.7 | 30.8 | | |
| 1980s | 35.6 | 30.7 | 38.0 | 34.3 |
| 1990s | 32.9 | 27.4 | 31.0 | 26.2 |
| 2000s | 32.9 | 26.4 | 26.9 | 23.2 |

Legal divorce runs 4–7 points lower at 10 years and 4–8 at 5, from the lag between separation and divorce and from separations not (or not yet) ending in divorce. The trends across decades are the same.

**Birth cohorts.** Standardized under 30, at 10 years: women born in the 1940s 24.7%, 1950s 31.9%, 1960s 36.5%, 1970s 34.4%, 1980s 33.9%; men born in the 1960s 34.6%, 1970s 31.0%, 1980s 28.0%. The same rise and decline as by decade of marriage, shifted by the typical age at marriage. Birth cohorts are selected more severely by the age limits (the youngest are seen only for those who married young), which is why they stay secondary.

**Marriage year within the decade.** Standardized under 30, at 10 years, by half-decade of marriage: women 1965–69 28.3%, 1970–74 31.9%, 1975–79 33.4%, 1980–84 34.1%, 1985–89 37.2%, 1990–94 35.0%, 1995–99 34.3%, 2000–04 34.2%, 2005–09 34.2%, 2010–14 26.6%; men 1985–89 34.1%, 1990–94 33.3%, 1995–99 32.5%, 2000–04 28.4%, 2005–09 30.2%, 2010–14 24.4%. Decades hide little within them, except that the women's drop falls entirely between the 2005–09 and 2010–14 marriages.

**Reference mix.** The under-30 estimate at 10 years with the pooled mix, the oldest decade's (97% of women's marriages under 25 in the 1960s; men's 83% in the 1980s), the 2010s' (51%; men 41%), and an even mix. The level moves by up to 4 points for women and 5 for men; the ordering of decades doesn't.

**Pooling across surveys.** The under-30 estimate from each survey cycle alone, against the pooled one, with Cochran's Q for agreement within sampling error. The cycles disagree for 1990s marriages: women at 5 years (Q = 11.9 on 5 df, p = 0.04) and 10 years (Q = 16.5 on 4 df, p = 0.002; spread between cycles 4.4 points against a typical standard error of 2.2), and men at 5 years (p = 0.003). Grouping the cycles shows where: the 2011–2015 cycles give women's 1990s and 2000s marriages about 37–38% at 10 years, against 30–33% from the cycles before and after. The pooled intervals don't carry this between-survey variation; for women's 1990s marriages they are too narrow by a factor of about 2 (the square root of Q over its degrees of freedom).

It matters most for the 2010s, whose 10-year estimate comes only from the 2022–2025 cycles. Compared within the same cycles, under 30 at 10 years: women 28.8% for 2000s marriages and 23.7% for 2010s (2022–2025 cycles); men 27.9% and 21.8%. At 5 years: women 18.9% and 15.8% (2022–2025), 18.9% and 17.2% (2015–2019); men 17.4% and 14.3%, 20.1% and 16.1%. So the decline for the 2010s holds within the same surveys, at about 5–6 points at 10 years, against 8 in the pooled estimates.

**The comparison with 2017**, one change at a time, by decade of birth and then of marriage, at 10 years, percent:

| Step | Women born 1950s | 1960s | 1970s | 1980s | Men born 1960s | 1970s | 1980s |
|---|---|---|---|---|---|---|---|
| 0: the 2017 choices (cycles to 2015–2017 for women, 2006–2015 for men; legal divorce, with separation and widowhood censored at the end date; 1 − KM) | 30.1 | 31.8 | 29.4 | 30.0 | 29.3 | 25.4 | 21.4 |
| 1: separation counted as an end | 31.6 | 33.8 | 32.9 | 39.2 | 31.3 | 28.7 | 29.7 |
| 2: widowhood as a competing risk | 31.4 | 33.6 | 32.7 | 39.0 | 31.3 | 28.6 | 29.7 |
| 3: all cycles (women from 1982, men from 2002, to 2024–2025) | 32.9 | 35.5 | 32.4 | 31.4 | 33.6 | 28.8 | 26.9 |

Then by decade of marriage (step 4) and standardized under 30 (step 5), the published estimates. Counting separation is the largest change, 1.5 to 9 points, largest for the youngest cohorts, whose separations hadn't yet become divorces. Widowhood changes almost nothing. Adding cycles moves the 1980s-born down by 8 points (women) and 3 (men): the cycles to 2017 saw that cohort's marriages only for those who married young, the selection that led to decades of marriage and standardization.

## Revision: finer age bands

Made 2026-12-04, from a question about the blog post: could the 2010s decline come from shifts in age at marriage *within* the two bands? It partly could. Within women's under-25 band, the share married before 20 fell from 53% (1970s) to 17% (2010s), and the mean age at marriage rose from 19.9 to 22.1; within 25–29, from 26.7 to 27.3. Men's under-25 band moved less (under 20: 32% to 10%).

**Checking the bands.** Standardized under 30 at 10 years with finer bands (10 imputations, the pooled mix as reference):

| Women | 1970s | 1980s | 1990s | 2000s | 2010s |
|---|---|---|---|---|---|
| <25, 25–29 (stage 2) | 32.8 | 35.8 | 34.7 | 34.3 | 26.2 |
| <20, 20–24, 25–29 | 31.4 | 35.4 | 35.6 | 36.8 | 30.0 |
| two-year bands | 31.2 | 35.1 | 35.8 | 37.8 | 31.0 |
| single years (<18 pooled) | 31.0 | 35.1 | 35.9 | 37.9 | 31.5 |

Two-year and single-year bands agree, so the shift within 25–29 doesn't matter; the shrinking share married before 20 does. Men change by about a point.

**Choosing the bands.** Every split of ages under 30 into three bands was checked against the support rule at 10 years for the 2010s, and against the two-year standardization (the finest that can be estimated) at 5 and 10 years. For men, only splits with the lowest band under 24 or 25 pass. Among the passing splits, the closest at 10 years (women under 21, 21–24, 25–29; men under 24, 24–26, 27–29) lost curves the two bands had: men's 1980s entirely, women's 2020s. The adopted bands (`nsfg.divorce.UNDER_30_EDGES`) keep every decade and come within 1.3 points of the two-year standardization for women and 1.0 for men:

- women: under 22, 22–24, 25–29
- men: under 24, 24–25, 26–29

The bands of the age-specific estimates and figures (<20, 20–24, 25–29, 30+) are unchanged; so are the stage 3 and 4 checks, which were run with the two bands and are pinned to them.

**Results**, standardized under 30, by 10 years, 90% intervals:

| Married in | Women | Men |
|---|---|---|
| 1960s | 23.9 (21.2–26.7) | |
| 1970s | 31.7 (30.3–33.2) | |
| 1980s | 35.2 (33.5–37.0) | 33.2 (29.0–37.3) |
| 1990s | 35.4 (34.0–36.8) | 32.8 (31.0–34.6) |
| 2000s | 36.8 (35.2–38.5) | 29.2 (27.4–31.0) |
| 2010s | 29.5 (26.6–32.5) | 24.5 (21.0–27.9) |

Reported to 12 years for women's 2010s (13 before), 10 for men's (12), and 1 year for both sexes' 2020s.

- For women, the 2010s are still lower than every decade from the 1970s, but by 7 points against the 2000s rather than 8, and at 30% rather than 26%. The 1980s–2000s rise slowly instead of holding level.
- Within the same cycles (2022–2025), the 2000s and 2010s: women 34.6% and 28.6%, men 29.6% and 23.8% (`scripts/divorce_secondary.py --only "same cycles"`, now part of the script). The decline within the same surveys is 6 points for both, against 7 and 5 pooled; with the two bands it was 5–6 against 8.
- Half-decades: women 2005–09 37.5%, 2010–14 29.7%; men 30.5% and 25.1%.
- Reference mix: the finer bands make the level more sensitive to the mix, up to 8 points for women and 6 for men. The 2010s are the lowest under every mix; the order of the 1980s–2000s depends on it (with the 2010s' mix, women's 1980s 31.3%, 1990s 29.8%, 2000s 29.7%).
- Pooling across surveys: the cycles still disagree for women's 1990s marriages at 10 years (Q = 11.8 on 4 df, p = 0.02), with the 2011–2015 cycles at 39–41% against 32–33% before and after.

## Plan

1. **Data semantics and availability.** Done 2026-12-03. pdt-nsfg #9 and #10 (data-2026-12-02), #11 and #12 (data-2026-12-02.1); `cmdivorcx` no longer filled from MARDIS01; the separation and widowhood definitions (findings 6, 7 and 10); end codes compared (finding 8); feasibility (finding 9); the availability matrix (`scripts/divorce_availability.py`). Women's end date from 1982 is the new column `cmmarend` (pdt-nsfg's `first_marriage_end_date`), added in its own commit with a column-by-column comparison: only the expected columns changed, and the marriage cohort tables are byte-identical. `spells` leaves out 110 women in 1982 with an end type and no date, and 4 in 1995 whose end precedes the wedding.
2. **Selection and support.** The age-at-marriage composition of the risk sets by duration, marriage cohort and cycle, and the support measures. Deliverable: the diagnostics that set the estimation and reporting strategy. Done for 2002 on, 2026-12-02 ([Stage 2 results](#stage-2-results)); to rerun with the 1982–1995 cycles (#11) and after stage 3's date imputation.
3. **Date imputation.** Joint constrained draws in `nsfg/intervals.py`, tested on the cases above, and the coarsening experiment against the alternatives. Done 2026-12-02 ([Stage 3 results](#stage-3-results)), except calibration, which moves to stage 4.
4. **Competing risks.** Weighted Aalen–Johansen with design-based variance in `nsfg/design.py`, tested on constant hazards, against `survfit`, and against replicate-weight or jackknife variances; compared with censored Kaplan-Meier. Done 2026-12-02 ([Stage 4 results](#stage-4-results)), with stage 3's calibration check.
5. **Estimates.** Marginal, age-specific and age-standardized cumulative incidence by decade of marriage, women and men, with the support limits; `scripts/estimate_divorce.py`, figures in `figures/`, and `notebooks/divorce.md` replacing the archived notebook, which stays as a record. The first result that could be published. Done 2026-12-03 ([Stage 5 results](#stage-5-results)).
6. **Secondary analyses.** Legal divorce through 2013–2015; birth cohorts; sensitivity to pooling, to marriage year within decade and to the standardization; the comparison with 2017. Done 2026-12-03 ([Stage 6 results](#stage-6-results)).

The comparison with 2017, if done, changes one thing at a time, so each change can be attributed: the new design-based estimator with the 2017 choices; then the event and duration corrected; then competing risks; then the earlier and later cycles; then marriage cohorts; then standardization. Rebuilding the 2017 bootstrap itself isn't worth it; the comparison starts from the new estimator and says so.

## Questions

- When a couple separated more than once before the marriage ended, which separation does the date record? (Finding 10.)
- Does the tilt stay small once the 1982–1995 cycles add older marriages to the early cohorts? (With joint draws in place of mid-year dates it does; [Stage 3 results](#stage-3-results).)
- Is the downward bias of uniform-within-year draws, 0.1–0.4 points, worth correcting with the month distribution of weddings and separations from the month-level cycles?
- The survey cycles disagree beyond sampling error for 1990s marriages, with the 2011–2015 cycles high for women. What makes those cycles differ? (Decided 2026-12-03: the published intervals stay as they are, with the caveat stated in the notebook and here.)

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

Stage 1, the same day, corrected two findings: there is a date for the end of the marriage, widowhood included, in every cycle (NCHS's DISFIRST and MARDIS01), and women's MAR1DISS continues from 2015 in categories. It added the universe change in `first_separation_date`, men's 2002 end type, the feasibility counts and what MARDIS01 does with reconciliation.

Stage 2, the same day, measured the selection from 2002 on and fixed the reporting rule; the age-limit question moved from Questions to [Stage 2 results](#stage-2-results).

Stage 3, the same day, built the joint date draw and the coarsening experiment; the joint draw with the MAR1DISS category is adopted, midpoint dates rejected.

Stage 4, the same day, added the design-based variance of the Aalen–Johansen and standardized estimates, checked it against `km`, finite differences and a PSU jackknife, and found the imputed intervals as well calibrated as the real-date ones.

Stage 5, 2026-12-03, finished stage 1 with pdt-nsfg #11 and #12, reran stage 2 with the 1982–1995 cycles, and made the estimates, figures and notebook.

Stage 6, 2026-12-03: legal divorce, birth cohorts, half-decades, reference mixes, pooling across surveys (which found between-cycle heterogeneity) and the comparison with 2017.

Revision of 2026-12-04: the standardization moved from two bands under 30 to three, by sex, after a check that the two missed the shift in age at marriage within the under-25 band; see [Revision: finer age bands](#revision-finer-age-bands).
