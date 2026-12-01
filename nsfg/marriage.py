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


# What MarriageNSFG takes from pdt-nsfg, by release: {our name: pdt-nsfg's
# name}. pdt-nsfg names a variable the same way in every release it links, so
# most of these repeat; the 1982-1995 names are those cycles' own variables for
# what later cycles call the same thing, and matching them up is this
# analysis's choice. `design_weight` is each release's declared weight;
# `interview_date` and `birth_date` are pdt-nsfg's concepts, each release's own
# variable for that date. NAME:inap=0 means inapplicable counts as 0 (a man not
# asked how many children he has has none); refused and don't know stay NaN.
COLUMNS = {
    "female": {
        "1982": {
            "finalwgt": "design_weight",
            "ageint": "AGE",
            "mar2p": "MAR2P",
            "cmmarrhx": "FMAR1MO",
            "fmarital": "FMARITAL",
            "cmintvw": "interview_date",
            "cmbirth": "birth_date",
            "marend01": "F18_1",
            "cmdivorcx": "F21_1CM",
            "cmstphsbx": "F22_1CM",
            "fmarno": "FMARNO",
            "rmarital": "MARITAL",
            "parity": "PARITY",
            "intent": "INTENT",  # Intentions for additional births
            "addexp": "ADDEXP",  # Central number of additional births expected
            "agebaby1": "AGEBABY1",  # Age at first live birth
            "strloper": "STRLOPER",  # Type of sterilization operation
            "wantkid2": "WANTKID2",  # Want another kid
            "educat": "EDUCAT",  # Years of education
        },
        "1988": {
            "finalwgt": "design_weight",
            "ageint": "A_5",
            "currentcm": "F15MO",
            "firstcm": "F19M1MO",
            "cmintvw": "interview_date",
            "cmbirth": "birth_date",
            "marend01": "F23M1",
            "cmdivorcx": "F26M1MO",
            "cmstphsbx": "F27M1MO",
            "fmarno": "FMARNO",
            "rmarital": "RMARITAL",
            "parity": "PARITY",
            "intent": "INTENT",  # Intentions for additional births
            "addexp": "ADDEXP",  # Central number of additional births expected
            "agebaby1": "AGEBABY1",  # Age at first live birth
            "strloper": "STRLOPER",  # Type of sterilization operation
            "wantkid2": "WANTKID2",  # Want another kid
            "educat": "EDUCAT",  # Years of education
            "fmarital": "FMARITAL",  # Formal marital status
        },
        "1995": {
            "cmintvw": "interview_date",
            "timesmar": "TIMESMAR",
            "cmmarrhx": "MARDAT01",
            "cmbirth": "birth_date",
            "finalwgt": "design_weight",
            "marend01": "MAREND01",
            "cmdivorcx": "DIVDATH1",
            "cmstphsbx": "WNSTPH1",
            "marstat": "MARSTAT",
            "fmarno": "FMARNO",
            "rmarital": "RMARITAL",
            "parity": "PARITY",
            "intent": "INTENT",  # Intentions for additional births
            "addexp": "ADDEXP",  # Central number of additional births expected
            "agebaby1": "AGEBABY1",  # Age at first live birth
            "strlopev": "STEROPEV",  # Ever had a sterilization operation
            "hieduc": "HIEDUC",  # Highest level of education
            "fmarital": "FMARITAL",
            "hidegree": "HIDEGREE",  # Highest degree obtained
        },
        "2002": {
            "caseid": "CASEID",
            "cmmarrhx": "CMMARRHX",
            "cmdivorcx": "CMDIVORCX",
            "cmbirth": "birth_date",
            "cmintvw": "interview_date",
            "evrmarry": "EVRMARRY",
            "parity": "PARITY",
            "finalwgt": "design_weight",
            "mardat01": "MARDAT01",
            "marend01": "MAREND01",
            "mardis01": "MARDIS01",
            "rmarital": "RMARITAL",
            "fmarital": "FMARITAL",
            "fmarno": "FMARNO",
            "mar1diss": "MAR1DISS",
            "intent": "INTENT",  # Intentions for additional births
            "addexp": "ADDEXP",  # Central number of additional births expected
            "agebaby1": "AGEBABY1",  # Age at first live birth
            "strloper": "STRLOPER",  # Type of sterilization operation in effect
            "tubs": "TUBS",  # R is surgically sterile at interview due to tubal sterilization
            "hyst": "HYST",  # R is surgically sterile at interview due to hysterectomy
            "rwant": "RWANT",  # Want more children
            "hieduc": "HIEDUC",  # Highest level of education
            "havedeg": "HAVEDEG",  # Highest degree obtained
            "degrees": "DEGREES",  # Highest degree obtained
        },
        "2006-2010": {
            "caseid": "CASEID",
            "cmmarrhx": "CMMARRHX",
            "cmdivorcx": "CMDIVORCX",
            "cmbirth": "birth_date",
            "cmintvw": "interview_date",
            "evrmarry": "EVRMARRY",
            "parity": "PARITY",
            "finalwgt": "design_weight",
            "mardat01": "MARDAT01",
            "marend01": "MAREND01",
            "mardis01": "MARDIS01",
            "rmarital": "RMARITAL",
            "fmarital": "FMARITAL",
            "fmarno": "FMARNO",
            "mar1diss": "MAR1DISS",
            "nchildhh": "NCHILDHH",  # Number of respondent's children (18 or younger) living in household
            "intent": "INTENT",  # Intentions for additional births
            "addexp": "ADDEXP",  # Central number of additional births expected
            "agebaby1": "AGEBABY1",  # Age at first live birth
            "strloper": "STRLOPER",  # Type of sterilization operation in effect
            "tubs": "TUBS",  # R is surgically sterile at interview due to tubal sterilization
            "hyst": "HYST",  # R is surgically sterile at interview due to hysterectomy
            "rwant": "RWANT",  # Want more children
            "hieduc": "HIEDUC",  # Highest level of education
            "degrees": "DEGREES",  # Highest degree obtained
        },
        "2011-2013": {
            "caseid": "CASEID",
            "cmmarrhx": "CMMARRHX",
            "cmdivorcx": "CMDIVORCX",
            "cmbirth": "birth_date",
            "cmintvw": "interview_date",
            "evrmarry": "EVRMARRY",
            "parity": "PARITY",
            "finalwgt": "design_weight",
            "mardat01": "MARDAT01",
            "marend01": "MAREND01",
            "mardis01": "MARDIS01",
            "rmarital": "RMARITAL",
            "fmarital": "FMARITAL",
            "fmarno": "FMARNO",
            "mar1diss": "MAR1DISS",
            "nchildhh": "NCHILDHH",  # Number of respondent's children (18 or younger) living in household
            "intent": "INTENT",  # Intentions for additional births
            "addexp": "ADDEXP",  # Central number of additional births expected
            "agebaby1": "AGEBABY1",  # Age at first live birth
            "strloper": "STRLOPER",  # Type of sterilization operation in effect
            "tubs": "TUBS",  # R is surgically sterile at interview due to tubal sterilization
            "hyst": "HYST",  # R is surgically sterile at interview due to hysterectomy
            "rwant": "RWANT",  # Want more children
            "hieduc": "HIEDUC",  # Highest level of education
        },
        "2013-2015": {
            "caseid": "CASEID",
            "cmmarrhx": "CMMARRHX",
            "cmdivorcx": "CMDIVORCX",
            "cmbirth": "birth_date",
            "cmintvw": "interview_date",
            "evrmarry": "EVRMARRY",
            "parity": "PARITY",
            "finalwgt": "design_weight",
            "mardat01": "MARDAT01",
            "marend01": "MAREND01",
            "mardis01": "MARDIS01",
            "rmarital": "RMARITAL",
            "fmarital": "FMARITAL",
            "fmarno": "FMARNO",
            "mar1diss": "MAR1DISS",
            "nchildhh": "NCHILDHH",  # Number of respondent's children (18 or younger) living in household
            "intent": "INTENT",  # Intentions for additional births
            "addexp": "ADDEXP",  # Central number of additional births expected
            "agebaby1": "AGEBABY1",  # Age at first live birth
            "strloper": "STRLOPER",  # Type of sterilization operation in effect
            "tubs": "TUBS",  # R is surgically sterile at interview due to tubal sterilization
            "hyst": "HYST",  # R is surgically sterile at interview due to hysterectomy
            "rwant": "RWANT",  # Want more children
            "hieduc": "HIEDUC",  # Highest level of education
        },
        "2015-2017": {
            "caseid": "CASEID",
            "cmintvw": "interview_date",
            "ager": "AGER",
            "evrmarry": "EVRMARRY",
            "parity": "PARITY",
            "finalwgt": "design_weight",
            "mardat01": "MARDAT01",
            "marend01": "MAREND01",
            "mardis01": "MARDIS01",
            "rmarital": "RMARITAL",
            "fmarital": "FMARITAL",
            "fmarno": "FMARNO",
            "nchildhh": "NCHILDHH",  # Number of respondent's children (18 or younger) living in household
            "intent": "INTENT",  # Intentions for additional births
            "addexp": "ADDEXP",  # Central number of additional births expected
            "agebaby1": "AGEBABY1",  # Age at first live birth
            "strloper": "STRLOPER",  # Type of sterilization operation in effect
            "tubs": "TUBS",  # R is surgically sterile at interview due to tubal sterilization
            "hyst": "HYST",  # R is surgically sterile at interview due to hysterectomy
            "rwant": "RWANT",  # Want more children
            "hieduc": "HIEDUC",  # Highest level of education
        },
        "2017-2019": {
            "caseid": "CASEID",
            "cmintvw": "interview_date",
            "ager": "AGER",
            "evrmarry": "EVRMARRY",
            "parity": "PARITY",  # Number of live births
            "finalwgt": "design_weight",
            "mardat01": "MARDAT01",
            "marend01": "MAREND01",  # how first marriage ended
            "mardis01": "MARDIS01",  # year of first marriage dissolution
            "rmarital": "RMARITAL",  # informal marital status
            "fmarital": "FMARITAL",  # formal marital status
            "fmarno": "FMARNO",  # number of formal marriages
            "nchildhh": "NCHILDHH",  # Number of respondent's children (18 or younger) living in household
            "intent": "INTENT",  # Intentions for additional births
            "addexp": "ADDEXP",  # Central number of additional births expected
            "agebaby1": "AGEBABY1",  # Age at first live birth
            "strloper": "STRLOPER",  # Type of sterilization operation in effect
            "tubs": "TUBS",  # R is surgically sterile at interview due to tubal sterilization
            "hyst": "HYST",  # R is surgically sterile at interview due to hysterectomy
            "rwant": "RWANT",  # Want more children
            "hieduc": "HIEDUC",  # Highest level of education
        },
        "2022-2023": {
            "caseid": "CASEID",
            "cmintvw": "interview_date",
            "ager": "AGER",
            "evrmarry": "EVRMARRY",
            "parity": "PARITY",  # Number of live births
            "finalwgt": "design_weight",
            "mardat01": "MARDAT01",
            "marend01": "MAREND01",  # how first marriage ended
            "mardis01": "MARDIS01",  # year of first marriage dissolution
            "rmarital": "RMARITAL",  # informal marital status
            "fmarital": "FMARITAL",  # formal marital status
            "fmarno": "FMARNO",  # number of formal marriages
            "nchildhh": "NCHILDHH",  # Number of respondent's children (18 or younger) living in household
            "intent": "INTENT",  # Intentions for additional births
            "addexp": "ADDEXP",  # Central number of additional births expected
            "strloper": "STRLOPER",  # Type of sterilization operation in effect
            "tubs": "TUBS",  # R is surgically sterile at interview due to tubal sterilization
            "hyst": "HYST",  # R is surgically sterile at interview due to hysterectomy
            "rwant": "RWANT",  # Want more children
            "hieduc": "HIEDUC",  # Highest level of education
            "ftfmode": "FTFMODE",  # Interview mode: 1=in-person, 2=online/web (cycle 12 only)
            "agebaby1": "AGEBABY1",  # Age at first live birth
        },
    },
    "male": {
        "2002": {
            "caseid": "CASEID",
            "mardat01": "MARDAT01",
            "cmdivw": "CMDIVW",
            "cmbirth": "CMBIRTH",
            "cmintvw": "CMINTVW",
            "evrmarry": "EVRMARRY",
            "finalwgt": "design_weight",
            "fmarital": "FMARITAL",
            "timesmar": "TIMESMAR",
            "marrend4": "MARREND4",
            "rmarital": "RMARITAL",
            "addexp": "ADDEXP",
            "intent": "INTENT",
            "evrchil": "EVRCHIL",  # Ever had a biological child
            "evrchiln": "EVRCHILN",  # Number of biological children
            "everoper": "EVEROPER",  # Ever had an operation to prevent pregnancy
            "rwant": "RWANT",  # Want more children
            "hieduc": "HIEDUC",  # Highest level of education
            "numbiokid": "EVRCHILN:inap=0",  # a man not asked how many children he has has none
        },
        "2006-2010": {
            "caseid": "CASEID",
            "mardat01": "MARDAT01",
            "cmdivw": "CMDIVW",
            "cmbirth": "CMBIRTH",
            "cmintvw": "CMINTVW",
            "evrmarry": "EVRMARRY",
            "finalwgt": "design_weight",
            "marend01": "MAREND01",
            "rmarital": "RMARITAL",
            "fmarital": "FMARITAL",
            "fmarno": "FMARNO",
            "mar1diss": "MAR1DISS",
            "addexp": "ADDEXP",
            "intent": "INTENT",
            "evrchil": "EVRCHIL",  # Ever had a biological child
            "evrchiln": "EVRCHILN",  # Number of biological children
            "everoper": "EVEROPER",  # Ever had an operation to prevent pregnancy
            "rwant": "RWANT",  # Want more children
            "hieduc": "HIEDUC",  # Highest level of education
            "numbiokid": "EVRCHILN:inap=0",  # a man not asked how many children he has has none
        },
        "2011-2013": {
            "caseid": "CASEID",
            "mardat01": "MARDAT01",
            "cmdivw": "CMDIVW",
            "cmbirth": "CMBIRTH",
            "cmintvw": "CMINTVW",
            "evrmarry": "EVRMARRY",
            "finalwgt": "design_weight",
            "marend01": "MAREND01",
            "rmarital": "RMARITAL",
            "fmarital": "FMARITAL",
            "fmarno": "FMARNO",
            "mar1diss": "MAR1DISS",
            "addexp": "ADDEXP",
            "intent": "INTENT",
            "biokids": "BIOKIDS",  # Number of biological children
            "everoper": "EVEROPER",  # Ever had an operation to prevent pregnancy
            "rwant": "RWANT",  # Want more children
            "hieduc": "HIEDUC",  # Highest level of education
        },
        "2013-2015": {
            "caseid": "CASEID",
            "mardat01": "MARDAT01",
            "cmdivw": "CMDIVW",
            "cmbirth": "CMBIRTH",
            "cmintvw": "CMINTVW",
            "evrmarry": "EVRMARRY",
            "finalwgt": "design_weight",
            "marend01": "MAREND01",
            "rmarital": "RMARITAL",
            "fmarital": "FMARITAL",
            "fmarno": "FMARNO",
            "mar1diss": "MAR1DISS",
            "addexp": "ADDEXP",
            "intent": "INTENT",
            "biokids": "BIOKIDS",  # Number of biological children
            "everoper": "EVEROPER",  # Ever had an operation to prevent pregnancy
            "rwant": "RWANT",  # Want more children
            "hieduc": "HIEDUC",  # Highest level of education
        },
        "2015-2017": {
            "caseid": "CASEID",
            "mardat01": "MARDAT01",
            "cmintvw": "CMINTVW",
            "ager": "AGER",
            "evrmarry": "EVRMARRY",
            "finalwgt": "design_weight",
            "marend01": "MAREND01",
            "rmarital": "RMARITAL",
            "fmarital": "FMARITAL",
            "fmarno": "FMARNO",
            "mar1diss": "MAR1DISS",
            "addexp": "ADDEXP",
            "intent": "INTENT",
            "biokids": "BIOKIDS",  # Number of biological children
            "everoper": "EVEROPER",  # Ever had an operation to prevent pregnancy
            "rwant": "RWANT",  # Want more children
            "hieduc": "HIEDUC",  # Highest level of education
        },
        "2017-2019": {
            "caseid": "CASEID",
            "mardat01": "MARDAT01",
            "cmintvw": "CMINTVW",
            "ager": "AGER",
            "evrmarry": "EVRMARRY",
            "finalwgt": "design_weight",
            "marend01": "MAREND01",
            "rmarital": "RMARITAL",
            "fmarital": "FMARITAL",
            "fmarno": "FMARNO",
            "mar1diss": "MAR1DISS",
            "addexp": "ADDEXP",
            "intent": "INTENT",
            "biokids": "BIOKIDS",  # Number of biological children
            "everoper": "EVEROPER",  # Ever had an operation to prevent pregnancy
            "rwant": "RWANT",  # Want more children
            "hieduc": "HIEDUC",  # Highest level of education
        },
        "2022-2023": {
            "caseid": "CASEID",  # Case ID
            "mardat01": "MARDAT01",  # Date of first marriage
            "cmintvw": "CMINTVW",  # Date of interview
            "ager": "AGER",  # Age of respondent at interview
            "evrmarry": "EVRMARRY",  # Ever married
            "finalwgt": "design_weight",  # Final weight
            "marend01": "MAREND01",  # How first marriage ended
            "rmarital": "RMARITAL",  # Informal marital status
            "fmarital": "FMARITAL",  # Formal marital status
            "fmarno": "FMARNO",  # Number of formal marriages
            "mar1diss": "MAR1DISS",  # Year of first marriage dissolution
            "addexp": "ADDEXP",  # Central number of additional births expected
            "intent": "INTENT",  # Intentions for additional births
            "evbiokid": "EVBIOKID",  # Ever had a biological child
            "numbiokid": "NUMBIOKID:inap=0",  # Number of biological children
            "everoper": "EVEROPER",  # Ever had an operation to prevent pregnancy
            "rwant": "RWANT",  # Want more children
            "hieduc": "HIEDUC",  # Highest level of education
            "ftfmode": "FTFMODE",  # Interview mode: 1=in-person, 2=online/web (cycle 12 only)
        },
    },
}


