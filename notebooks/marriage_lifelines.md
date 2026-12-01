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

from nsfg.paths import raw, interim, FIGURES
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns

from lifelines import KaplanMeierFitter

from nsfg.utils import decorate
from nsfg.utils import value_counts
from nsfg.utils import round_into_bins
from nsfg.utils import remove_spines

from empiricaldist import Pmf, Cdf

random_seed = 1
```

```{code-cell} ipython3
# Make the figures smaller to save some screen real estate.
plt.rcParams["figure.dpi"] = 75
plt.rcParams["figure.figsize"] = [5, 3.7]
```

```{code-cell} ipython3
from nsfg.utils import set_palette
from nsfg.design import Design

# ages at which the curves are estimated, monthly; built from whole months
# so integer ages are exact (13 + 120/12 by repeated addition is 23.00000000000007,
# just past the last respondents interviewed at 23, which drops that point)
GRID = np.arange(13 * 12, 55 * 12) / 12


def add_durations(df):
    """observed: ever married; duration: age at first marriage, or age at
    interview if not married. NaN for the married with no marriage date,
    who are left out, as drop_missing did."""
    df = df.copy()
    df["observed"] = df["evrmarry"]
    df["duration"] = np.where(df["evrmarry"], df["agemarry"], df["ager"])
    return df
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
def fill_missing(df):
    for cohort in range(30, 110, 10):
        # find people in this cohort who are married but have no agemarry
        missing = (df["birth_index"] == cohort) & df["evrmarry"] & df["agemarry"].isna()
        n = missing.sum()
        if n == 0:
            continue

        # find people in this cohort who have been married once
        donors = (df["birth_index"] == cohort) & df["evrmarry"] & df["agemarry"].notna()

        # select their ages when married
        agemarry = df.loc[donors, "agemarry"]
        low, high = np.percentile(agemarry, [1, 99])
        index = agemarry.between(low, high)

        # fill missing data with a random sample
        sample = np.random.choice(agemarry[index], size=n, replace=True)
        df.loc[missing, "agemarry"] = sample
```

```{code-cell} ipython3
# fill_missing(sample)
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
    design-based interval; curves stop where fewer than 10 remain at risk."""
    est = Design(add_durations(resp)).km("duration", "observed", GRID, by="birth_index")
    return est[["fraction", "low", "high"]] * 100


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
    palette = set_palette("nipy_spectral", len(cohorts), reverse=True)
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
decorate_plot(subtitle="Females by decade of birth, NSFG 1982-2023")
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
    estimates, cohorts, subtitle="Females by decade of birth, NSFG 1982-2023"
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

```

```{code-cell} ipython3
cohorts = range(50, 110, 10)

fig, ax = plt.subplots()
plot_kmf_map(ax, nsfg_map, cohorts)

decorate_plot(subtitle="Males by decade of birth, NSFG 1982-2023")
remove_spines()
plt.tight_layout()
```

```{code-cell} ipython3
plot_estimates(
    estimates, cohorts, subtitle="Males by decade of birth, NSFG 1982-2023"
)
plt.savefig(FIGURES / "marriage_male23.png", dpi=300)
```

```{code-cell} ipython3

```

```{code-cell} ipython3

```

```{code-cell} ipython3

```

```{code-cell} ipython3

```
