#!/usr/bin/env python3
"""Plot the divorce estimates produced by estimate_divorce.py (Task 25).

    python scripts/plot_divorce.py

Reads data/interim/divorce_by_decade_{sex}.parquet and writes, per sex:

    divorce_under30_{sex}.png    standardized over age at marriage under 30,
                                 the comparison across decades
    divorce_marginal_{sex}.png   all first marriages, each curve to where the
                                 age limits start to tilt it
    divorce_bands_{sex}.png      within bands of age at marriage

Only reported cells are drawn (`reported`, from the reporting limits).
"""

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nsfg.paths import FIGURES, interim  # noqa: E402
from nsfg.style import add_branding, apply_style, decorate_axes  # noqa: E402

SEXES = {"female": "Women", "male": "Men"}
BANDS = [("band <20", "Married before 20"), ("band 20-24", "Married at 20-24"),
         ("band 25-29", "Married at 25-29"), ("band 30+", "Married at 30 or over")]
YLABEL = "Percent separated or divorced"
XLABEL = "Years since first marriage"
SOURCE = {"female": "NSFG 1982-2025", "male": "NSFG 2002-2025"}


# Okabe-Ito colours, which stay distinguishable under the common forms of colour
# blindness. Each decade has a fixed colour, so a decade looks the same in the
# women's and men's figures. The 2010s, which carry the argument, get vermillion;
# the 1970s, whose curve runs close to theirs, get black rather than the
# Okabe-Ito orange, which is too near vermillion. This is local to the divorce
# figures; nsfg.style.cohort_colors (plasma) still serves the marriage figures.
DECADE_COLORS = {
    1960: "#56B4E9",  # sky blue
    1970: "#000000",  # black
    1980: "#009E73",  # bluish green
    1990: "#CC79A7",  # reddish purple
    2000: "#0072B2",  # blue
    2010: "#D55E00",  # vermillion
    2020: "#E69F00",  # orange
}


def decade_colors(decades):
    """Map decade -> colour, the same for every figure and both sexes."""
    missing = set(decades) - set(DECADE_COLORS)
    if missing:
        raise ValueError(f"no colour assigned for decades {sorted(missing)}")
    return {d: DECADE_COLORS[d] for d in decades}


def load(sex):
    path = interim(f"divorce_by_decade_{sex}.parquet")
    if not path.exists():
        sys.exit(f"{path.name} not found -- run scripts/estimate_divorce.py first")
    df = pd.read_parquet(path)
    return df[df.reported]


def _lines(ax, df, colors, label=True):
    for decade in sorted(df.decade.unique()):
        g = df[df.decade == decade].sort_values("t")
        if len(g) < 2:
            continue
        color = colors[decade]
        ax.fill_between(g.t, 100 * g.low, 100 * g.high, color=color, alpha=0.18, linewidth=0)
        ax.plot(g.t, 100 * g.fraction, color=color, label=f"{decade}s" if label else None)


def _titles(ax, title, subtitle):
    ax.set_title(title, pad=26)
    ax.text(0, 1.035, subtitle, transform=ax.transAxes, fontsize=8.5, color="0.35",
            va="bottom")


def plot_one(df, estimate, colors, title, subtitle, outfile):
    fig, ax = plt.subplots(figsize=(6.0, 3.2))
    _lines(ax, df[df.estimate == estimate], colors)
    decorate_axes(ax, xlabel=XLABEL, ylabel=YLABEL, xlim=(0, 26), ylim=(0, 55))
    _titles(ax, title, subtitle)
    ax.legend(loc="lower right", ncol=2, title="Married in")
    add_branding(ax)
    fig.savefig(FIGURES / outfile)
    plt.close(fig)
    print(f"  wrote {outfile}")


def plot_bands(df, colors, title, subtitle, outfile):
    from matplotlib.lines import Line2D

    fig, axes = plt.subplots(2, 2, figsize=(6.4, 5.2), sharex=True, sharey=True)
    for ax, (estimate, label) in zip(axes.flat, BANDS):
        _lines(ax, df[df.estimate == estimate], colors, label=False)
        ax.text(0.03, 0.95, label, transform=ax.transAxes, va="top", fontsize=9)
        decorate_axes(ax, xlim=(0, 26), ylim=(0, 75))
    for ax in axes[1]:
        ax.set_xlabel(XLABEL)
    for ax in axes[:, 0]:
        ax.set_ylabel("Percent")
    fig.suptitle(title, x=0.02, ha="left", y=0.99)
    fig.text(0.02, 0.935, subtitle, fontsize=8.5, color="0.35", ha="left", va="top")
    decades = sorted(df[df.estimate.isin([b for b, _ in BANDS])].decade.unique())
    handles = [Line2D([], [], color=colors[d]) for d in decades]
    fig.legend(handles, [f"{d}s" for d in decades], loc="lower left", ncol=len(decades),
               frameon=False, fontsize=8, bbox_to_anchor=(0.0, 0.03))
    fig.tight_layout(rect=(0, 0.09, 1, 0.96))
    fig.text(0.99, 0.01, "allendowney.com/blog", fontsize=8, color="0.4", ha="right",
             va="bottom")
    fig.savefig(FIGURES / outfile)
    plt.close(fig)
    print(f"  wrote {outfile}")


def main():
    apply_style()
    data = {sex: load(sex) for sex in SEXES}
    colors = decade_colors(set().union(*(set(d.decade) for d in data.values())))
    for sex, who in SEXES.items():
        df = data[sex]
        plot_one(df, "under 30", colors,
                 f"{who}: first marriages ended in separation or divorce",
                 f"Standardized to the same mix of ages at marriage under 30; "
                 f"{SOURCE[sex]}, 90% intervals",
                 f"divorce_under30_{sex}.png")
        plot_one(df, "marginal", colors,
                 f"{who}: first marriages ended in separation or divorce",
                 f"All first marriages, each decade as far as the data allow; "
                 f"{SOURCE[sex]}, 90% intervals",
                 f"divorce_marginal_{sex}.png")
        plot_bands(df, colors,
                   f"{who}: separation or divorce, by age at first marriage",
                   f"{SOURCE[sex]}, 90% intervals",
                   f"divorce_bands_{sex}.png")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