def _wanted(table):
    """pdt-nsfg names asked for in one table, in first-use order."""
    names = (n for spec in COLUMNS[table].values() for n in spec.values())
    return list(dict.fromkeys(n for n in names if n not in ("CASEID", "design_weight")))


@functools.cache
def load_nsfg(table):
    """Every release of one NSFG table, in one request to pdt-nsfg.

    The variables are those COLUMNS lists for any release, read by pdt.load
    from pdt-nsfg's data release (nsfg.paths.PDT_NSFG_VERSION) and stacked: one
    row per respondent, with `release`, `CASEID` and `design_weight`. pdt-nsfg
    types refused, don't know, not ascertained and inapplicable codes, which
    arrive as null, and divides out implied decimals (ADDEXP, AGEBABY1, MAR2P).

    table: "female" or "male"

    returns: DataFrame, pdt-nsfg's names
    """
    from pdt import load

    wanted = _wanted(table)
    plain = [n for n in wanted if not n.endswith(":inap=0")]
    frame = load(
        PDT_NSFG_REPO, plain, table=table, version=PDT_NSFG_VERSION, design=True
    ).data
    # missing= applies to every variable in a request, so the variables where
    # inapplicable is 0 come in a second one
    zeros = [n.split(":")[0] for n in wanted if n.endswith(":inap=0")]
    if zeros:
        filled = load(
            PDT_NSFG_REPO,
            zeros,
            table=table,
            version=PDT_NSFG_VERSION,
            missing={"inap": 0},
        ).data
        assert (filled["CASEID"].to_numpy() == frame["CASEID"].to_numpy()).all()
        for name in zeros:
            frame[name + ":inap=0"] = filled[name].to_numpy()
    empty = [n for n in wanted if frame[n].isna().all()]
    assert not empty, f"pdt-nsfg returned no values for {empty}"
    return frame


