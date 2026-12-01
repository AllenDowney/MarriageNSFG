"""This file contains code for use in MarriageNSFG
by Allen B. Downey

Copyright 2014 Allen B. Downey
License: GNU GPLv3 http://www.gnu.org/licenses/gpl.html
"""

import functools

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from nsfg.paths import PDT_NSFG_REPO, PDT_NSFG_VERSION


def value_counts(series, **options):
    """Counts the values in a series and returns sorted.

    series: pd.Series

    returns: pd.Series
    """
    options = underride(options, dropna=False)
    return series.value_counts(**options).sort_index()


# NSFG's own cycle numbers, by pdt-nsfg release
RELEASE_CYCLE = {
    "1982": 3,
    "1988": 4,
    "1995": 5,
    "2002": 6,
    "2006-2010": 7,
    "2011-2013": 8,
    "2013-2015": 9,
    "2015-2017": 10,
    "2017-2019": 11,
    "2022-2023": 12,
}

# The same, by the end year of the field period, as the validators name cycles
CYCLES = {int(release[-4:]): cycle for release, cycle in RELEASE_CYCLE.items()}

# From 2015-2017 NCHS publishes the year of a birth or marriage, not its month
RECONSTRUCTED = ["2015-2017", "2017-2019", "2022-2023"]

# What MarriageNSFG reads from pdt-nsfg: {our column: pdt-nsfg's name}. Each
# pdt-nsfg name is one variable across releases, or one of its concepts
# (interview_date, birth_date, first_marriage_date, age_at_interview), so a column is filled in
# every release that has it. `design_weight`, `design_strata` and `design_psu`
# are each release's own weight, stratum and PSU; 1988 and 1995 publish no
# stratum or PSU, so those are NaN there.
# NAME:inap=0 means inapplicable counts as 0 (0 marriages for a woman never
# married); refused and don't know stay NaN.
FEMALE = {
    "cmintvw": "interview_date",
    "cmbirth": "birth_date",
    "ageint": "age_at_interview",  # completed years, where NCHS publishes it
    "finalwgt": "design_weight",
    "stratum": "design_strata",
    "psu": "design_psu",
    # 1982 FMAR1MO, 1995-2013-2015 MARDAT01, not CMMARRHX (pdt-nsfg #7);
    # 1988 and 2015-2017 on are derived in read_female
    "cmmarrhx": "first_marriage_date",
    "mardat01": "MARDAT01",
    "marend01": "MAREND01",
    "mardis01": "MARDIS01",
    "mar1diss": "MAR1DISS",
    "cmdivorcx": "CMDIVORCX",
    "fmarno": "FMARNO:inap=0",
    "fmarital": "FMARITAL",
    "rmarital": "RMARITAL",
    "marstat": "MARSTAT",
    "timesmar": "TIMESMAR",
    "parity": "PARITY",
    "agebaby1": "AGEBABY1",
    "nchildhh": "NCHILDHH",
    "intent": "INTENT",
    "addexp": "ADDEXP",
    "rwant": "RWANT",
    "wantkid2": "WANTKID2",
    "strloper": "STRLOPER",
    "strlopev": "STEROPEV",
    "tubs": "TUBS",
    "hyst": "HYST",
    "hieduc": "HIEDUC",
    "hidegree": "HIDEGREE",
    "havedeg": "HAVEDEG",
    "degrees": "DEGREES",
    "educat": "EDUCAT",
    "ftfmode": "FTFMODE",
    "mar2p": "MAR2P",
    "firstcm": "F19M1MO",
    "currentcm": "F15MO",
}

# Where an earlier release asks the same thing under a variable of its own,
# this analysis takes that variable: {our column: {release: pdt-nsfg's name}}.
# The codes are made the same as later releases' in read_female. These are
# survey facts pdt-nsfg should supply as concepts (pdt-nsfg #4).
FEMALE_BY_RELEASE = {
    # how the first marriage ended
    "marend01": {"1982": "F18_1", "1988": "F23M1"},
    # date of divorce from the first husband
    "cmdivorcx": {"1982": "F21_1CM", "1988": "F26M1MO", "1995": "DIVDATH1"},
    # date the first husband and R stopped living together
    "cmstphsbx": {"1982": "F22_1CM", "1988": "F27M1MO", "1995": "WNSTPH1"},
    # 1982's marital status
    "rmarital": {"1982": "MARITAL"},
}

