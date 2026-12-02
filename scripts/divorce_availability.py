#!/usr/bin/env python3
"""What the extracts provide for the divorce analysis, by cycle and sex (Task 25).

For each cycle: how many first marriages, how many ended and how (MAREND01:
divorce or annulment, separation, widowhood), and which of the dates the
analysis needs are present, at what precision. Then feasibility checks: an end
before the marriage or after the interview, an end with no type or a type with
no end, a separation after the legal divorce, and whether MAR1DISS is the
difference of the dates where both are in months.

Counts only, unweighted; nothing respondent-level is written.

    python scripts/divorce_availability.py
    python scripts/divorce_availability.py --markdown   # tables for the plan
"""

import argparse
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nsfg.paths import interim  # noqa: E402

SOURCES = {"female": "FemMarriageData.parquet", "male": "MaleMarriageData.parquet"}
YEARS = 10  # from cycle 10 the marriage and end dates are years


def _year(cm):
    return (cm - 1) // 12 + 1900


def availability(df):
    """One row per cycle: counts of first marriages, ends and dates."""
    rows = {}
    for cycle, g in df[df.evrmarry].groupby("cycle"):
        ended = g.marend01.isin([1, 2, 3])
        unit = "year" if cycle >= YEARS else "month"
        row = {
            "married": len(g),
            "divorced": (g.marend01 == 1).sum(),
            "separated": (g.marend01 == 2).sum(),
            "widowed": (g.marend01 == 3).sum(),
            "marriage date": (g.mardat01 if cycle >= YEARS else g.cmmarrhx).notna().sum(),
            "end date": g.mardis01.notna().sum(),
            "date unit": unit,
            "divorce date": g.cmdivorcx.notna().sum() if "cmdivorcx" in g else None,
            "separation date": g.cmstphsbx.notna().sum() if "cmstphsbx" in g else None,
            "MAR1DISS": g.mar1diss.notna().sum(),
            "MAR1DISS unit": (
                "" if g.mar1diss.isna().all()
                else "categories" if g.mar1diss.max() <= 5 else "months"
            ),
        }
        rows[cycle] = row
    return pd.DataFrame(rows).T


def feasibility(df):
    """One row per cycle: counts of records that break a constraint."""
    rows = {}
    for cycle, g in df[df.evrmarry].groupby("cycle"):
        coarse = cycle >= YEARS
        ended = g.marend01.isin([1, 2, 3])
        end, mar = g.mardis01, g.mardat01
        interview = _year(g.cmintvw) if coarse else g.cmintvw
        row = {
            "end before marriage": (end < mar).sum(),
            "end same period as marriage": (end == mar).sum(),
            "end after interview": (end > interview).sum(),
            "ended, no end date": (ended & end.isna()).sum(),
            "end date, no type": (~ended & end.notna()).sum(),
        }
        if "cmdivorcx" in g and not coarse:
            divorced = g[g.marend01 == 1]
            row["end after divorce"] = (divorced.mardis01 > divorced.cmdivorcx).sum()
        if not coarse and g.mar1diss.notna().any():
            stop = end.where(ended, g.cmintvw)
            row["MAR1DISS not end - marriage"] = (
                g.mar1diss.notna() & ((stop - mar) != g.mar1diss)
            ).sum()
        rows[cycle] = row
    return pd.DataFrame(rows).T


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--markdown", action="store_true")
    args = parser.parse_args()
    def show(table):
        table = table.convert_dtypes().astype(object)
        table = table.where(table.notna(), "")
        return table.to_markdown() if args.markdown else table.to_string()
    for sex, source in SOURCES.items():
        df = pd.read_parquet(interim(source))
        print(f"\n{sex}: availability\n")
        print(show(availability(df)))
        print(f"\n{sex}: feasibility\n")
        print(show(feasibility(df)))


if __name__ == "__main__":
    main()