def _cycle(table, release):
    """One release's rows of load_nsfg(table), under our names.

    Every release has `caseid`, pdt-nsfg's key. Each column gets the dtype
    pd.read_fwf would infer from that release's values alone: int64 when every
    value is a whole number, float64 otherwise.
    """
    stack = load_nsfg(table)
    rows = stack[stack["release"] == release]
    names = {"caseid": "CASEID", **COLUMNS[table][release]}
    df = pd.DataFrame({ours: rows[theirs].to_numpy() for ours, theirs in names.items()})
    for col in df.columns:
        values = df[col].astype("Float64").astype(float)
        if values.notna().all() and (values % 1 == 0).all():
            values = values.astype(np.int64)
        df[col] = values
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


def clean_resp(resp):
    """Cleans a respondent DataFrame.

    resp: DataFrame of respondents

    Adds columns: agemarry, age, decade, fives
    """
    resp["agemarry"] = (resp.cmmarrhx - resp.cmbirth) / 12.0
    resp["ager"] = (resp.cmintvw - resp.cmbirth) / 12.0

    # if married, we need agemarry; if not married, we need age
    resp["missing"] = np.where(
        resp.evrmarry, resp.agemarry.isnull(), resp.ager.isnull()
    )

    month0 = pd.to_datetime("1899-12-15")
    dates = [month0 + pd.DateOffset(months=cm) for cm in resp.cmbirth]
    resp["year"] = pd.DatetimeIndex(dates).year - 1900
    # resp['decade'] = resp.year // 10
    # resp['fives'] = resp.year // 5
    digitize_resp(resp)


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


