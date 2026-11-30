# MarriageNSFG

Harmonized National Survey of Family Growth data across survey cycles 3 (1982) through 12 (2022–2023), and analyses of US marriage patterns.

## Layout

| Path | What it holds |
|---|---|
| `nsfg/` | The package: cycle readers (over pdt-nsfg), cleaning, survival estimation, plotting |
| `notebooks/` | Analyses, as jupytext markdown. `notebooks/archive/` is unmaintained |
| `data/raw/` | Other source files (CPS, IPUMS, fertility tables) — not in the repo, see below |
| `data/interim/` | Harmonized output of `clean_nsfg`, regenerated not committed |
| `figures/` | Published figures and their write-ups |
| `codebooks/` | NSFG codebooks as greppable text |
| `archive/` | Vendored Think Stats code, kept for reference only |
| `PROJECT_BOARD.md` | Numbered tasks and their status |

## The data is not in this repository

The readers in `nsfg.marriage` read the NSFG through [pdt-nsfg](https://github.com/AllenDowney/pdt-nsfg), which holds NCHS's public-use files for every cycle used here in a common format, with NCHS's documentation as metadata: which codes are refused, don't know, not ascertained or inapplicable. This repository keeps its own analysis choices, the recodes that harmonize the cycles.

Until pdt-nsfg publishes its data as a release, `clean_nsfg` needs a pdt-nsfg checkout next to this one, with its data built:

```bash
git clone https://github.com/AllenDowney/pdt-nsfg ../pdt-nsfg
cd ../pdt-nsfg
make download ARGS=--accept-terms   # NCHS's files, after reading the terms
make data                           # the common-format files the readers use
```

Set `PDT_NSFG` to use a checkout somewhere else.

Anyone using the NSFG data agrees to the [NCHS Data User Agreement](https://www.cdc.gov/nchs/policy/data-user-agreement.html): statistical analysis only, and no attempt to identify respondents. The IPUMS extracts are kept out of git because IPUMS terms forbid redistribution, and CPS and IPUMS extracts must be requested from those providers directly. `data/` is gitignored and was purged from this repo's history in September 2026.

To run the analysis notebooks without building anything, download the harmonized extracts instead: about 6 MB, published as the [`data-2026-11-10` release](https://github.com/AllenDowney/MarriageNSFG/releases/tag/data-2026-11-10) and checked against SHA-256 sums. That release predates the switch to pdt-nsfg; see Task 22 on the project board for how the extracts changed.

```bash
python scripts/download_nsfg.py --i-accept-nchs-terms --extracts   # into data/interim
```

Only `clean_nsfg` needs pdt-nsfg. The extracts fall under the same NCHS agreement. Source: National Center for Health Statistics, National Survey of Family Growth. NCHS is not responsible for the harmonization or the analyses here.

## Getting started

```bash
make env          # creates the environment with mamba
conda activate MarriageNSFG
make install      # pip install -e ".[dev]"
make data         # rebuild data/interim from pdt-nsfg
make execute      # run the notebooks
```

## Editing a notebook

The markdown under `notebooks/` is the source of truth; edit the `.md`, not the `.ipynb`. Both are committed: the `.md` gives readable diffs, and the `.ipynb` carries the executed outputs so the analyses render on GitHub. Since the data is not in the repo, those stored outputs are the only way a reader sees results.

```bash
make notebooks    # .md -> .ipynb
make execute      # run them in place, populating outputs
make markdown     # .ipynb -> .md, to capture edits made in Jupyter
```

Commit the `.md` and the `.ipynb` together, or the two will drift.

## The pipeline

`notebooks/clean_nsfg.md` is the hub. It calls one reader per cycle out of `nsfg.marriage`, each of which reads pdt-nsfg's files through `read_pdt` and applies that cycle's recodes; `clean_nsfg` harmonizes them, concatenates, and writes the files every other notebook reads:

```
../pdt-nsfg/data/processed/nsfg-<release>-<table>.parquet
  -> nsfg.marriage  read_fem_resp(1982..2023) / read_male_resp(2002..2023), via read_pdt
     -> notebooks/clean_nsfg.md
        -> data/interim/FemMarriageData.parquet
        -> data/interim/MaleMarriageData.parquet
```

Cycle numbers are NSFG's own: cycle 3 is 1982, cycle 12 is 2022–2023.

## License

Code under the MIT License (see `LICENSE`). The survey data is not covered by it and is not distributed here.