MALE = {
    "cmintvw": "CMINTVW",
    "cmbirth": "CMBIRTH",
    "ager": "AGER",
    "finalwgt": "design_weight",
    "stratum": "design_strata",
    "psu": "design_psu",
    "mardat01": "MARDAT01",
    "marend01": "MAREND01",
    "marrend4": "MARREND4",
    "mar1diss": "MAR1DISS",
    "cmdivw": "CMDIVW",
    "evrmarry": "EVRMARRY",
    "fmarno": "FMARNO:inap=0",
    "timesmar": "TIMESMAR",
    "fmarital": "FMARITAL",
    "rmarital": "RMARITAL",
    "intent": "INTENT",
    "addexp": "ADDEXP",
    "rwant": "RWANT",
    "evrchil": "EVRCHIL",
    "evrchiln": "EVRCHILN",
    "evbiokid": "EVBIOKID",
    "everoper": "EVEROPER",
    "hieduc": "HIEDUC",
    "ftfmode": "FTFMODE",
}

# The same for men, until pdt-nsfg declares male concepts (pdt-nsfg #5)
MALE_BY_RELEASE = {
    # number of marriages; 2002 asks TIMESMAR
    "fmarno": {"2002": "TIMESMAR:inap=0"},
    # how the first marriage ended; 2002's codes differ
    "marend01": {"2002": "MARREND4"},
    # number of biological children; a man not asked has none
    "numbiokid": {
        "2002": "EVRCHILN:inap=0",
        "2006-2010": "EVRCHILN:inap=0",
        "2011-2013": "BIOKIDS",
        "2013-2015": "BIOKIDS",
        "2015-2017": "BIOKIDS",
        "2017-2019": "BIOKIDS",
        "2022-2023": "NUMBIOKID:inap=0",
    },
}


def _names(base, by_release):
    names = list(base.values())
    names += [n for choices in by_release.values() for n in choices.values()]
    return list(dict.fromkeys(names))


@functools.cache
def load_nsfg(table):
    """Every release of one NSFG table, in one request to pdt-nsfg.

    The variables are FEMALE's or MALE's and their by-release choices, read by
    pdt.load from pdt-nsfg's data release (nsfg.paths.PDT_NSFG_VERSION) and
    stacked: one row per respondent, with `release` and `CASEID`. pdt-nsfg
    types refused, don't know, not ascertained and inapplicable codes, which
    arrive as NaN, and divides out implied decimals (ADDEXP, AGEBABY1, MAR2P).
    Numbers are float64, with NaN for missing, which is what the analysis
    expects of a comparison with a missing value.

    table: "female" or "male"

    returns: DataFrame, pdt-nsfg's names
    """
    from pdt import load

    base, by_release = (
        (FEMALE, FEMALE_BY_RELEASE) if table == "female" else (MALE, MALE_BY_RELEASE)
    )
    wanted = _names(base, by_release)
    # the design columns come with design=True; NAME:inap=0 asks for NAME
    # with inapplicable read as 0
    design = {"design_weight", "design_strata", "design_psu"}
    names = [n.split(":")[0] for n in wanted if n not in design]
    zeros = [n.split(":")[0] for n in wanted if n.endswith(":inap=0")]
    # Men's TIMESMAR and EVRCHILN are wanted both ways. Neither has an answer
    # of 0 in any release (checked on data-2026-11-30.2), so with inapplicable
    # read as 0, a 0 is exactly where the plain variable is missing.
    both = set(zeros) & {n for n in wanted if ":" not in n}
    assert both <= {"TIMESMAR", "EVRCHILN"}, f"check {both} has no real 0"
    frame = load(
        PDT_NSFG_REPO,
        list(dict.fromkeys(names)),
        table=table,
        version=PDT_NSFG_VERSION,
        design=True,
        missing_by={name: {"inap": 0} for name in zeros},
    ).data
    for name in zeros:
        frame[name + ":inap=0"] = frame[name] if name in both else frame.pop(name)
    for name in both:
        frame[name] = frame[name].mask(frame[name] == 0)
    for col in frame.columns.drop("release"):
        frame[col] = frame[col].astype("Float64").astype(float)
    empty = [n for n in wanted if frame[n].isna().all()]
    assert not empty, f"pdt-nsfg returned no values for {empty}"
    return frame