def read_fem_resp_1982():
    """Reads respondent data from NSFG Cycle 3.

    returns: DataFrame
    """
    df = _cycle("female", "1982")

    df["marend01"] = df["marend01"].replace([4, 5], [1, 2])

    # in fmarno, blank means never married, 0 means no formal marriages
    # we'll treat them the same
    df["fmarno"] = df["fmarno"].replace(np.nan, 0)

    # make codes consistent with most recent cycles
    df["fmarital"] = df["fmarital"].replace([3, 4, 5, 6], [2, 3, 4, 5])

    # replace no, yes with yes, no
    df["rwant"] = df["wantkid2"].replace([1, 2], [5, 1])

    # Recode years of educaction
    df["anycoll"] = (df["educat"] >= 13).where(df["educat"].notna())

    # Since we don't have hidegree in this cycle, we have to guess
    df["bdegree"] = (df["educat"] >= 16).where(df["educat"].notna())

    # CM values above 9000 indicate month unknown
    df.loc[df.cmintvw > 9000, "cmintvw"] -= 9000
    df.loc[df.cmbirth > 9000, "cmbirth"] -= 9000
    df.loc[df.cmmarrhx > 9000, "cmmarrhx"] -= 9000
    df.loc[df.cmdivorcx > 9000, "cmdivorcx"] -= 9000
    df.loc[df.cmstphsbx > 9000, "cmstphsbx"] -= 9000

    invalid = df["cmdivorcx"] < df["cmmarrhx"]
    df.loc[invalid, "cmdivorcx"] = np.nan

    df["evrmarry"] = df.fmarno > 0

    df["divorced"] = df.marend01 == 1
    df["separated"] = df.marend01 == 2
    df["widowed"] = df.marend01 == 3
    df["stillma"] = (df.fmarno == 1) & (df.fmarital == 1)

    df["cycle"] = 3

    clean_resp(df)
    return df


def read_fem_resp_1988():
    """Reads respondent data from NSFG Cycle 4.
    Read as if were a standard ascii file
    returns: DataFrame
    """
    df = _cycle("female", "1988")

    # CM values above 90000 indicate month unknown
    df.loc[df.cmintvw > 90000, "cmintvw"] -= 90000
    df.loc[df.cmbirth > 90000, "cmbirth"] -= 90000
    df.loc[df.firstcm > 90000, "firstcm"] -= 90000
    df.loc[df.currentcm > 90000, "currentcm"] -= 90000
    df.loc[df.cmdivorcx > 90000, "cmdivorcx"] -= 90000
    df.loc[df.cmstphsbx > 90000, "cmstphsbx"] -= 90000

    df["marend01"] = df["marend01"].replace([1, 2, 3], [3, 1, 2])

    # make codes consistent with most recent cycles
    df["fmarital"] = df["fmarital"].replace([3, 4, 5, 6], [2, 3, 4, 5])

    # replace no, yes with yes, no
    df["rwant"] = df["wantkid2"].replace([1, 2], [5, 1])

    # Recode years of educaction
    df["anycoll"] = df["educat"] >= 13

    # Since we don't have hidegree in this cycle, we have to guess
    df["bdegree"] = (df["educat"] >= 16).where(df["educat"].notna())

    # combine current and first marriage
    df["cmmarrhx"] = df["firstcm"].fillna(df["currentcm"])

    # define evrmarry if either currentcm or firstcm is non-zero
    df["evrmarry"] = df.fmarno > 0

    df["divorced"] = df.marend01 == 1
    df["separated"] = df.marend01 == 2
    df["widowed"] = df.marend01 == 3
    df["stillma"] = (df.fmarno == 1) & (df.marend01.isnull())

    df["cycle"] = 4

    clean_resp(df)
    return df


