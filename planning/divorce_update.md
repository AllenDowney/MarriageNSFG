# Updating the divorce analysis

Design for Task 25 on `PROJECT_BOARD.md`. Written 2026-12-02, from a review of the 2017 analysis (`notebooks/archive/divorce.md`) and of what the current pipeline and data provide. Nothing in it has been built yet.

## The 2017 analysis

Written in January 2017 (commits 600babe, 88ddc48), later extended to the 2015–2017 cycle, and archived unmaintained in the Task 1 reorganization. It estimated, for each decade of birth, the share of first marriages still intact by years since the wedding, for women, men, and both together.

- **Data:** women from 2002, 2006–2010, 2011–2013, 2013–2015 and 2015–2017; men from 2006–2010, 2011–2013 and 2013–2015. Nothing before 2002, and no men from 2002.
- **Duration:** NCHS's recode MAR1DISS, months from the first marriage to its dissolution or to the interview, divided by 12, for every respondent.
- **Event:** `divorced` (MAREND01 = 1). A marriage that ended in separation without a divorce, or in widowhood, was censored at MAR1DISS.
- **Estimator:** `marriage.EstimateSurvivalByCohort`, the old resample-by-weight bootstrap with Think Stats' hazard-function code, 21–101 iterations, plotted as the median and an interval of the resampled curves.
- **Adjustments tried:** propensity matching on age at first marriage, making each birth cohort look like the 1980s cohort (`PropensityMatch`), and an `error_rate` option that perturbed the data.
- **Outputs:** figures of the fraction still married by duration (0–30 years) by birth cohort, a figure saved as `divorce1`, and LaTeX table rows at 6 or 7, 16 and 26 years. The notebook's own notes list what it didn't handle: "Doesn't take into account sampling weights", "Doesn't take into account `agemarry`", "Vulnerable to small errors in tail".

None of it runs now. `thinkstats2`, `survival.EstimateHazardFunction`, `EstimateSurvival`, `EstimateSurvivalByCohort`, `PropensityMatch`, `MakeSurvivalCI` and the per-cycle readers (`ReadFemResp2017` and so on) have all been removed from the package since. Its results weren't kept in the repo (the executed notebooks were untracked), so there is nothing to compare new estimates with except by re-deriving the old method.

## What the marriage analysis has that this needs

- One read of every cycle through pdt-nsfg (`read_female`, `read_male`), cycles 3 (1982) to 13 (2024–2025).
- Weighted estimates with design-based standard errors (`nsfg/design.py`, Task 16), with 1988 and 1995 handled by the clustering ratio.
- Interval bounds for coarse dates and multiple imputation within them, with the triangular draw where a duration is a difference of two year-wide dates (`nsfg/intervals.py`, Tasks 18 and 24).
- A stopping rule for where a curve's data run out (`_stable_slice`).
- A script that writes the cohort tables (`scripts/estimate_marriage.py`), a plotting script, and a notebook that shows the work.

## What the data provide now

Counts are first marriages in the current extracts, by decade of marriage.

| Married in | Women | Ended in divorce or separation | Widowed | Longest followed | Coarse dates |
|---|---|---|---|---|---|
| 1960s | 2,996 | 1,349 | 136 | 30 years | 0% |
| 1970s | 7,088 | 2,933 | 140 | 31 | 0% |
| 1980s | 7,820 | 2,880 | 109 | 36 | 4% |
| 1990s | 8,569 | 3,415 | 132 | 33 | 18% |
| 2000s | 8,991 | 2,872 | 102 | 26 | 40% |
| 2010s | 5,001 | 924 | 36 | 16 | 83% |
| 2020s | 798 | 42 | 3 | 6 | 100% |

Men, from 2002 only: 4,126 first marriages in the 1990s (1,868 ended), 6,280 in the 2000s (1,863), 3,602 in the 2010s (588).

When the first marriage ended, by cycle:

| Cycles | Women | Men |
|---|---|---|
| 3–5 (1982–1995) | `first_divorce_date` and `first_separation_date`, century months | not surveyed |
| 6 (2002) | MARDIS01, century month; MAR1DISS | CMDIVW (divorce date) and MARREND4; no MAR1DISS |
| 7–9 (2006–2015) | MARDIS01, century month; MAR1DISS | CMDIVW; MAR1DISS in months |
| 10–13 (2015–2025) | MARDIS01, year only; no MAR1DISS | MAR1DISS in five categories; MARDIS01 published by NCHS (year) but missing from pdt-nsfg |

### Findings from the review

These affect the extracts now, whether or not the update goes ahead.

1. **Men's `mar1diss` mixes units.** From 2015–2017, NCHS publishes men's MAR1DISS in five categories (1 = 0–12 months, 2 = 13–24, 3 = 25–36, 4 = 37–48, 5 = more than 4 years), under the same name as the month count in earlier releases. pdt-nsfg harmonizes it by name, so `MaleMarriageData.mar1diss` holds months for 2006–2015 and category codes 1–5 for 2015–2025. Nothing in the notebooks uses it, but anyone reading the extracts would. It needs a fix in `read_male` (months where months are published, the category in a separate column), and is filed as pdt-nsfg #9: the variable changes its unit across releases, and its metadata calls it continuous throughout.
2. **Women's `cmdivorcx` changes meaning at cycle 10.** For cycles 3–9 it is the legal divorce date (`first_divorce_date`). For cycles 10–13, `read_female` fills it from MARDIS01, which NCHS defines as the earlier of the divorce and the date the couple stopped living together. Most divorces follow a separation, so the coarse cycles' "divorce date" is usually a separation date. The column should either be renamed for what it is or kept to legal divorce dates only.
3. **MAR1DISS measures time to the de facto end.** NCHS computes MAR1DISS from MARDIS01, so in the 2017 analysis a divorced woman's duration ran to the earlier of separation and divorce, while a woman separated but not divorced was censored at her separation. The event and the time measured different things, and separations that hadn't yet become divorces were treated as intact marriages.
4. **Women lose MAR1DISS from 2015.** It isn't in the female files from 2015–2017 on. The duration has to come from the marriage and dissolution dates, which are years in those cycles.
5. **pdt-nsfg has no men's MARDIS01.** NCHS's 2022–2023 male codebook has it (year of dissolution of the first marriage, 416 men), but pdt-nsfg's metadata lists it in no male release. Without it, men's dissolution timing from 2015 is only the MAR1DISS category, which can't tell 5 years from 25. Filed as pdt-nsfg #10; whether the 2015–2017, 2017–2019 and 2024–2025 male files have it too is part of that issue.

