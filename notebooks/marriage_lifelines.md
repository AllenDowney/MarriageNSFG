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

# Age at first marriage

```{code-cell} ipython3
%load_ext autoreload
%autoreload 2
```

```{code-cell} ipython3
import pandas as pd

from nsfg.paths import interim, FIGURES
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns

from nsfg.utils import decorate
from nsfg.utils import value_counts
from nsfg.utils import remove_spines

from empiricaldist import Cdf
```

```{code-cell} ipython3
# Make the figures smaller to save some screen real estate.
plt.rcParams["figure.dpi"] = 75
plt.rcParams["figure.figsize"] = [5, 3.7]
```

```{code-cell} ipython3
from nsfg.utils import set_palette
from nsfg.intervals import add_bounds, design_curves

# ages at which the curves are estimated, quarter years; built from whole
# quarters so integer ages are exact (repeated addition drifts past them)
GRID = np.arange(13 * 4, 55 * 4) / 4
```

## Age at first marriage, female respondents

Load the data cleaned in `clean_nsfg.ipynb` and run the analysis with `lifelines`

```{code-cell} ipython3
%time resp = pd.read_parquet(interim("FemMarriageData.parquet"))
resp.shape
```

```{code-cell} ipython3
evrmarry = resp["evrmarry"]
value_counts(evrmarry)
```

```{code-cell} ipython3
for name, group in resp.groupby("birth_index"):
    missing = group["evrmarry"] & group["agemarry"].isna()
    print(name, missing.sum())
```

```{code-cell} ipython3
sample = resp.copy()
```

```{code-cell} ipython3
value_counts(sample["birth_index"])
```

```{code-cell} ipython3
def drop_missing(df):
    # find people who are married but have no agemarry
    missing = df["evrmarry"] & df["agemarry"].isna()
    return df[~missing]
```

```{code-cell} ipython3
sample = drop_missing(sample)

missing = sample["evrmarry"] & sample["agemarry"].isna()
missing.sum()
```

```{code-cell} ipython3
cdf = Cdf.from_seq(sample["ager"], name="age")
cdf.plot()
decorate()
```

```{code-cell} ipython3
cdf = Cdf.from_seq(sample["agemarry"], name="agemarry")
cdf.plot()
decorate()
```

```{code-cell} ipython3
def make_estimates(resp):
    """Weighted Kaplan-Meier percent married by age, per cohort, with an 84%
    design-based interval. From 2015-2017 the dates are known only to the year, so each of 40
    imputations draws a time inside each respondent's interval, and the draws
    are combined by Rubin's rules (nsfg.intervals.design_curves). Curves stop
    where the standard error becomes anomalous for the cohort."""
    curves = design_curves(add_bounds(resp), conf=0.84, grid=GRID, rng=np.random.default_rng(17))
    est = pd.concat(curves, names=["birth_index", "age"])
    return est[["fraction", "low", "high"]]


estimates = make_estimates(resp)
nsfg_map = {cohort: estimates.loc[cohort, "fraction"] for cohort in estimates.index.levels[0]}
```

```{code-cell} ipython3
from nsfg.utils import add_text
```

```{code-cell} ipython3
def make_title(title, subtitle, pad=30):
    plt.title(title, loc="left", pad=pad)
    add_text(0, 1.085, subtitle)
    add_text(0, 1.015, "Analysis: allendowney.com/blog")
```

```{code-cell} ipython3
def decorate_plot(subtitle="", **options):
    decorate(
        xlabel="Age",
        ylabel="Percent",
        xlim=[13, 55],
        **options,
    )
    title = "Percent ever married"
    make_title(title, subtitle)
```

```{code-cell} ipython3
def plot_kmf_map(ax, kmf_map, cohorts, **options):
    """ """
    set_palette("nipy_spectral", len(cohorts), reverse=True)
    for cohort in cohorts:
        series = kmf_map[cohort]
        label = f"{cohort+1900}s"
        series.plot(ax=ax, label=label, **options)
        label = ""
```

```{code-cell} ipython3
cohorts = range(40, 110, 10)

fig, ax = plt.subplots()
plot_kmf_map(ax, nsfg_map, cohorts)
decorate_plot(subtitle="Females by decade of birth, NSFG 1982-2025")
remove_spines()
plt.tight_layout()
```

```{code-cell} ipython3
# make_kmf_series drew 21 resamples and plotted each curve; make_estimates
# carries the uncertainty as an interval instead (Task 16)
```

