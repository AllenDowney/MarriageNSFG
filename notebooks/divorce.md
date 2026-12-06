---
jupytext:
  text_representation:
    extension: .md
    format_name: myst
    format_version: 0.13
    jupytext_version: 1.19.5
kernelspec:
  display_name: Python 3 (ipykernel)
  language: python
  name: python3
---

# Separation and divorce after first marriage

How many first marriages end in separation or divorce, by years since the wedding, and how has that changed for marriages made in each decade since the 1960s? This notebook shows the estimates made by `scripts/estimate_divorce.py` and plotted by `scripts/plot_divorce.py`; the design, and the diagnostics behind each choice, are in `planning/divorce_update.md` (Task 25). The results are published in the [post](https://www.allendowney.com/blog/2026/12/05/recent-marriages-are-more-stable/), whose source is `jb/divorce_2026.md`. This notebook replaces the 2017 analysis, kept unmaintained as `notebooks/archive/divorce.md`.

To regenerate: `make data`, then `python scripts/estimate_divorce.py` and `python scripts/plot_divorce.py`.

```{code-cell} ipython3
import pandas as pd
from IPython.display import Image, display

from nsfg.divorce import spells
from nsfg.paths import FIGURES, interim

SEXES = {"female": "Women", "male": "Men"}
est = {sex: pd.read_parquet(interim(f"divorce_by_decade_{sex}.parquet")) for sex in SEXES}
limits = {sex: pd.read_csv(FIGURES / f"divorce_limits_{sex}.csv") for sex in SEXES}
```

## What is estimated

The event is the end of the first marriage in practice: the date the couple stopped living together, or the divorce if it came first. NCHS publishes that date in every cycle (DISFIRST in 1982 and 1988, MARDIS01 from 1995), and it is the only definition available in all of them. Widowhood is a competing event, so the estimate is a cumulative incidence (Aalen–Johansen): the share of first marriages that had ended in separation or divorce by each duration, with the survey weights and a design-based standard error.

Women are from 1982 to 2024–2025, men from 2002, when the NSFG began interviewing them. From 2015–2017 the dates are published only as years, so they are imputed, jointly and under every published constraint, and the estimates are combined over 40 imputations by Rubin's rules.

```{code-cell} ipython3
for sex, who in SEXES.items():
    sp = spells(pd.read_parquet(interim(f"{'Fem' if sex == 'female' else 'Male'}MarriageData.parquet")))
    counts = sp.groupby("decade").ended.value_counts().unstack(fill_value=0)
    counts.columns = ["intact at interview", "separated or divorced", "widowed"]
    print(f"{who}: {len(sp)} first marriages; left out: {sp.attrs['dropped']}")
    display(counts)
```

## Selection by the age limits

The NSFG interviews people up to 44 (49 from 2015–2017), so a marriage is followed for many years only if it began young, and young marriages end more often. As duration grows, the marriages still observed tilt toward those made young. Two consequences shape what is reported:

- Comparisons across decades use estimates standardized to one mix of ages at marriage under 30, the pooled distribution over three bands: for women under 22, 22–24 and 25–29, for men under 24, 24–25 and 26–29 (`nsfg.divorce.UNDER_30_EDGES`). They are as fine as support allows to 10 years for the 2010s, and within about a point of standardizing over two-year bands; two bands, under 25 and 25–29, missed the shift toward later ages within the under-25 band. Marriages at 30 and over drop out of the risk set within 10 to 16 years, too soon for a comparison over longer durations.
- A curve for all first marriages is shown only as far as the tilt can be measured and raises the hazard by less than 5%: 10 to 15 years. Beyond that it would describe marriages made before 30 without saying so.

Every curve also stops where it has fewer than 50 marriages at risk, an effective sample size under 30, or fewer than 10 PSUs, a rule fixed before any curve was drawn.

+++

## Standardized to ages at marriage under 30

```{code-cell} ipython3
display(Image(FIGURES / "divorce_under30_female.png", width=600))
display(Image(FIGURES / "divorce_under30_male.png", width=600))
```

## All first marriages

```{code-cell} ipython3
display(Image(FIGURES / "divorce_marginal_female.png", width=600))
display(Image(FIGURES / "divorce_marginal_male.png", width=600))
```

## By age at first marriage

```{code-cell} ipython3
display(Image(FIGURES / "divorce_bands_female.png", width=640))
display(Image(FIGURES / "divorce_bands_male.png", width=640))
```

The jump near 8 years for women married at 25–29 in the 1980s is one respondent in the 2002 survey whose weight is 30 times her cycle's mean; the interval widens there to match. The weights are NCHS's, and are used as published.

+++

## Summary

Percent of first marriages ended in separation or divorce, with 90% intervals, where the reporting rules allow.

```{code-cell} ipython3
def summary(df, estimate, ts=(2, 5, 10, 15, 20)):
    rows = df[(df.estimate == estimate) & df.t.isin(ts) & df.reported]
    cell = (
        (100 * rows.fraction).round(1).astype(str)
        + " (" + (100 * rows.low).round(1).astype(str)
        + "–" + (100 * rows.high).round(1).astype(str) + ")"
    )
    table = rows.assign(cell=cell).pivot(index="decade", columns="t", values="cell")
    table.columns = [f"{int(t)} years" for t in table.columns]
    return table.fillna("")


for sex, who in SEXES.items():
    print(f"{who}, standardized to ages at marriage under 30")
    display(summary(est[sex], "under 30"))
    print(f"{who}, all first marriages")
    display(summary(est[sex], "marginal"))
```

## Reporting limits

The longest duration, in years, each estimate is reported to, and why: `support` is the support rule, `tilt` the limit for the curves of all first marriages.

```{code-cell} ipython3
for sex, who in SEXES.items():
    print(who)
    display(limits[sex].pivot(index="estimate", columns="decade", values="limit"))
```

## Competing risks against censoring

One minus Kaplan-Meier with widowhood censored, the usual shortcut, against the Aalen–Johansen estimate, in percentage points:

```{code-cell} ipython3
for sex, who in SEXES.items():
    df = est[sex]
    km = df[df.estimate == "1 - KM, widowhood censored"].set_index(["decade", "t"]).fraction
    aj = df[df.estimate == "marginal"].set_index(["decade", "t"])
    diff = (100 * (km - aj.fraction))[aj.reported]
    se = (100 * aj.se)[aj.reported]
    table = pd.DataFrame({"KM minus AJ": diff, "AJ se": se}).reset_index()
    table = table[table.t.isin([5, 10, 15])]
    print(who)
    display(table.pivot(index="decade", columns="t").round(2))
```

Widowhood is rare at these ages, so the difference is a fraction of the standard error; the competing-risk estimate is kept because it is the quantity the figures describe.

## Checks

From `scripts/divorce_secondary.py`; the tables are in `planning/divorce_update.md` (Stage 6 results).

- **Legal divorce.** Where the surveys have a divorce date (to 2013–2015), legal divorce runs 4–7 points below separation or divorce at 10 years, from the lag between the two and from separations that don't end in divorce. The trends across decades are the same.
- **Birth cohorts and half-decades.** The same rise and decline. By half-decade, the women's drop falls between marriages of 2005–09 (37% by 10 years) and 2010–14 (30%).
- **Reference mix.** Other mixes of age at marriage move the standardized level by up to 8 points for women and 6 for men. The 2010s are the lowest under every mix; the order of the 1980s to 2000s depends on it.
- **Agreement between surveys.** The survey cycles disagree beyond sampling error for 1990s marriages, and the 2011–2015 cycles give women's 1990s marriages higher estimates than the cycles before and after. The 2010s are seen at 10 years only in the 2022–2025 cycles, so the fair comparison is within them: by 10 years, women's marriages of the 2000s 35% and of the 2010s 29%, men's 30% and 24%. The decline holds, at 6 points for both, against 7 for women and 5 for men in the pooled figures. The intervals above don't include this between-survey variation.
- **The 2017 analysis.** Its largest difference from this one is the event: it counted legal divorce only, censoring separations, which understates dissolution by up to 9 points for the youngest cohorts.