## Decisions

These shape everything after them, and should be settled first.

- **The event.** The recommendation is the end of the marriage in practice: the earlier of separation and divorce, which is what MARDIS01 records from 2002 and what can be built for 1982–1995 from the divorce and separation dates. It's the only definition available in every cycle. Legal divorce alone is unavailable from 2015 for women. A secondary analysis can use legal divorce through 2013.
- **Widowhood.** Between about 1% and 5% of first marriages in each decade of marriage had ended in widowhood by the interview, more for the older marriages. Censoring at widowhood gives the share that would have dissolved absent widowhood; a cumulative incidence (Aalen–Johansen) estimate gives the share that did end in divorce or separation, which is the plainer quantity. Censoring is simpler and close enough at these rates, but the write-up should say which it is.
- **Grouping.** The 2017 analysis grouped by decade of birth and matched on age at marriage. Grouping by decade of marriage is the demographers' convention: it aligns calendar time with duration and doesn't mix people who married at 18 with people who married at 35. Age at marriage is the strongest known predictor of divorce, so it should be shown directly: curves by decade of marriage within bands of age at marriage (under 20, 20–24, 25–29, 30 and over), or reweighting each decade to a common distribution of age at marriage, instead of propensity matching.
- **Sexes.** Separately, as in the marriage analysis. Men's data start in 2002, so they cover the marriages of the 1990s on.

## Plan

1. **Data.**
   - Get men's MARDIS01 into pdt-nsfg (finding 5) and read it; for men in 2002–2013, use CMDIVW and MAR1DISS, and check what 2002 provides for separations.
   - Build a first-marriage end date for every cycle: the earlier of `first_divorce_date` and `first_separation_date` for 1982–1995, MARDIS01 from 2002, with widowhood identified by MAREND01. pdt-nsfg's concepts may already cover some of this; if not, ask for one, as Task 22 did.
   - Fix men's `mar1diss` (finding 1); follow pdt-nsfg #9 and #10 (findings 1 and 5). Decide what `cmdivorcx` should mean (finding 2).
   - Feasibility checks: a dissolution after the marriage and no later than the interview, durations within the age range.
   - Validate counts of divorced, separated and widowed first marriages by cycle against NCHS's published tables where they exist.
   - This step changes the extracts, so it gets its own commit with the hash comparison.
2. **Interval bounds.** An `add_dissolution_bounds` alongside `add_bounds`. With month-level dates the duration is known to a month. In cycles 10–13 the marriage and dissolution dates are both years, so an ended marriage's duration lies in a two-year interval, a difference of two year-wide dates, and is drawn from the triangular distribution as in Task 24. An intact marriage's duration runs from the marriage year to the interview month, a one-year interval. For men from 2015, intersect that interval with the MAR1DISS category, which narrows the short durations that matter most.
3. **Estimation.** `design_curves` already takes any interval-censored time and any grouping, so it should need little change beyond grouping by decade of marriage. If cumulative incidence is chosen, `Design.km` needs an Aalen–Johansen counterpart with its influence function, tested against R's `survey` package as `km` was.
4. **Coarsening check.** Reuse `scripts/check_coarsening.py`: coarsen the 2002–2013 marriage and dissolution dates by the 2015 rules, then compare the curves with those from the real dates. Durations are shorter than ages at marriage, so the two-year intervals are a larger share of what's being measured, and the check matters more here than it did for marriage.
5. **Outputs.** A script `scripts/estimate_divorce.py` that writes the tables, figures in `figures/`, and a notebook `notebooks/divorce.md` that replaces the archived one (which stays in `notebooks/archive/`, as a record). The figures: percent of first marriages ended by years since the wedding, by decade of marriage, with 90% intervals, women and men; the same within bands of age at marriage; and a table at 5, 10 and 20 years.
6. **Comparison with 2017.** Optional. The old numbers weren't kept, so the only comparison is re-deriving the old event and grouping (divorce only, by birth decade) with the new estimator on the cycles the old analysis used. It would show how much of any difference comes from the data and how much from the method.

## Questions

- Is the end of the marriage in practice (separation or divorce) the right headline event, with legal divorce as a secondary analysis through 2013?
- Cumulative incidence or censoring at widowhood?
- Is decade of marriage the right primary grouping, with birth cohort as a secondary view to connect with the 2017 results and the marriage analysis?
- How long should the youngest marriage cohorts be followed before they're shown? The 2020s have six years at most.

## Relation to other tasks

- Task 23's Bayesian model would carry over: the hazard of dissolution as a smooth function of duration, by marriage cohort, with the same coarse-date likelihood. That is later, and depends on Task 23 working for first marriage first.
- Task 24's coarsening experiment and triangular draw apply directly.
- Task 22: any new pdt-nsfg concept for the end date follows the same route as #4 and #5.