def _select(frame, base, by_release):
    """Our columns from pdt-nsfg's, with `caseid` and `cycle`."""
    df = pd.DataFrame(
        {"caseid": frame["CASEID"], "cycle": frame["release"].map(RELEASE_CYCLE)}
    )
    for ours, theirs in base.items():
        df[ours] = frame[theirs]
    for ours, choices in by_release.items():
        if ours not in df:
            df[ours] = np.nan
        for release, theirs in choices.items():
            rows = frame["release"] == release
            df.loc[rows, ours] = frame.loc[rows, theirs]
    return df


def _decode_month_unknown(df, rows, offset, columns):
    """Century months whose month is unknown, coded as offset + century month.

    1982 adds 9000 and 1988 adds 90000. This keeps the month NCHS coded and
    drops the flag. pdt-nsfg doesn't decode these yet (pdt-nsfg #6).
    """
    for col in columns:
        hit = rows & (df[col] > offset)
        df.loc[hit, col] -= offset


def _known(values, source):
    """A derived yes/no that is NaN where its source is."""
    return values.where(source.notna())


def _education(df, release):
    """anycoll and bdegree from each release's education variable, then hieduc
    on the 2002-2019 codes, newest first. NCHS's codes changed twice."""
    by_years = release.isin(["1982", "1988"])
    in_1995 = release == "1995"
    newest = release == "2022-2023"
    middle = ~(by_years | in_1995 | newest)

    none = pd.Series(np.nan, index=df.index)
    educat, hidegree = df.get("educat", none), df.get("hidegree", none)
    anycoll = pd.Series(np.nan, index=df.index, dtype=object)
    bdegree = pd.Series(np.nan, index=df.index, dtype=object)
    # 1982 and 1988 have years of schooling; a degree has to be guessed
    anycoll[by_years] = _known(educat >= 13, educat)[by_years]
    bdegree[by_years] = _known(educat >= 16, educat)[by_years]
    anycoll[in_1995] = _known(df.hieduc >= 10, df.hieduc)[in_1995]
    bdegree[in_1995] = _known(hidegree >= 3, hidegree)[in_1995]
    anycoll[middle] = _known(df.hieduc >= 10, df.hieduc)[middle]
    bdegree[middle] = _known(df.hieduc >= 12, df.hieduc)[middle]
    anycoll[newest] = _known(df.hieduc >= 5, df.hieduc)[newest]
    bdegree[newest] = _known(df.hieduc >= 8, df.hieduc)[newest]
    # bool where nothing is missing, as before
    df["anycoll"] = anycoll.astype(bool) if anycoll.notna().all() else anycoll
    df["bdegree"] = bdegree.astype(bool) if bdegree.notna().all() else bdegree

    codes_1995 = dict(
        zip(range(1, 16), [1, 1, 1, 1, 1, 1, 1, 2, 4, 5, 7, 8, 9, 10, 11])
    )
    codes_2002 = dict(zip(range(5, 16), [1, 1, 1, 2, 4, 5, 7, 8, 9, 11, 10]))
    df.loc[in_1995, "hieduc"] = df.loc[in_1995, "hieduc"].replace(codes_1995)
    df.loc[middle, "hieduc"] = df.loc[middle, "hieduc"].replace(codes_2002)


def _marriage_ends(df):
    df["divorced"] = df.marend01 == 1
    df["separated"] = df.marend01 == 2
    df["widowed"] = df.marend01 == 3
    df["stillma"] = (df.fmarno == 1) & (df.fmarital == 1)


