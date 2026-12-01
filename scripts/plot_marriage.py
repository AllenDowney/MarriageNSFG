#!/usr/bin/env python3
"""Plot the cohort marriage curves produced by estimate_marriage.py.

    python scripts/plot_marriage.py

Reads the cached estimates from data/interim/ and writes figures to figures/.
Separating this from the estimation means a label can be changed without
re-running the estimation.
"""

import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

from nsfg.paths import FIGURES, interim  # noqa: E402
from nsfg.style import (  # noqa: E402
    add_branding,
    apply_style,
    cohort_colors,
    decorate_axes,
)

import pandas as pd  # noqa: E402

SOURCES = {
    "female": "marriage_by_cohort_female.parquet",
    "male": "marriage_by_cohort_male.parquet",
}
SEX_LABELS = {"female": "Women", "male": "Men"}


def load(sex):
    path = interim(SOURCES[sex])
    if not path.exists():
        sys.exit(f"{path.name} not found -- run scripts/estimate_marriage.py first")
    return pd.read_parquet(path)


def plot_curves(df, colors, title, subtitle, outfile):
    """One line per birth cohort, with its shaded 90% interval."""
    fig, ax = plt.subplots(figsize=(6.0, 3.2))
    for cohort in sorted(df.cohort.unique()):
        g = df[df.cohort == cohort]
        color = colors[cohort]
        ax.fill_between(g.age, g.low, g.high, color=color, alpha=0.18, linewidth=0)
        ax.plot(g.age, g.fraction, color=color, label=f"{cohort}s")
        ax.plot(g.age.iloc[-1], g.fraction.iloc[-1], "o", color=color, ms=4)
    decorate_axes(
        ax, xlabel="Age", ylabel="Percent ever married", xlim=(14, 47), ylim=(0, 100)
    )
    ax.set_title(title, pad=26)
    ax.text(
        0,
        1.035,
        subtitle,
        transform=ax.transAxes,
        fontsize=8.5,
        color="0.35",
        va="bottom",
    )
    # two columns keep the legend below the oldest curves' plateaus
    ax.legend(loc="lower right", ncol=2)
    add_branding(ax)
    fig.savefig(FIGURES / outfile)
    plt.close(fig)
    print(f"  wrote {outfile}")


def plot_comparison(df, previous, colors, title, subtitle, outfile):
    """The previous estimates as gray lines, the current ones in color on top."""
    fig, ax = plt.subplots(figsize=(6.0, 3.2))
    for cohort in sorted(previous.cohort.unique()):
        g = previous[previous.cohort == cohort]
        ax.plot(g.age, g.fraction, color="0.6", lw=1.0, zorder=1)
    for cohort in sorted(df.cohort.unique()):
        g = df[df.cohort == cohort]
        color = colors[cohort]
        ax.fill_between(g.age, g.low, g.high, color=color, alpha=0.18, linewidth=0, zorder=2)
        ax.plot(g.age, g.fraction, color=color, label=f"{cohort}s", zorder=3)
        ax.plot(g.age.iloc[-1], g.fraction.iloc[-1], "o", color=color, ms=4, zorder=3)
    decorate_axes(
        ax, xlabel="Age", ylabel="Percent ever married", xlim=(14, 47), ylim=(0, 100)
    )
    ax.set_title(title, pad=26)
    ax.text(0, 1.035, subtitle, transform=ax.transAxes, fontsize=8.5, color="0.35", va="bottom")
    handles, labels = ax.get_legend_handles_labels()
    handles.append(Line2D([], [], color="0.6", lw=1.0))
    labels.append("previous")
    ax.legend(handles, labels, loc="lower right", ncol=2)
    add_branding(ax)
    fig.savefig(FIGURES / outfile)
    plt.close(fig)
    print(f"  wrote {outfile}")


def plot_stopping(data, colors, outfile):
    """Where each curve stops, and why."""
    fig, ax = plt.subplots(figsize=(6.0, 3.2))
    for sex, style in (("female", "-"), ("male", "--")):
        df = data[sex]
        for cohort in sorted(df.cohort.unique()):
            g = df[df.cohort == cohort]
            ax.plot(
                g.age,
                g.sd / g.sd.median(),
                style,
                color=colors[cohort],
                alpha=0.9,
                label=f"{cohort}s" if sex == "female" else None,
            )
    ax.axhline(3.0, color="0.45", lw=1, ls=":")
    decorate_axes(
        ax,
        xlabel="Age",
        ylabel="Standard error, relative to cohort median",
        xlim=(14, 47),
        ylim=(0, 6),
    )
    ax.set_title("Where each estimate stops being reportable", pad=26)
    ax.text(
        0,
        1.035,
        "National Survey of Family Growth, 1982-2025",
        transform=ax.transAxes,
        fontsize=8.5,
        color="0.35",
        va="bottom",
    )
    # solid/dashed is needed to read the figure, so it belongs in the legend
    handles, labels = ax.get_legend_handles_labels()
    handles += [
        Line2D([], [], color="0.35", ls="-"),
        Line2D([], [], color="0.35", ls="--"),
    ]
    labels += ["women", "men"]
    ax.legend(handles, labels, loc="upper right", ncol=1)
    add_branding(ax)
    fig.savefig(FIGURES / outfile)
    plt.close(fig)
    print(f"  wrote {outfile}")


def main():
    apply_style()
    data = {sex: load(sex) for sex in SOURCES}
    colors = cohort_colors(set().union(*(set(d.cohort) for d in data.values())))

    for sex in ("female", "male"):
        plot_curves(
            data[sex],
            colors,
            title=f"{SEX_LABELS[sex]}: percent ever married, by decade of birth",
            subtitle="National Survey of Family Growth, 1982-2025",
            outfile=f"marriage_by_cohort_{sex}.png",
        )
    plot_stopping(data, colors, "marriage_by_cohort_stopping.png")

    # the estimates published before the 2026-12-01 update; see figures/previous/
    for sex in ("female", "male"):
        previous = pd.read_csv(FIGURES / "previous" / f"marriage_by_cohort_{sex}.csv")
        plot_comparison(
            data[sex],
            previous,
            colors,
            title=f"{SEX_LABELS[sex]}: percent ever married, previous and new estimates",
            subtitle="NSFG 1982-2025 in color, with 90% intervals; gray: previous estimates, 1982-2023",
            outfile=f"marriage_by_cohort_{sex}_comparison.png",
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
