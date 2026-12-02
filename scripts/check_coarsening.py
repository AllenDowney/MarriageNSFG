#!/usr/bin/env python3
"""Does coarsening the dates, and imputing them back, bias the marriage curves? (Task 24)

From cycle 10 the NSFG publishes only the interview month, the age at interview
in completed years and the year of first marriage. Cycles 3-9 have month-level
dates, so they can be coarsened the same way and the curves estimated again,
then compared with the curves from the real dates on the same respondents.

Methods compared, all with `design_curves`:

    truth       the real month-level dates
    uniform     coarsened; ages at marriage drawn uniformly over the two-year
                interval, cohorts as the readers assign them (the published method)
    triangular  coarsened; the age at marriage drawn as a difference of two
                uniform dates, triangular over the interval
    joint       coarsened; one draw of the birth date sets the age at marriage,
                the age at interview and the cohort, and a marriage can't
                follow the interview

    python scripts/check_coarsening.py              # both sexes
    python scripts/check_coarsening.py --sex female --imputations 20
"""

import argparse
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nsfg.intervals import add_bounds, coarsen, design_curves  # noqa: E402
from nsfg.paths import FIGURES, interim  # noqa: E402

SOURCES = {"female": "FemMarriageData.parquet", "male": "MaleMarriageData.parquet"}
METHODS = ["uniform", "triangular", "joint"]
AGES = [18, 20, 22, 25, 30, 35, 40]


def curves_by_method(df, n_imputations, seed):
    """{method: {cohort: curve}} for the real dates and each coarse method."""
    out = {}
    start = time.time()
    out["truth"] = design_curves(add_bounds(df), n_imputations, rng=np.random.default_rng(seed))
    coarse = add_bounds(coarsen(df), cycle_col="coarse_cycle")
    for method in METHODS:
        out[method] = design_curves(
            coarse, n_imputations, rng=np.random.default_rng(seed), impute=method
        )
    print(f"  {time.time() - start:.0f}s")
    return out, coarse


def compare(curves):
    """One row per method, cohort and age: the estimate, its difference from
    the truth (percentage points), and that difference in the truth's sd."""
    rows = []
    for method in METHODS:
        for cohort, truth in curves["truth"].items():
            est = curves[method].get(cohort)
            if est is None:
                continue
            ages = truth.index.intersection(est.index)
            diff = est.loc[ages, "fraction"] - truth.loc[ages, "fraction"]
            sd = truth.loc[ages, "sd"].where(lambda x: x > 0)  # 0 before anyone marries
            rows.append(
                pd.DataFrame(
                    {
                        "method": method,
                        "cohort": cohort,
                        "age": ages,
                        "truth": truth.loc[ages, "fraction"].to_numpy(),
                        "estimate": est.loc[ages, "fraction"].to_numpy(),
                        "diff": diff.to_numpy(),
                        "z": (diff / sd).to_numpy(),
                    }
                )
            )
    return pd.concat(rows, ignore_index=True)


def report(sex, table, coarse):
    moved = coarse["birth_index"] != coarse["true_birth_index"]
    print(f"  cohort assigned by the readers differs from the true one: {moved.mean():.1%}")
    summary = table.groupby(["method", "cohort"]).agg(
        mean_diff=("diff", "mean"),
        max_abs_diff=("diff", lambda d: d.abs().max()),
        mean_abs_z=("z", lambda z: z.abs().mean()),
        max_abs_z=("z", lambda z: z.abs().max()),
        ages=("age", "size"),
    )
    print(summary.round(2).to_string())
    at = table[table.age.isin(AGES)].pivot_table(
        index=["cohort", "age"], columns="method", values="diff"
    )
    print("\n  difference from the truth, percentage points, at selected ages")
    print(at[METHODS].round(2).to_string())
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--sex", choices=list(SOURCES), nargs="*", default=list(SOURCES))
    parser.add_argument("--imputations", type=int, default=40)
    parser.add_argument("--seed", type=int, default=17)
    parser.add_argument("--save", action="store_true", help="write figures/coarsening_check_{sex}.csv")
    args = parser.parse_args()

    for sex in args.sex:
        data = pd.read_parquet(interim(SOURCES[sex]))
        df = data[data.cycle <= 9]
        print(f"\n{sex}: cycles 3-9, {len(df)} respondents")
        curves, coarse = curves_by_method(df, args.imputations, args.seed)
        table = compare(curves)
        report(sex, table, coarse)
        if args.save:
            path = FIGURES / f"coarsening_check_{sex}.csv"
            table.round(4).to_csv(path, index=False)
            print(f"  -> {path}")


if __name__ == "__main__":
    main()