def read_fem_resp_1995():
    """Reads respondent data from NSFG Cycle 5.

    returns: DataFrame
    """
    df = _cycle("female", "1995")

    # fill in educational variables
    df["bdegree"] = (df["hidegree"] >= 3).where(df["hidegree"].notna())
    df["anycoll"] = df["hieduc"] >= 10
    df["hieduc"] = df["hieduc"].replace(
        range(1, 16), [1, 1, 1, 1, 1, 1, 1, 2, 4, 5, 7, 8, 9, 10, 11]
    )

    # make codes consistent with most recent cycles
    df["fmarital"] = df["fmarital"].replace([3, 4, 5, 6], [2, 3, 4, 5])

    df["evrmarry"] = df.timesmar > 0
    df["divorced"] = df.marend01 == 1
    df["separated"] = df.marend01 == 2
    df["widowed"] = df.marend01 == 3
    df["stillma"] = (df.timesmar == 1) & (df.marend01.isnull())

    df["rwant"] = np.nan
    df["cycle"] = 5

    clean_resp(df)
    return df


def read_fem_resp_2002():
    """Reads respondent data from NSFG Cycle 6.

    returns: DataFrame
    """

    df = _cycle("female", "2002")

    df["tubs"] = df["tubs"].replace([1, 2], [1, 5])
    df["hyst"] = df["hyst"].replace([1, 2], [1, 5])

    # Fill in educational variables
    df["bdegree"] = (df["hieduc"] >= 12).where(df["hieduc"].notna())
    df["anycoll"] = df["hieduc"] >= 10
    df["hieduc"] = df["hieduc"].replace(
        range(5, 16), [1, 1, 1, 2, 4, 5, 7, 8, 9, 11, 10]
    )

    df["evrmarry"] = df.evrmarry == 1
    df["divorced"] = df.marend01 == 1
    df["separated"] = df.marend01 == 2
    df["widowed"] = df.marend01 == 3
    df["stillma"] = (df.fmarno == 1) & (df.fmarital == 1)

    df["cycle"] = 6
    clean_resp(df)
    return df


def read_fem_resp_2010():
    """Reads respondent data from NSFG Cycle 7.

    returns: DataFrame
    """

    df = _cycle("female", "2006-2010")

    df["tubs"] = df["tubs"].replace([1, 2], [1, 5])
    df["hyst"] = df["hyst"].replace([1, 2], [1, 5])

    # Fill in educational variables
    df["bdegree"] = (df["hieduc"] >= 12).where(df["hieduc"].notna())
    df["anycoll"] = df["hieduc"] >= 10
    df["hieduc"] = df["hieduc"].replace(
        range(5, 16), [1, 1, 1, 2, 4, 5, 7, 8, 9, 11, 10]
    )

    invalid = df["cmdivorcx"] < df["cmmarrhx"]
    df.loc[invalid, "cmdivorcx"] = np.nan

    df["evrmarry"] = df.evrmarry == 1
    df["divorced"] = df.marend01 == 1
    df["separated"] = df.marend01 == 2
    df["widowed"] = df.marend01 == 3
    df["stillma"] = (df.fmarno == 1) & (df.fmarital == 1)

    df["cycle"] = 7
    clean_resp(df)
    return df


def read_fem_resp_2013():
    """Reads respondent data from NSFG Cycle 8.

    returns: DataFrame
    """

    df = _cycle("female", "2011-2013")

    # Fill in educational variables
    df["bdegree"] = (df["hieduc"] >= 12).where(df["hieduc"].notna())
    df["anycoll"] = df["hieduc"] >= 10
    df["hieduc"] = df["hieduc"].replace(
        range(5, 16), [1, 1, 1, 2, 4, 5, 7, 8, 9, 11, 10]
    )

    df["evrmarry"] = df.evrmarry == 1
    df["divorced"] = df.marend01 == 1
    df["separated"] = df.marend01 == 2
    df["widowed"] = df.marend01 == 3
    df["stillma"] = (df.fmarno == 1) & (df.fmarital == 1)

    df["cycle"] = 8
    clean_resp(df)
    return df


def read_fem_resp_2015():
    """Reads respondent data from NSFG Cycle 9.

    returns: DataFrame
    """

    df = _cycle("female", "2013-2015")

    # Fill in educational variables
    df["bdegree"] = (df["hieduc"] >= 12).where(df["hieduc"].notna())
    df["anycoll"] = df["hieduc"] >= 10
    df["hieduc"] = df["hieduc"].replace(
        range(5, 16), [1, 1, 1, 2, 4, 5, 7, 8, 9, 11, 10]
    )

    df["evrmarry"] = df.evrmarry == 1
    df["divorced"] = df.marend01 == 1
    df["separated"] = df.marend01 == 2
    df["widowed"] = df.marend01 == 3
    df["stillma"] = (df.fmarno == 1) & (df.fmarital == 1)

    df["cycle"] = 9
    clean_resp(df)
    return df


def read_fem_resp_2017():
    """Reads respondent data from NSFG Cycle 10.

    returns: DataFrame
    """

    df = _cycle("female", "2015-2017")

    # Fill in educational variables
    df["bdegree"] = (df["hieduc"] >= 12).where(df["hieduc"].notna())
    df["anycoll"] = df["hieduc"] >= 10
    df["hieduc"] = df["hieduc"].replace(
        range(5, 16), [1, 1, 1, 2, 4, 5, 7, 8, 9, 11, 10]
    )

    df["evrmarry"] = df.evrmarry == 1
    df["divorced"] = df.marend01 == 1
    df["separated"] = df.marend01 == 2
    df["widowed"] = df.marend01 == 3
    df["stillma"] = (df.fmarno == 1) & (df.fmarital == 1)

    # since cmbirth and cmmarrhx are no longer included,
    # we have to compute them based on other variables;
    # the result can be off by up to 6 months in either direction
    df["cmbirth"] = df.cmintvw - df.ager * 12 - 6
    df["cmmarrhx"] = (df.mardat01 - 1900) * 12 + 6
    df["cmdivorcx"] = np.nan
    df.loc[df["divorced"], "cmdivorcx"] = (df.mardis01 - 1900) * 12 + 6

    df["cycle"] = 10

    df["agemarry"] = (df.cmmarrhx - df.cmbirth) / 12.0

    # if married, we need agemarry; if not married, we need age
    df["missing"] = np.where(df.evrmarry, df.agemarry.isnull(), df.ager.isnull())

    month0 = pd.to_datetime("1899-12-15")
    dates = [month0 + pd.DateOffset(months=cm) for cm in df.cmbirth]
    df["year"] = pd.DatetimeIndex(dates).year - 1900

    digitize_resp(df)

    return df