```{code-cell} ipython3
from nsfg.utils import adjust_legend


def plot_estimates(estimates, cohorts, subtitle):
    # always make 7 colors, but only use the last n of them
    palette = sns.color_palette("nipy_spectral", 7)
    palette.reverse()
    n = len(cohorts)
    palette = palette[-n:]

    for i, cohort in enumerate(cohorts):
        est = estimates.loc[cohort]
        plt.fill_between(est.index, est["low"], est["high"], color=palette[i], alpha=0.2, lw=0)
        plt.plot(est.index, est["fraction"], color=palette[i], label=f"{cohort+1900}s")

    decorate_plot(subtitle, loc="lower right")
    adjust_legend(alpha=1, lw=2)
    remove_spines()
    plt.tight_layout()
```

```{code-cell} ipython3
plot_estimates(
    estimates, cohorts, subtitle="Females by decade of birth, NSFG 1982-2025"
)
plt.savefig(FIGURES / "marriage_female23.png", dpi=300)
```

## Age at first marriage, male respondents

Load the data cleaned in `clean_nsfg.ipynb` and run the analysis with `lifelines`

```{code-cell} ipython3
%time resp2 = pd.read_parquet(interim("MaleMarriageData.parquet"))
resp.shape
```

```{code-cell} ipython3
evrmarry = resp2["evrmarry"]
value_counts(evrmarry)
```

```{code-cell} ipython3
for name, group in resp2.groupby("birth_index"):
    missing = group["evrmarry"] & group["agemarry"].isna()
    print(name, missing.sum())
```

```{code-cell} ipython3
sample = resp2.copy()
```

```{code-cell} ipython3
value_counts(sample["birth_index"])
```

```{code-cell} ipython3
sample = drop_missing(sample)

missing = sample["evrmarry"] & sample["agemarry"].isna()
missing.sum()
```

```{code-cell} ipython3
cdf = Cdf.from_seq(sample["ager"], name="age")
cdf.plot()
decorate()
```

```{code-cell} ipython3
cdf = Cdf.from_seq(sample["agemarry"], name="agemarry")
cdf.plot()
decorate()
```

```{code-cell} ipython3
estimates = make_estimates(resp2)
nsfg_map = {cohort: estimates.loc[cohort, "fraction"] for cohort in estimates.index.levels[0]}
```

```{code-cell} ipython3
cohorts = range(50, 110, 10)

fig, ax = plt.subplots()
plot_kmf_map(ax, nsfg_map, cohorts)

decorate_plot(subtitle="Males by decade of birth, NSFG 1982-2025")
remove_spines()
plt.tight_layout()
```

```{code-cell} ipython3
plot_estimates(
    estimates, cohorts, subtitle="Males by decade of birth, NSFG 1982-2025"
)
plt.savefig(FIGURES / "marriage_male23.png", dpi=300)
```


## Questions from readers

### Is death treated as censoring, or as a competing risk?

Neither, exactly. The NSFG is a retrospective survey of people alive, and living in households, at the interview, so nobody in the data died before being observed. Each respondent's history runs from birth to their age at the interview, and the only right censoring is the interview itself. The curves above are design-weighted Kaplan-Meier estimates of age at first marriage, by decade of birth, censored at the interview.

So the estimate at age $x$ is the share ever married by $x$ among people who lived to be interviewed at $x$ or older, the same population the census proportion ever married describes. It is not a cumulative incidence over the whole birth cohort with death as a competing risk, which would count people who died unmarried before $x$ and come out lower.

Over these ages the difference is small. In NCHS's 2019 US life tables, of people alive at 15, 2.6% of women and 5.2% of men die before 45, and 0.7% and 1.8% before 30, when most first marriages have happened:

| 2019 life table | Alive at 15 | Alive at 30 | Alive at 45 | Die 15–30 | Die 15–45 |
|---|---|---|---|---|---|
| Women | 99,296 | 98,594 | 96,748 | 0.7% | 2.6% |
| Men | 99,140 | 97,371 | 93,974 | 1.8% | 5.2% |

Survivors per 100,000 births, from [United States Life Tables, 2019](https://www.cdc.gov/nchs/data/nvsr/nvsr70/nvsr70-19.pdf), Tables 2 and 3. Only the people who die unmarried would move the estimate, so the gap between the two quantities is smaller than these shares. They are period rates; the cohorts here passed through these ages in earlier decades, when mortality was somewhat higher, but not enough to change the conclusion. 2019 is used rather than a later year to keep out COVID's effect.

The estimate does rely on the usual assumption for retrospective data: that people who died or left the household population before the survey had the same marriage hazard as people like them who were interviewed.
