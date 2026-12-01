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

# Age at first live birth

```{code-cell} ipython3
import pandas as pd

from nsfg.paths import raw, interim, FIGURES
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns

from lifelines import KaplanMeierFitter

from nsfg.utils import decorate
from nsfg.utils import value_counts
from nsfg.design import Design

# ages at which the curves are estimated, monthly; built from whole months
# so integer ages are exact (13 + 120/12 by repeated addition is 23.00000000000007,
# just past the last respondents interviewed at 23, which drops that point)
GRID = np.arange(13 * 12, 55 * 12) / 12
from nsfg.utils import round_into_bins
from nsfg.utils import remove_spines
from nsfg.utils import set_palette

from empiricaldist import Pmf, Cdf

random_seed = 1
```

```{code-cell} ipython3
# Make the figures smaller to save some screen real estate.
plt.rcParams["figure.dpi"] = 75
plt.rcParams["figure.figsize"] = [5, 3.7]
```

```{code-cell} ipython3

```

## Run the analysis with lifelines

Load the data cleaned in `clean_nsfg.ipynb` and run the analysis with `lifelines`

```{code-cell} ipython3
%time unweighted = pd.read_parquet(interim("FemMarriageData.parquet"))
unweighted.shape
```

```{code-cell} ipython3
trimmed = unweighted["agebaby1"] < 14
unweighted.loc[trimmed, "agebaby1"] = 14
```

```{code-cell} ipython3
unweighted["parous"] = unweighted["parity"] > 0
value_counts(unweighted["parous"])
```

```{code-cell} ipython3
for name, group in unweighted.groupby("birth_index"):
    missing = group["parous"] & group["agebaby1"].isna()
    print(name, missing.sum())
```

```{code-cell} ipython3
sample = unweighted.copy()
```

```{code-cell} ipython3
value_counts(sample["birth_index"])
```

```{code-cell} ipython3
def drop_missing(df):
    # find people who are parous but have no agebaby1
    missing = df["parous"] & df["agebaby1"].isna()
    return df[~missing]
```

```{code-cell} ipython3
def fill_missing(df):
    for cohort in range(30, 110, 10):
        # find people in this cohort who are parous but have no agebaby1
        missing = (df["birth_index"] == cohort) & df["parous"] & df["agebaby1"].isna()
        n = missing.sum()
        if n == 0:
            continue

        # find people in this cohort who have borne at least one child
        donors = (df["birth_index"] == cohort) & df["parous"] & df["agebaby1"].notna()

        # select their ages at first birth
        agebaby1 = df.loc[donors, "agebaby1"]
        low, high = np.percentile(agebaby1, [1, 99])
        index = agebaby1.between(low, high)

        # fill missing data with a random sample
        sample = np.random.choice(agebaby1[index], size=n, replace=True)
        df.loc[missing, "agebaby1"] = sample
```

```{code-cell} ipython3
# fill_missing(sample)
sample = drop_missing(sample)

missing = sample["parous"] & sample["agebaby1"].isna()
missing.sum()
```

```{code-cell} ipython3
cdf = Cdf.from_seq(sample["ager"], name="age")
cdf.plot()
decorate()
```

```{code-cell} ipython3
cdf = Cdf.from_seq(sample["agebaby1"], name="agebaby1")
cdf.plot()
decorate()
```

```{code-cell} ipython3
def make_estimates(df):
    """Weighted Kaplan-Meier percent who have borne a child by age, per
    cohort, with an 84% design-based interval; curves stop where fewer than
    10 remain at risk. Parous women with no age at first birth are left out,
    as drop_missing did."""
    df = df.copy()
    df["observed"] = df["parous"]
    df["duration"] = np.where(df["parous"], df["agebaby1"], df["ager"])
    est = Design(df).km("duration", "observed", GRID, by="birth_index")
    return est[["fraction", "low", "high"]] * 100


estimates = make_estimates(unweighted)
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
def decorate_plot(**options):
    decorate(
        xlabel="Age",
        ylabel="Percent",
        xlim=[13, 55],
        **options,
    )
    title = "Percent who have borne a child, by decade of birth"
    subtitle = "Data: NSFG 1982-2025 "
    make_title(title, subtitle)
```

```{code-cell} ipython3
def plot_kmf_map(ax, kmf_map, cohorts, add_label=True, **options):
    """ """
    palette = set_palette("hls", len(cohorts))
    for cohort in cohorts:
        series = kmf_map[cohort]
        label = f"{cohort+1900}s" if add_label else ""
        series.plot(ax=ax, label=label, **options)
        label = ""
```

```{code-cell} ipython3
cohorts = range(40, 110, 10)

fig, ax = plt.subplots()
plot_kmf_map(ax, nsfg_map, cohorts)
decorate_plot()
remove_spines()
plt.tight_layout()
```

```{code-cell} ipython3

```

```{code-cell} ipython3
palette = sns.color_palette("hls", len(cohorts))

for i, cohort in enumerate(cohorts):
    est = estimates.loc[cohort]
    plt.fill_between(est.index, est["low"], est["high"], color=palette[i], alpha=0.2, lw=0)
    plt.plot(est.index, est["fraction"], color=palette[i], label=f"{1900+cohort}s")

decorate_plot()
legend = plt.gca().legend()
for line in legend.get_lines():
    line.set_alpha(1)  # Set transparency
    line.set_linewidth(2)  # Set line width


remove_spines()
plt.tight_layout()
plt.savefig(FIGURES / "borne23.jpg", dpi=300)
```

```{code-cell} ipython3

```

```{code-cell} ipython3

```