def read_fem_resp_2019():
    """Reads respondent data from NSFG Cycle 11.

    returns: DataFrame
    """

    df = _cycle("female", "2017-2019")

    # Fill in educational variables
    df["bdegree"] = (df["hieduc"] >= 12).where(df["hieduc"].notna())
    df["anycoll"] = (df["hieduc"] >= 10).where(df["hieduc"].notna())
    df["hieduc"] = df["hieduc"].replace(
        range(5, 16), [1, 1, 1, 2, 4, 5, 7, 8, 9, 11, 10]
    )

    df["evrmarry"] = df.evrmarry == 1
    df["divorced"] = df.marend01 == 1
    df["separated"] = df.marend01 == 2
    df["widowed"] = df.marend01 == 3
    df["stillma"] = (df.fmarno == 1) & (df.fmarital == 1)

    # since cmbirth and cmmarrhx are no longer included,
    # we have to compute them based on other variables;
    # the result can be off by up to 6 months in either direction
    df["cmbirth"] = df.cmintvw - df.ager * 12 - 6
    df["cmmarrhx"] = (df.mardat01 - 1900) * 12 + 6
    df["cmdivorcx"] = np.nan
    df.loc[df["divorced"], "cmdivorcx"] = (df.mardis01 - 1900) * 12 + 6

    df["cycle"] = 11

    df["agemarry"] = (df.cmmarrhx - df.cmbirth) / 12.0

    # if married, we need agemarry; if not married, we need age
    df["missing"] = np.where(df.evrmarry, df.agemarry.isnull(), df.ager.isnull())

    month0 = pd.to_datetime("1899-12-15")
    dates = [month0 + pd.DateOffset(months=cm) for cm in df.cmbirth]
    df["year"] = pd.DatetimeIndex(dates).year - 1900

    digitize_resp(df)
    return df


def read_fem_resp_2023():
    """Reads respondent data from NSFG Cycle 12.

    returns: DataFrame
    """

    df = _cycle("female", "2022-2023").astype(float)

    # Fill in educational variables (note change of codes)
    df["bdegree"] = (df["hieduc"] >= 8).where(df["hieduc"].notna())
    df["anycoll"] = df["hieduc"] >= 5

    df["evrmarry"] = df.evrmarry == 1
    df["divorced"] = df.marend01 == 1
    df["separated"] = df.marend01 == 2
    df["widowed"] = df.marend01 == 3
    df["stillma"] = (df.fmarno == 1) & (df.fmarital == 1)

    # since cmbirth and cmmarrhx are no longer included,
    # we have to compute them based on other variables;
    # the result can be off by up to 6 months in either direction
    df["cmbirth"] = df.cmintvw - df.ager * 12 - 6
    df["cmmarrhx"] = (df.mardat01 - 1900) * 12 + 6
    df["cmdivorcx"] = np.nan
    df.loc[df["divorced"], "cmdivorcx"] = (df.mardis01 - 1900) * 12 + 6

    df["cycle"] = 12

    df["agemarry"] = (df.cmmarrhx - df.cmbirth) / 12.0

    # if married, we need agemarry; if not married, we need age
    df["missing"] = np.where(df.evrmarry, df.agemarry.isnull(), df.ager.isnull())

    month0 = pd.to_datetime("1899-12-15")
    dates = [month0 + pd.DateOffset(months=cm) for cm in df.cmbirth]
    df["year"] = pd.DatetimeIndex(dates).year - 1900

    digitize_resp(df)
    return df


def read_male_resp_2002():
    """Reads respondent data from NSFG Cycle 6.

    returns: DataFrame
    """

    df = _cycle("male", "2002")

    # Fill in educational variables
    df["bdegree"] = (df["hieduc"] >= 12).where(df["hieduc"].notna())
    df["anycoll"] = df["hieduc"] >= 10
    df["hieduc"] = df["hieduc"].replace(
        range(5, 16), [1, 1, 1, 2, 4, 5, 7, 8, 9, 11, 10]
    )

    # the way marriage ends are recorded is really confusing,
    # but it looks like marrend4 is the end of the first marriage.
    df["marend01"] = df.marrend4
    df["cmmarrhx"] = df.mardat01

    df["evrmarry"] = df.timesmar > 0
    df["divorced"] = (df.marend01 == 2) | (df.marend01 == 3)
    df["separated"] = df.marend01 == 4
    df["widowed"] = df.marend01 == 1
    df["stillma"] = (df.timesmar == 1) & (df.fmarital == 1)

    df["cycle"] = 6
    clean_resp(df)

    return df


def read_male_resp_2010():
    """Reads respondent data from NSFG Cycle 7.

    returns: DataFrame
    """

    df = _cycle("male", "2006-2010")

    # Fill in educational variables
    df["bdegree"] = (df["hieduc"] >= 12).where(df["hieduc"].notna())
    df["anycoll"] = df["hieduc"] >= 10
    df["hieduc"] = df["hieduc"].replace(
        range(5, 16), [1, 1, 1, 2, 4, 5, 7, 8, 9, 11, 10]
    )

    df["cmmarrhx"] = df.mardat01

    df["evrmarry"] = df.evrmarry == 1
    df["divorced"] = df.marend01 == 1
    df["separated"] = df.marend01 == 2
    df["widowed"] = df.marend01 == 3
    df["stillma"] = (df.fmarno == 1) & (df.fmarital == 1)

    df["cycle"] = 7

    clean_resp(df)
    return df


