#!/usr/bin/env python3
"""Download the harmonized NSFG extracts this project publishes.

The readers in nsfg.marriage get the NSFG from pdt-nsfg's published data
release through pdt.load, which downloads and caches the files it needs on
first use (see nsfg.paths), so there are no raw NSFG files to fetch. `make data`
rebuilds data/interim from them.

To run the analysis notebooks without rebuilding, fetch the extracts that
clean_nsfg produces instead. They are published as a GitHub release, about
6 MB, and go to data/interim:

    python scripts/download_nsfg.py --i-accept-nchs-terms

NCHS distributes the NSFG under a data user agreement: statistical analysis
only, and no attempt to identify anyone. It applies to the extracts too. Read
it before running this:

    https://www.cdc.gov/nchs/policy/data-user-agreement.html

CPS and IPUMS extracts (cps_*.dta.gz, usa_*.csv.gz, jun24pub.csv) are NOT
covered. Those are user-specific extracts that have to be requested from
IPUMS and the Census Bureau; see codebooks/README.md and the notebooks that
use them.
"""

import argparse
import hashlib
import sys
import tempfile
import urllib.request
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_INTERIM = REPO_ROOT / "data" / "interim"

# Harmonized extracts written by notebooks/clean_nsfg, published as a release.
# A new release means a new tag and new checksums here; see the README.
EXTRACTS_TAG = "data-2026-12-01.1"
EXTRACTS_URL = (
    "https://github.com/AllenDowney/MarriageNSFG/releases/download/" + EXTRACTS_TAG
)
EXTRACTS = {
    "FemMarriageData.parquet": "11008df033eaf2b9b1c0afbd83003a0c6d4fda7c6119f42aa386a1010932add2",
    "MaleMarriageData.parquet": "0894efb62b9458b4043805a16c2bdc5cbba23d2726a3c1b5db3d5357fd33aa86",
    "marriage_nsfg_female.csv.gz": "4f96877ec1732c944745a09565ad623447d0df29eb665cee8fa9882c7a1f22a2",
    "marriage_nsfg_male.csv.gz": "f0ed1d24975b1de3dea9fbe94382b95d69e9b618a5ca098b87ee201827e08525",
}

TERMS = """
The National Survey of Family Growth public-use files are distributed by NCHS
under a data user agreement: use them for statistical reporting and analysis
only, make no attempt to identify anyone, and do not link them to individually
identifiable data. It covers the harmonized extracts as well.

Read the agreement before downloading:

    https://www.cdc.gov/nchs/policy/data-user-agreement.html

If you have read and accepted it, re-run with:

    --i-accept-nchs-terms
"""


def fetch(url, dest):
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(delete=False, dir=dest.parent) as tmp:
        urllib.request.urlretrieve(url, tmp.name)
        Path(tmp.name).replace(dest)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def do_extracts(force):
    """Download the harmonized extracts into data/interim and verify them."""
    print(f"Extracts from release {EXTRACTS_TAG} -> {DATA_INTERIM}\n")
    bad = 0
    for name, expected in EXTRACTS.items():
        dest = DATA_INTERIM / name
        if dest.exists() and not force:
            status = "present" if sha256(dest) == expected else "present, differs"
            print(f"  {name}  {status}")
            continue
        print(f"  {name}  downloading...", flush=True)
        fetch(f"{EXTRACTS_URL}/{name}", dest)
        if sha256(dest) != expected:
            print(f"  {name}  CHECKSUM MISMATCH; removed")
            dest.unlink()
            bad += 1
    if bad:
        print(f"\n{bad} file(s) failed verification")
        return 1
    print("\nDone. A local file marked 'differs' was built by `make data`;")
    print("use --force to replace it with the published one.")
    return 0


def main():
    p = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    p.add_argument(
        "--i-accept-nchs-terms",
        action="store_true",
        help="confirm you have read and accepted the NCHS data user agreement",
    )
    p.add_argument(
        "--extracts",
        action="store_true",
        help="accepted for compatibility; fetching the extracts is all this does",
    )
    p.add_argument(
        "--force", action="store_true", help="re-download files already present"
    )
    args = p.parse_args()

    if not args.i_accept_nchs_terms:
        print(TERMS)
        return 2
    return do_extracts(args.force)


if __name__ == "__main__":
    sys.exit(main())