def _dates_and_ages(df, release):
    """Birth and first-marriage dates, age at interview and at marriage.

    From 2015-2017 NCHS publishes years, not century months, and an integer age,
    so cmbirth and cmmarrhx are reconstructed there. `ager` is the integer age
    at interview; the true age lies in [ager, ager + 1) and the best single
    guess is ager + 0.5, so the birth date goes back ager years and six months
    more (-6). mardat01 is a year with no month, so mid-year is the best guess
    (+6). Validated against cycle 9, where the true cmbirth is on the file: -6
    gives bias -0.002 yr and RMSE 0.290 yr (Task 14). `ager` stays the integer
    there; the uncertainty is handled downstream (nsfg.intervals). Elsewhere
    `ager` is exact, from the interview and birth dates.
    """
    rec = release.isin(RECONSTRUCTED)
    df.loc[rec, "cmbirth"] = df.cmintvw - df.ager * 12 - 6
    df.loc[rec, "cmmarrhx"] = (df.mardat01 - 1900) * 12 + 6
    df.loc[~rec, "ager"] = (df.cmintvw - df.cmbirth) / 12.0
    df["agemarry"] = (df.cmmarrhx - df.cmbirth) / 12.0

    # if married, we need agemarry; if not married, we need age
    df["missing"] = np.where(df.evrmarry, df.agemarry.isnull(), df.ager.isnull())

    # year of birth since 1900; century month 1 is January 1900
    df["year"] = ((df.cmbirth - 1) // 12).astype(np.int32)
    digitize_resp(df)


def read_female():
    """Female respondents of every cycle, one row each, harmonized.

    One request to pdt-nsfg; then this analysis's recodes, written once, with
    a release named only where NCHS's codes or variables differ. `cycle` says
    which survey a row comes from. Newest cycle first, as the extracts have
    always been.

    returns: DataFrame
    """
    frame = load_nsfg("female")
    release = frame["release"]
    df = _select(frame, FEMALE, FEMALE_BY_RELEASE)

    dates = [
        "cmintvw",
        "cmbirth",
        "cmmarrhx",
        "cmdivorcx",
        "cmstphsbx",
        "firstcm",
        "currentcm",
    ]
    _decode_month_unknown(df, release == "1982", 9000, dates)
    _decode_month_unknown(df, release == "1988", 90000, dates)

    # 1988 has the date of the first marriage only for a marriage that ended;
    # for a woman still in it, the date is her current marriage's
    in_1988 = release == "1988"
    df.loc[in_1988, "cmmarrhx"] = df.firstcm.fillna(df.currentcm)[in_1988]

    # MAREND01's codes: 1 divorced or annulled, 2 separated, 3 widowed
    df.loc[release == "1982", "marend01"] = df.marend01.replace({4: 1, 5: 2})
    df.loc[in_1988, "marend01"] = df.marend01.replace({1: 3, 2: 1, 3: 2})

    # FMARITAL's codes from 2002: 1982-1995 have one more category, and their
    # codes 2 and 3 both become 2
    early = release.isin(["1982", "1988", "1995"])
    df.loc[early, "fmarital"] = df.fmarital.replace({3: 2, 4: 3, 5: 4, 6: 5})

    # 1982 and 1988 ask WANTKID2 (1 yes, 2 no); RWANT is 1 yes, 5 no
    by_years = release.isin(["1982", "1988"])
    df.loc[by_years, "rwant"] = df.wantkid2.replace({1: 5, 2: 1})

    # 2 is "no" through 2006-2010, 5 from 2011-2013
    df["tubs"] = df.tubs.replace(2, 5)
    df["hyst"] = df.hyst.replace(2, 5)

    _education(df, release)

    # a divorce before the marriage is a bad date
    df.loc[df.cmdivorcx < df.cmmarrhx, "cmdivorcx"] = np.nan

    df["evrmarry"] = df.fmarno > 0
    _marriage_ends(df)

    rec = release.isin(RECONSTRUCTED)
    df.loc[rec, "ager"] = df.ageint
    df.loc[rec, "cmdivorcx"] = ((df.mardis01 - 1900) * 12 + 6).where(df.divorced)
    _dates_and_ages(df, release)

    order = df.cycle.sort_values(ascending=False, kind="stable").index
    return df.loc[order].reset_index(drop=True)


def read_male():
    """Male respondents of every cycle (2002 on), one row each, harmonized.

    Oldest cycle first, as the extracts have always been.

    returns: DataFrame
    """
    frame = load_nsfg("male")
    release = frame["release"]
    df = _select(frame, MALE, MALE_BY_RELEASE)

    # MARREND4 (2002): 1 widowed, 2 and 3 divorced or annulled, 4 separated
    df.loc[release == "2002", "marend01"] = df.marend01.replace(
        {1: 3, 2: 1, 3: 1, 4: 2}
    )

    _education(df, release)
    df["evrmarry"] = df.evrmarry == 1
    _marriage_ends(df)

    df["cmmarrhx"] = df.mardat01
    _dates_and_ages(df, release)
    return df


def underride(d, **options):
    """Add key-value pairs to d only if key is not in d.

    d: dictionary
    options: keyword args to add to d
    """
    for key, val in options.items():
        d.setdefault(key, val)

    return d


def decorate(**options):
    """Decorate the current axes.
    Call decorate with keyword arguments like
    decorate(title='Title',
             xlabel='x',
             ylabel='y')
    The keyword arguments can be any of the axis properties
    https://matplotlib.org/api/axes_api.html
    In addition, you can use `legend=False` to suppress the legend.
    And you can use `loc` to indicate the location of the legend
    (the default value is 'best')
    """
    loc = options.pop("loc", "best")
    if options.pop("legend", True):
        legend(loc=loc)

    plt.gca().set(**options)
    plt.tight_layout()


def legend(**options):
    """Draws a legend only if there is at least one labeled item.
    options are passed to plt.legend()
    https://matplotlib.org/api/_as_gen/matplotlib.pyplot.legend.html
    """
    underride(options, loc="best")

    ax = plt.gca()
    handles, labels = ax.get_legend_handles_labels()
    if handles:
        ax.legend(handles, labels, **options)


def digitize_resp(df):
    """Computes indices for age, agemarry, and birth year.

    Groups each of these variables into bins and then assigns
    an index to each bin.

    For example, anyone between 30 and 30.99 year old is
    assigned age_index 30.  Anyone born in the 80s is given
    the year_index 80.

    This function allows me to run the analysis with different
    levels of granularity.

    df: DataFrame
    """
    age_min = 10
    age_max = 55
    age_step = 1
    age_bins = np.arange(age_min, age_max, age_step)

    year_min = 0
    year_max = 120
    year_step = 10
    year_bins = np.arange(year_min, year_max, year_step)

    df["age_index"] = np.digitize(df.ager, age_bins) * age_step
    df.age_index += age_min - age_step
    df.loc[df.ager.isnull(), "age_index"] = np.nan

    df["agemarry_index"] = np.digitize(df.agemarry, age_bins) * age_step
    df.agemarry_index += age_min - age_step
    df.loc[df.agemarry.isnull(), "agemarry_index"] = np.nan

    df["birth_index"] = np.digitize(df.year, year_bins) * year_step
    df.birth_index += year_min - year_step


def resample_rows_weighted(df, column="finalwgt"):
    """Resamples the rows in df in accordance with a weight column.

    df: DataFrame

    returns: DataFrame
    """
    weights = df[column]
    sample = df.sample(n=len(df), replace=True, weights=weights)
    return sample


def percentile_rows(row_seq, percentiles):
    """Generates a sequence of percentiles from a sequence of rows.

    row_seq: sequence of rows
    percentiles: sequence of percentiles

    returns: sequence of percentiles
    """
    array = np.asarray(row_seq)
    return np.percentile(array, percentiles, axis=0)


def validate_1982(df):
    assert len(df) == 7969
    assert len(df[df.evrmarry]) == 4651
    assert df.agemarry.value_counts().max() == 71


def validate_1988(df):
    assert len(df) == 8450
    assert len(df[df.evrmarry]) == 5290
    assert df.agemarry.value_counts().max() == 73


def validate_1995(df):
    assert len(df) == 10847
    assert (
        len(df[df.evrmarry]) == 6844
    )  # FMARNO, not TIMESMAR, which 3 married women lack (Task 22)
    assert df.agemarry.value_counts().max() == 79


def validate_2002(df):
    assert len(df) == 7643
    assert sum(df.evrmarry) == 4126
    assert df.agemarry.value_counts().max() == 45


def validate_2010(df):
    assert len(df) == 12279
    assert sum(df.evrmarry) == 5534
    assert df.agemarry.value_counts().max() == 64


def validate_2013(df):
    assert len(df) == 5601
    assert sum(df.evrmarry) == 2452
    assert df.agemarry.value_counts().max() == 33


def validate_2015(df):
    assert len(df) == 5699
    assert sum(df.evrmarry) == 2401
    assert df.agemarry.value_counts().max() == 25


def validate_2017(df):
    assert len(df) == 5554
    assert sum(df.evrmarry) == 2582
    assert df.agemarry.value_counts().max() == 29


def validate_2019(df):
    assert len(df) == 6141
    assert sum(df.evrmarry) == 2722
    assert df.agemarry.value_counts().max() == 29


def main():
    """Read every cycle and check the counts each cycle is known to have."""
    df = read_female()
    for year, check in [
        (1982, validate_1982),
        (1988, validate_1988),
        (1995, validate_1995),
        (2002, validate_2002),
        (2010, validate_2010),
        (2013, validate_2013),
        (2015, validate_2015),
        (2017, validate_2017),
        (2019, validate_2019),
    ]:
        print("Cycle", CYCLES[year])
        check(df[df.cycle == CYCLES[year]])


if __name__ == "__main__":
    main()