def read_male_resp_2013():
    """Reads respondent data from NSFG Cycle 8.

    returns: DataFrame
    """

    df = _cycle("male", "2011-2013")

    df["cmmarrhx"] = df.mardat01

    # Fill in educational variables
    df["bdegree"] = (df["hieduc"] >= 12).where(df["hieduc"].notna())
    df["anycoll"] = df["hieduc"] >= 10
    df["hieduc"] = df["hieduc"].replace(
        range(5, 16), [1, 1, 1, 2, 4, 5, 7, 8, 9, 11, 10]
    )

    df["evrmarry"] = df.evrmarry == 1
    df["divorced"] = df.marend01 == 1
    df["separated"] = df.marend01 == 2
    df["widowed"] = df.marend01 == 3
    df["stillma"] = (df.fmarno == 1) & (df.fmarital == 1)

    df = df.rename(columns={"biokids": "numbiokid"})
    df["cycle"] = 8

    clean_resp(df)
    return df


def read_male_resp_2015():
    """Reads respondent data from NSFG Cycle 9.

    returns: DataFrame
    """

    df = _cycle("male", "2013-2015")

    df["cmmarrhx"] = df.mardat01

    # Fill in educational variables
    df["bdegree"] = (df["hieduc"] >= 12).where(df["hieduc"].notna())
    df["anycoll"] = df["hieduc"] >= 10
    df["hieduc"] = df["hieduc"].replace(
        range(5, 16), [1, 1, 1, 2, 4, 5, 7, 8, 9, 11, 10]
    )

    df["evrmarry"] = df.evrmarry == 1
    df["divorced"] = df.marend01 == 1
    df["separated"] = df.marend01 == 2
    df["widowed"] = df.marend01 == 3
    df["stillma"] = (df.fmarno == 1) & (df.fmarital == 1)

    df = df.rename(columns={"biokids": "numbiokid"})
    df["cycle"] = 9
    clean_resp(df)
    return df


def read_male_resp_2017():
    """Reads respondent data from NSFG Cycle 10.

    returns: DataFrame
    """

    df = _cycle("male", "2015-2017")

    # since cmbirth and cmmarrhx are no longer included, we reconstruct them.
    # `ager` is the integer age at interview, so the true age lies in
    # [ager, ager + 1) and the best single guess is ager + 0.5 -- half a year
    # OLDER than reported. Turning that into a birth date means going back
    # ager years and six further months, which is why the term is -6: it moves
    # the birth date earlier, making the person older, not younger.
    #
    # mardat01 is a year with no month, so mid-year is the best guess there;
    # that one is +6 because it moves the marriage date later within its year.
    # Validated against cycle 9, where the true cmbirth is on the file:
    # -6 gives bias -0.002 yr and RMSE 0.290 yr, against +0.998 / 1.039
    # for the +6 this replaced. See Task 14 on the project board.
    df["cmbirth"] = df.cmintvw - df.ager * 12 - 6
    df["cmmarrhx"] = (df.mardat01 - 1900) * 12 + 6

    # Fill in educational variables
    df["bdegree"] = (df["hieduc"] >= 12).where(df["hieduc"].notna())
    df["anycoll"] = df["hieduc"] >= 10
    df["hieduc"] = df["hieduc"].replace(
        range(5, 16), [1, 1, 1, 2, 4, 5, 7, 8, 9, 11, 10]
    )

    df["evrmarry"] = df.evrmarry == 1
    df["divorced"] = df.marend01 == 1
    df["separated"] = df.marend01 == 2
    df["widowed"] = df.marend01 == 3
    df["stillma"] = (df.fmarno == 1) & (df.fmarital == 1)

    df = df.rename(columns={"biokids": "numbiokid"})
    df["cycle"] = 10

    # Instead of calling clean_resp, we have to customize
    # clean_resp(df)

    df["agemarry"] = (df.cmmarrhx - df.cmbirth) / 12.0
    # `ager` is left as the file reports it: an integer in these cycles. It used
    # to be overwritten with (cmintvw - cmbirth)/12, which is just ager + 0.5 --
    # the midpoint of the year the reported age allows. That looks like a more
    # precise age but carries no more information, and it made the male
    # respondents inconsistent with the female ones, where `ager` stays integer.
    # The uncertainty is handled explicitly downstream; see nsfg.intervals.

    # if married, we need agemarry; if not married, we need age
    df["missing"] = np.where(df.evrmarry, df.agemarry.isnull(), df.ager.isnull())

    month0 = pd.to_datetime("1899-12-15")
    dates = [month0 + pd.DateOffset(months=cm) for cm in df.cmbirth]
    df["year"] = pd.DatetimeIndex(dates).year - 1900

    digitize_resp(df)
    return df


def read_male_resp_2019():
    """Reads respondent data from NSFG Cycle 11.

    returns: DataFrame
    """

    df = _cycle("male", "2017-2019")

    # since cmbirth and cmmarrhx are no longer included, we reconstruct them.
    # `ager` is the integer age at interview, so the true age lies in
    # [ager, ager + 1) and the best single guess is ager + 0.5 -- half a year
    # OLDER than reported. Turning that into a birth date means going back
    # ager years and six further months, which is why the term is -6: it moves
    # the birth date earlier, making the person older, not younger.
    #
    # mardat01 is a year with no month, so mid-year is the best guess there;
    # that one is +6 because it moves the marriage date later within its year.
    # Validated against cycle 9, where the true cmbirth is on the file:
    # -6 gives bias -0.002 yr and RMSE 0.290 yr, against +0.998 / 1.039
    # for the +6 this replaced. See Task 14 on the project board.
    df["cmbirth"] = df.cmintvw - df.ager * 12 - 6

    # Fill in educational variables
    df["bdegree"] = (df["hieduc"] >= 12).where(df["hieduc"].notna())
    df["anycoll"] = df["hieduc"] >= 10
    df["hieduc"] = df["hieduc"].replace(
        range(5, 16), [1, 1, 1, 2, 4, 5, 7, 8, 9, 11, 10]
    )

    df["cmmarrhx"] = (df.mardat01 - 1900) * 12 + 6

    df["evrmarry"] = df.evrmarry == 1
    df["divorced"] = df.marend01 == 1
    df["separated"] = df.marend01 == 2
    df["widowed"] = df.marend01 == 3
    df["stillma"] = (df.fmarno == 1) & (df.fmarital == 1)

    df = df.rename(columns={"biokids": "numbiokid"})
    df["cycle"] = 11

    # Instead of calling clean_resp, we have to customize
    # clean_resp(df)

    df["agemarry"] = (df.cmmarrhx - df.cmbirth) / 12.0
    # `ager` is left as the file reports it: an integer in these cycles. It used
    # to be overwritten with (cmintvw - cmbirth)/12, which is just ager + 0.5 --
    # the midpoint of the year the reported age allows. That looks like a more
    # precise age but carries no more information, and it made the male
    # respondents inconsistent with the female ones, where `ager` stays integer.
    # The uncertainty is handled explicitly downstream; see nsfg.intervals.

    # if married, we need agemarry; if not married, we need age
    df["missing"] = np.where(df.evrmarry, df.agemarry.isnull(), df.ager.isnull())

    month0 = pd.to_datetime("1899-12-15")
    dates = [month0 + pd.DateOffset(months=cm) for cm in df.cmbirth]
    df["year"] = pd.DatetimeIndex(dates).year - 1900

    digitize_resp(df)
    return df


