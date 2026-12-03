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

*This notebook is superseded.* The published estimates and figures now come from `scripts/estimate_marriage.py`, which computes the cohort curves and caches them in `data/interim/`, and `scripts/plot_marriage.py`, which draws them; see the [post](https://www.allendowney.com/blog/2026/12/01/still-marrying-later-update-with-new-data/) and its source, `jb/marriage_2024_2025.md`. The notebook stays as a record of the earlier analysis. Its estimates use the same method, but its figures differ from the published ones: the intervals are 84% rather than 90%, the curves are estimated over ages 13–55 rather than 14–46, and the styling is older. The figures it saves, `marriage_female23.png` and `marriage_male23.png`, are not the published ones.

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