def read_male_resp_2023():
    """Reads respondent data from NSFG Cycle 12.

    returns: DataFrame
    """

    df = _cycle("male", "2022-2023").astype(float)

    # Fill in educational variables (note change of codes)
    df["bdegree"] = (df["hieduc"] >= 8).where(df["hieduc"].notna())
    df["anycoll"] = df["hieduc"] >= 5

    # since cmbirth and cmmarrhx are no longer included, we reconstruct them.
    # `ager` is the integer age at interview, so the true age lies in
    # [ager, ager + 1) and the best single guess is ager + 0.5 -- half a year
    # OLDER than reported. Turning that into a birth date means going back
    # ager years and six further months, which is why the term is -6: it moves
    # the birth date earlier, making the person older, not younger.
    #
    # mardat01 is a year with no month, so mid-year is the best guess there;
    # that one is +6 because it moves the marriage date later within its year.
    # Validated against cycle 9, where the true cmbirth is on the file:
    # -6 gives bias -0.002 yr and RMSE 0.290 yr, against +0.998 / 1.039
    # for the +6 this replaced. See Task 14 on the project board.
    df["cmbirth"] = df.cmintvw - df.ager * 12 - 6
    df["cmmarrhx"] = (df.mardat01 - 1900) * 12 + 6

    df["evrmarry"] = df.evrmarry == 1
    df["divorced"] = df.marend01 == 1
    df["separated"] = df.marend01 == 2
    df["widowed"] = df.marend01 == 3
    df["stillma"] = (df.fmarno == 1) & (df.fmarital == 1)

    df["cycle"] = 12

    # Instead of calling clean_resp, we have to customize
    # clean_resp(df)

    df["agemarry"] = (df.cmmarrhx - df.cmbirth) / 12.0
    # `ager` is left as the file reports it: an integer in these cycles. It used
    # to be overwritten with (cmintvw - cmbirth)/12, which is just ager + 0.5 --
    # the midpoint of the year the reported age allows. That looks like a more
    # precise age but carries no more information, and it made the male
    # respondents inconsistent with the female ones, where `ager` stays integer.
    # The uncertainty is handled explicitly downstream; see nsfg.intervals.

    # if married, we need agemarry; if not married, we need age
    df["missing"] = np.where(df.evrmarry, df.agemarry.isnull(), df.ager.isnull())

    month0 = pd.to_datetime("1899-12-15")
    dates = [month0 + pd.DateOffset(months=cm) for cm in df.cmbirth]
    df["year"] = pd.DatetimeIndex(dates).year - 1900

    digitize_resp(df)
    return df


# Survey cycle numbers are NSFG's own. The year is the end of the field period,
# which is how the readers are named.
CYCLES = {
    1982: 3,
    1988: 4,
    1995: 5,
    2002: 6,
    2010: 7,
    2013: 8,
    2015: 9,
    2017: 10,
    2019: 11,
    2023: 12,
}

# Male respondents were first interviewed in cycle 6 (2002).
MALE_YEARS = [y for y in CYCLES if y >= 2002]


def _readers(prefix, years):
    return {y: globals()[f"{prefix}_{y}"] for y in years}


def read_fem_resp(year):
    """Read the female respondent file for one survey cycle.

    year: end year of the field period, e.g. 2023 for the 2022-2023 cycle

    returns: DataFrame
    """
    readers = _readers("read_fem_resp", CYCLES)
    if year not in readers:
        raise ValueError(f"No female reader for {year}; have {sorted(readers)}")
    return readers[year]()


def read_male_resp(year):
    """Read the male respondent file for one survey cycle.

    year: end year of the field period, e.g. 2023 for the 2022-2023 cycle

    returns: DataFrame
    """
    readers = _readers("read_male_resp", MALE_YEARS)
    if year not in readers:
        raise ValueError(f"No male reader for {year}; have {sorted(readers)}")
    return readers[year]()


def read_female():
    """Female respondents of every cycle, one row each, harmonized.

    Columns a cycle doesn't have are NaN there; `cycle` says which survey a
    row comes from. Newest cycle first, as the extracts have always been.

    returns: DataFrame
    """
    frames = [read_fem_resp(year) for year in reversed(CYCLES)]
    return pd.concat(frames, ignore_index=True, sort=False)


def read_male():
    """Male respondents of every cycle (2002 on), one row each, harmonized.

    Oldest cycle first, as the extracts have always been.

    returns: DataFrame
    """
    frames = [read_male_resp(year) for year in MALE_YEARS]
    return pd.concat(frames, ignore_index=True, sort=False)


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
    assert len(df[df.evrmarry]) == 6841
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
    print("Cycle 10")
    resp10 = read_fem_resp_2017()
    validate_2017(resp10)

    print("Cycle 9")
    resp9 = read_fem_resp_2015()
    validate_2015(resp9)

    print("Cycle 8")
    resp8 = read_fem_resp_2013()
    validate_2013(resp8)

    print("Cycle 7")
    resp7 = read_fem_resp_2010()
    validate_2010(resp7)

    print("Cycle 6")
    resp6 = read_fem_resp_2002()
    validate_2002(resp6)

    print("Cycle 5")
    resp5 = read_fem_resp_1995()
    validate_1995(resp5)

    print("Cycle 4")
    resp4 = read_fem_resp_1988()
    validate_1988(resp4)

    print("Cycle 3")
    resp3 = read_fem_resp_1982()
    validate_1982(resp3)


if __name__ == "__main__":
    main()
