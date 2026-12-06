# MarriageNSFG Project Board

Numbered tasks for tracking work. Each task has a permanent number; add new tasks at the end. Update status as work progresses.

### Current focus (2026-12-02)

Nothing is in progress. The NSFG is read through pdt-nsfg's data release `data-2026-12-01.2`, cycles 3 (1982) to 13 (2024-2025); estimates are weighted with design-based intervals; the coarse dates from cycle 10 are imputed within their intervals. The harmonized extracts are release `data-2026-12-01.1`, still hash-identical to what the code builds.

Open:

- Task 22: Read the NSFG through pdt-nsfg — done but for one workaround. `load_nsfg` masks the zeros that pdt-nsfg #8 (`missing_by` on a concept leaking onto its member variables) puts in men's plain TIMESMAR and EVRCHILN. When #8 is fixed: bump the pin, delete the masking, and check the frame hashes.
- Task 23: A Bayesian model of first-marriage rates by cohort — proposed, not started. An RW2 over age for each cohort's log hazard, after OvertonParadox's, with the coarse dates in the likelihood. Design in `planning/bayesian_hazard.md`, revised after one external review.
- Task 25: Update the divorce analysis — all six stages done (2026-12-03): estimates, figures and `notebooks/divorce.md`, women from 1982 and men from 2002. Survey cycles disagree beyond sampling error for 1990s marriages (2011–2015 high for women); decided to note it and leave the intervals unchanged. Revised 2026-12-04 to standardize over three age bands under 30, by sex: the two bands missed the shift in age at marriage within the under-25 band. Divorce adds selection by the survey's age limits and competing risks (widowhood) to what the marriage analysis does. Design in `planning/divorce_update.md`. Published 2026-12-05 as [Recent Marriages Are More Stable](https://www.allendowney.com/blog/2026/12/05/recent-marriages-are-more-stable/), from `jb/divorce_2026.md`.

Done:

- Task 1: Reorganize the repo (`b6ab4cf`); data verified identical before and after.
- Task 2: Rebuild the conda environment. The env was later lost and is rebuilt under Task 22.
- Task 3: Commit 17 months of pending work (`5d3a315`).
- Task 4: Remove NSFG/IPUMS data from the repo and its history (`8c77151`).
- Task 5: The data download script, `scripts/download_nsfg.py`, covering all 29 NSFG files.
- Task 6: Update the analysis for cycle 12.
- Task 7: Cycle 12's education recode — not a defect.
- Task 8: PEP-8 rename and dispatch wrapper; verified byte-identical output.
- Task 9: Pandas landmines — the one live site was dead code.
- Task 10: Consolidated codebook metadata — closed as superseded by pdt-nsfg (2026-12-02).
- Task 11: Validation coverage; `nsfg/validate.py` and 15 unit tests.
- Task 12: `CLAUDE.md` (`7f8eccb`).
- Task 13: `thinkstats2` excised by deleting the unreachable code that used it.
- Task 14: Reconstructed `cmbirth` was a year off in cycles 10–12; fixed.
- Task 15: Columns `fertility` and `intent` referenced but the pipeline did not produce.
- Task 16: Weighted analysis instead of bootstrap resampling (2026-12-01). Design-based intervals (`nsfg/design.py`), tested against R's survey package; bands are 1.2–1.9x the bootstrap's, which understated them.
- Task 17: Every notebook executes end to end (2026-12-01), and `make execute` fails if one doesn't.
- Task 18: Age at marriage is interval-censored from cycle 10 (2026-12-01). Published curves and both survival notebooks impute dates inside each respondent's interval, combined by Rubin's rules (`design_curves`).
- Task 19: Pre-purge backup verified and deleted (2026-11-10).
- Task 20: The "NSFG may not be redistributed" claim corrected.
- Task 21: Harmonized extracts published as release `data-2026-11-10`.
- Task 24: Uniform imputation of coarse marriage dates (2026-12-02): small bias, mostly just before 18; the published estimates now use a triangular draw.

How the repo fits together, its traps and the notebook workflow are in `CLAUDE.md`. The overview, trap list and editing notes that used to be here described the repo before Task 1 (per-cycle readers, HDFs, the vendored Think Stats modules) and are in git history.

---

## Task 1: Reorganize the repo

**Status:** Done 2026-09-20 (`b6ab4cf`). Design in `planning/repo_reorganization.md`.

**Verified:** `clean_nsfg` runs from the new layout with zero errors, and both
HDFs come back with identical shapes, identical columns and identical frame
hashes to the pre-reorg versions. The restructure did not change a number.

**Context:** ~150 files in a flat root. `git status` reports 13 modified and 78 untracked paths, which makes it useless as a signal — a real change is invisible in the noise. Raw survey data, derived products, 49 loose figures, 2015-era vendored library code and active analysis all sit side by side.

The target layout separates them: `nsfg/` (an installable package), `notebooks/` (markdown source), `data/{raw,interim}/` (gitignored), `figures/`, `scripts/`, `planning/`, `tests/`.

**The one sequencing rule that matters:** do not restructure the repo and rebuild the environment at the same time. If both change at once and a figure shifts, there is no way to tell which caused it. The reorg is verified under the *current* environment first; the upgrade is a separate, separately-verified step.

### Scope

- [x] Back up (a byte copy of `.git`, not a mirror clone — see below) and copy the data out
- [x] Snapshot the verification baseline
- [x] Create `nsfg/` with `paths.py` anchored to the package, not the CWD
- [x] Port `EstimateHazardFunction` verbatim; archive the four legacy modules
- [x] Convert notebooks to markdown with jupytext
- [x] Delete the dead weight
- [x] Verify against the baseline on the unchanged environment
- [ ] **Still to do:** split `marriage.py` (1850 lines) into `readers.py`, `clean.py`,
      `survival.py`; rename `utils.py` to `plotting.py`
- [ ] **Still to do:** resolve the six duplicate definitions between `marriage.py`
      and `utils.py` (`underride`, `decorate`, `legend` identical; `value_counts`,
      `resample_rows_weighted`, `percentile_rows` divergent)

The two deferred items are internal refactors of a working module; they were held
back so the move itself stayed verifiable against an unchanged baseline.

### Two things learned the hard way

**`git clone --mirror` is not a backup of an LFS repo.** It copies no LFS
objects. The mirror came out at 86 MB against a 496 MB `.git`, and a clone from
it checked out zero files. A byte copy of `.git`, including `.git/lfs`, is what
is needed.

**`filter-repo` discards uncommitted changes to tracked files.** It checks out
the rewritten history. An uncommitted edit to `marriage.py` (adding `ftfmode`)
was lost and had to be re-applied; it was caught only because the reader was
tested afterwards. Commit everything before rewriting history.

---

## Task 2: Rebuild the conda environment

**Status:** Done. The env was later lost and rebuilt under Task 22, as `MarriageNSFG`
from `environment.yml`. Originally built 2026-09-20 as `MarriageNSFG-py313`, alongside
the then-current one. Design in `planning/environment.md`.

Python 3.13.15, numpy 1.26.4 → 2.5.3, scipy 1.18.1, matplotlib 3.11.2,
statsmodels 0.15.0, pyarrow 25.0.0, lifelines 0.30.3, pyreadstat 1.3.6.
`tables` is gone. Built with **mamba**, which resolved it in well under the time
conda was still spending on the same solve.

**One expectation did not hold.** pandas resolved to **2.3.3**, not 3.0 — that is
what conda-forge builds for 3.13. So the Copy-on-Write default that would make
`marriage.py:424`'s chained `fillna` behave differently is *not* in play, and
Task 9 stays a live issue rather than being forced by the upgrade. Getting
pandas 3.0 would mean taking it from pip instead, which is worth deciding
deliberately.

Smoke-tested: the package imports, the survival port works, `ReadFemResp2023`
returns the expected shape, and no warnings are raised.

**Context:** Three files disagree about what this project needs. `environment.yml` is from 2020, names an env (`NSFG`) that does not exist on this machine, and omits `lifelines`, `pyreadstat`, `statadict` and `seaborn` — all of which the code imports. `requirements.txt` is from 2025 and is roughly right. The `Makefile` bypasses `environment.yml` entirely and pip-installs `requirements-dev.txt` into a conda env called `MarriageNSFG`.

That install evidently never completed: `pytest`, `flake8`, `nbmake` and `nb_black` are all absent from the env, most likely because of the hard pin `nb_black==1.0.5`, which has been unmaintained since 2021. So `make tests` and `make lint` have not been runnable for some time.

The current env is Python 3.10.14 with pandas 2.2.3 and numpy 1.26.4 — pinned in time around September 2024.

### Scope

- [ ] One `environment.yml`, named `MarriageNSFG`, current Python
- [ ] Delete `requirements.txt`, `requirements-dev.txt`, `environment.yml~` (a stray backup from ThinkBayes2)
- [ ] Drop `nb_black`; format via `jupytext --pipe black` instead
- [ ] Replace `flake8` with `ruff`; add a real `pyproject.toml`
- [ ] Fix `make lint` / `make format` to point at `nsfg/`
- [ ] Re-verify against the baseline and triage every difference

---

## Task 3: Commit the 17 months of pending work

**Status:** Done 2026-09-20 (`5d3a315`).

**Context:** The last commit is `62df0b8`, 2025-04-29. Since then 13 tracked files have been modified — including `clean_nsfg.ipynb`, `marriage.py` and `utils.py` — and none of it is committed.

Worse, `fertility.ipynb` has **never been committed at all**. It is 1.8 MB of active analysis that produces 11 published figures, and it exists only on this machine. So does `.gitattributes`, and so do both 2022–2023 `.sas7bdat` files and the entire CPS line of work.

This is a separate task from the reorg because it is pure risk reduction and takes minutes. The commits made here will be rewritten by Task 4's history purge, but the *content* survives — that is the point.

### Scope narrowed during execution

The original scope said "commit the 13 modified files." That was wrong: five of
the thirteen are data, totalling 157 MB. Committing them would have pushed new
LFS objects that Task 4 then has to purge — and since GitHub does not drop
orphaned LFS objects without a support request, that makes the cleanup harder
rather than merely wasteful. `FemMarriageData.csv` compounds it: it is currently
a plain blob, so committing it converts it to LFS silently, invisibly in the diff.

- [x] Commit `fertility.ipynb`
- [x] Commit the eight modified code and notebook files
- [x] Commit `.gitattributes` — closes the broken-clone hole until Task 4 drops LFS
- [x] Deliberately leave the five data files uncommitted for Task 4

`clean_nsfg.ipynb` was committed as-is and still carries the Task 7 defect. That
is intentional — the snapshot and the fix are separate concerns, and the snapshot
was the urgent one.

---

## Task 4: Remove NSFG/IPUMS data from the repo and its history

**Status:** Done 2026-09-20 (`8c77151`); see the summary at the top.

**Context:** Two separate problems, both rooted in the same file.

**The data should not be published.** NSFG public-use files may not be redistributed. 28 files are currently tracked in git-LFS and have already been pushed to `github.com/AllenDowney/MarriageNSFG` — every cycle from 1982 through 2017–2019, plus `usa_00002.csv.gz`, which is IPUMS and carries its own restriction. Removing them going forward is not enough; they are in every historical commit. (Correction, 2026-11-10: the NSFG half of this was wrong — the NCHS agreement does not restrict redistribution of public-use files. The IPUMS file did need to go. See Task 20.)

**The repo is unusable from a fresh clone.** `.gitattributes` declares `*.hdf`, `*.csv`, `*.gz` as LFS, but it has never been committed — `git log --all -- .gitattributes` is empty. The pointers on GitHub are correct; a cloner just has no filter configuration to resolve them with. `git show HEAD:FemMarriageData.hdf` returns:

```text
version https://git-lfs.github.com/spec/v1
oid sha256:d9f16e4d4e38d7c0a5b39b9fe7e555b93663468c3942464bf19b6e63ba3e5889
size 110761660
```

That is what a clone gets, named `FemMarriageData.hdf`, and every notebook fails on it.

Once no data is tracked, **LFS has no remaining purpose** and `.gitattributes` can go entirely. That is also what takes `.git` from 486 MB down to something reasonable.

### Scope

- [ ] Verify the mirror backup from Task 1 restores before touching anything
- [ ] `git filter-repo --invert-paths` over `*.dat.gz`, `*.csv.gz`, `*.sas7bdat`, `*.dta.gz`, `*.hdf`, `*.dat`
- [ ] Re-add `origin` — filter-repo removes it by design
- [ ] Force-push
- [ ] Delete `.gitattributes`; drop LFS
- [ ] Write a real `.gitignore`: `data/`, `*.hdf`, generated `*.ipynb`, `.ipynb_checkpoints/`, `__pycache__/`, `.vscode/`, shelve files
- [x] Force-push (`8c77151`, 2026-09-20). Verified by cloning fresh: 32 MB,
      93 files, zero data files, package imports and paths resolve
- [x] ~~Request that GitHub purge the orphaned LFS objects.~~ Not needed (Allen, 2026-11-10). The objects are still stored on GitHub but nothing in the repository references them, and with the NSFG files cleared by Task 20 the only one that mattered was the IPUMS extract `usa_00002.csv.gz`.

### Out of scope

- Deciding whether the harmonized extracts (`marriage_nsfg_*.csv.gz`) could be published separately under their own terms. For now they are treated as data and gitignored.

---

## Task 5: Write the data download script

**Status:** Written 2026-09-20. `python scripts/download_nsfg.py --check`
reports all 29 files present.

**Context:** Once Task 4 lands, a clone has code and no data. `scripts/download_nsfg.py` closes that gap. Every file the readers need is available upstream at a stable path, with filenames matching exactly what the code expects:

| Cycle | Location |
|---|---|
| 2022–2023 | `ftp.cdc.gov/pub/Health_Statistics/NCHS/NSFG/NSFG-2022-2023-{FemResp,MaleResp}PUFData.sas7bdat` |
| 1973–2019 | `ftp.cdc.gov/pub/Health_Statistics/NCHS/Datasets/NSFG/*.dat` |
| Stata dictionaries | `.../Datasets/NSFG/stata/*.dct` |

Verified: a `HEAD` on the 2022–2023 female file returns `content-length: 86384640`, exactly the on-disk size.

**Two wrinkles.** CDC serves **uncompressed** `.dat`, while the readers expect `.dat.gz` — the script must compress after fetching. And NCHS gates the download *pages* behind a Data User's Agreement click-through, though the FTP paths themselves serve without one. The script should therefore state the terms and refuse to run without `--i-accept-nchs-terms`, rather than quietly fetching around a consent gate.

CPS and IPUMS extracts (`cps_00012.dta.gz`, `usa_00002.csv.gz`, `jun24pub.csv`) are **not** scriptable — IPUMS extracts are user-specific and built on request. Document how to recreate them instead.

### Two things NCHS does not provide directly

**NCHS serves uncompressed `.dat`; the readers expect `.dat.gz`.** The script
compresses after download.

**`1988FemRespDataLines.dat.gz` does not exist upstream** — that URL 404s. The
published 1988 file has *no line breaks at all*: it is one unbroken run of
30,022,850 bytes, exactly 8,450 records of 3,553 bytes. `ReadFemResp1988` reads
the line-delimited form, so the script derives it rather than fetching it. This
was only discoverable by probing; nothing in the repo recorded it.

### Scope

- [x] Terms notice plus a required `--i-accept-nchs-terms` flag
- [x] Per-cycle download and gzip
- [x] `--cycle` to fetch one cycle; `--check` to report what is present offline
- [x] Derive the 1988 line-delimited variant
- [x] Say plainly that CPS and IPUMS extracts are not covered — they are
      user-specific and must be requested from those providers
- [x] End-to-end tested against the live CDC servers: downloaded the 2002 cycle
      into an empty directory, and `ReadFemResp2002` / `ReadMaleResp2002` returned
      7,643 and 4,928 rows — matching the committed data exactly. The `.dct` files
      are byte-identical to the existing ones; the `.dat.gz` differ in size only
      because of gzip compression level, and decompress to identical bytes
- [ ] sha256 verification against known-good digests
- [ ] Do **not** re-fetch `1973NSFGData.dat` / `1976NSFGData.dat` — they were
      truncated locally and nothing reads them

---

## Task 6: Update the analysis for the 2022–2023 cycle

**Status:** Done; see the summary at the top. (Was blocked on Task 7.)

**Context:** This is the original motivation, and **most of it is already done**. The ETL already handles cycle 12 — `ReadFemResp2023` and `ReadMaleResp2023` exist, `clean_nsfg.ipynb` calls both, and both HDFs in the working tree already contain cycle 12:

| File | Shape | Cycle 12 n |
|---|---|---|
| `FemMarriageData.hdf` | (75769, 52) | 5,586 |
| `MaleMarriageData.hdf` | (38769, 43) | 4,371 |

What remains is downstream: re-run the analysis notebooks, refresh the figures, and update the write-ups.

**One caveat has to be stated in the write-ups.** Weighted `bdegree` among women
25–45 rises 0.378 → 0.465 between cycles 11 and 12, against typical cycle-to-cycle
moves of 1–4 points. The recode is correct (Task 7), so this is either real
educational change over a six-year gap or an artifact of the 2022–2023 cycle's
move to web self-administration and its lower response rate — most likely some of
both. Any claim about education and marriage that leans on the cycle-12 point
needs to acknowledge it.

### Scope

- [ ] Re-run `marriage_education`, `marriage_education_cps`, `fertility`, `intent`, `marriage_lifelines`, `agebaby_lifelines`
- [ ] Refresh `figures/*.png` and the `.md` write-ups
- [ ] State the cycle-12 education caveat wherever a cycle-12 education estimate appears
- [ ] Check the cycle-11 → cycle-12 boundary on every other derived variable too — `hieduc` came out clean, but nothing else has been checked
- [ ] Compare cycle 12 against an external benchmark (CPS educational attainment for the same years) to separate real change from mode effect

---

## Task 7: Is cycle 12's education recode wrong?

**Status:** Resolved 2026-09-20 — **not a defect.** The recode is correct. A
separate, real question about the cycle-12 education distribution is recorded
below and moves to Task 6. No longer blocks Task 6.

**How it looked:** Cycles 5–11 compute `bdegree` and `anycoll` on the raw
`hieduc` scale and then remap it, while cycle 12 uses different-looking cutoffs
and no remap:

```python
# cycles 5-11
df["bdegree"] = (df["hieduc"] >= 12).where(df["hieduc"].notna())
df["anycoll"] = df["hieduc"] >= 10
df["hieduc"]  = df["hieduc"].replace(range(5, 16), [1,1,1,2,4,5,7,8,9,11,10])

# cycle 12 (marriage.py:1228)
df["bdegree"] = (df["hieduc"] >= 8).where(df["hieduc"].notna())
df["anycoll"] = df["hieduc"] >= 5
```

Cycle 11 has zero respondents at `hieduc` 3 and 6 while cycle 12 has 2.7% and
6.3%, and unweighted `bdegree` among women 25–45 jumped 0.334 → 0.503. That
looked like two incompatible scales.

**What the codebook says.** From `codebooks/2022-2023-FemResp-Codebook.txt`,
cycle 12's `HIEDUC` is:

| | | | |
|---|---|---|---|
| 1 Less than HS completion | 4 High school graduate | 7 Associate: academic | 10 Professional degree |
| 2 12th grade, no diploma | 5 Some college, no degree | 8 Bachelor's degree | 11 Doctoral degree |
| 3 GED or equivalent | 6 Associate: occup/tech/voc | 9 Master's degree | |

So `hieduc >= 8` is exactly "Bachelor's or higher" and `hieduc >= 5` is exactly
"some college or more". **Both cutoffs are right.**

And the old remap `[1,1,1,2,4,5,7,8,9,11,10]` maps the pre-2022 scale *onto this
same coding* — that is what it is for. It never produces 3 or 6 because the older
scale could not distinguish a GED from a high school diploma, nor academic from
vocational associate degrees. That is a documented limit of harmonizing the two
scales, not a bug. The male file uses identical coding, so `ReadMaleResp2023` is
correct too.

**What is real, and belongs to Task 6.** Weighting halves the jump but does not
remove it:

| cycle | 9 | 10 | 11 | 12 |
|---|---|---|---|---|
| `bdegree`, unweighted | .320 | .353 | .334 | .503 |
| `bdegree`, weighted by `finalwgt` | .380 | .388 | .378 | **.465** |
| `anycoll`, weighted | .674 | .689 | .674 | **.742** |

An 8.7-point weighted rise in one cycle against a typical 1–4 points is still
large. The likely explanation is not the recode but the survey: the 2022–2023
cycle moved to web self-administration with a substantially lower response rate,
which plausibly skews the respondent pool toward higher education in a way the
weights do not fully correct. That is a caveat the analysis has to state, not
code to fix.

### Scope

- [x] Read the 2022–2023 codebook entry for `hieduc` — cached in `codebooks/`
- [x] Confirm the cycle-12 cutoffs against it — both correct
- [x] Confirm the cycles 5–11 remap targets the same coding — it does
- [x] Check the male file — identical coding
- [x] Re-check the discontinuity with weights applied
- [x] Carry the weighted cycle-12 education shift into Task 6 as a stated caveat
- [x] Sweep every other derived variable across the cycle-11/12 boundary — `tubs`,
      `hyst` (both 1=Yes/5=No, verified in the codebook) and `agebaby1` (only
      sentinel 97, already handled) all came back clean. The sweep did find
      Task 14, in a different place
- [ ] Still worth doing: a cross-cycle continuity check in the validation suite
      (Task 11), which would have answered this in seconds

### Lesson for Task 10

This took a codebook lookup to settle, and the codebook was not in the repo. It
is now. The same question will recur for every derived variable at every cycle
boundary, which is the argument for the consolidated variable table.

---

## Task 8: PEP-8 rename

**Status:** Done 2026-09-20.

**Verified:** re-ran the full ETL after the rename, after the deletions, and
after adding the dispatchers. The extracts came back with identical shapes,
columns and frame hashes each time. The rename changed nothing, which is the
only acceptable outcome for a mechanical rename.

### What was renamed, and what was not

39 module-level functions in `marriage.py` — 78 replacements there and 44 across
the active notebooks. Left alone deliberately:

- `FixedWidthVariables` is a **class**; CapWords is correct PEP-8.
- `nsfg/survival.py` keeps its CamelCase methods. It was ported verbatim and
  Task 13 replaces it with `empiricaldist`, so renaming would be churn.
- `notebooks/archive/` was reverted. The first pass rewrote it too, which broke
  calls into the legacy modules that *keep* CamelCase — `thinkstats2.ReadStataDct`
  became `thinkstats2.read_stata_dct`, which does not exist. Caught by grepping
  for snake_case calls on legacy module names.

### Two dead functions removed, and a dependency with them

`read_fem_resp(dct_file, dat_file)` and `read_stata(dct_file, dat_file)` were a
parallel, never-called implementation of what `read_resp` does. Nothing in the
package called them, and `validate_sex_ratio`'s eight calls to `read_fem_resp`
sit inside functions that are never invoked — which is why that notebook runs
clean despite referencing an undefined name.

Deleting them freed the name for the dispatcher, and made
`from statadict import parse_stata_dict` dead. **`statadict` is dropped from the
dependencies** — its only use was the function that was removed.

### The dispatcher

```python
CYCLES = {1982: 3, 1988: 4, 1995: 5, 2002: 6, 2010: 7,
          2013: 8, 2015: 9, 2017: 10, 2019: 11, 2023: 12}
MALE_YEARS = [y for y in CYCLES if y >= 2002]   # men first interviewed in 2002

read_fem_resp(2023)    # -> read_fem_resp_2023()
read_male_resp(1982)   # -> ValueError, listing the years that exist
```

### `clean_nsfg` was deliberately not converted to a loop

The original plan said the dispatcher would let `clean_nsfg` "become a loop over
cycles instead of 17 hand-written calls". On inspection that is the wrong change.
Each cycle is not just a call — it is a call, its `validate_*` assertions, and a
handful of per-cycle checks (`value_counts` on `bdegree`, `fmarital`, `rwant`, a
plot of `want_yes` by age). The notebook is titled "Validate NSFG data"; the
hand-written sections exist *because* each cycle gets inspected on its own.

A loop would collapse ten deliberate inspections into one opaque `pd.concat`.
The dispatcher is still worth having — for tests, for the validation suite in
Task 11, and for new code that wants a cycle by year — but the ETL notebook keeps
its per-cycle structure.

**Context:** `marriage.py` used CamelCase throughout (`ReadFemResp1982`, `EstimateSurvivalByCohort`, `Validate2017`). `utils.py` is already fully snake_case, as is every notebook that uses only `utils`.

The rename looks large and is not. There are 184 CamelCase functions in the repo, but 145 of them are in the four legacy Think Stats modules, which Task 1 archives. What is left:

| Scope | Count |
|---|---|
| Functions in `marriage.py` | 39 |
| Internal call sites in `marriage.py` | ~51 |
| Call sites in `clean_nsfg` | 23 |
| Call sites in every other current notebook | **0** |

**Sequence it after Task 1**, for two reasons: archiving the legacy stack removes 145 functions from scope, and the jupytext conversion means the 23 call sites are edited as markdown text rather than notebook JSON.

Then add a dispatch wrapper, so `clean_nsfg` becomes a loop instead of 17 hand-written calls:

```python
CYCLES = {1982: 3, 1988: 4, 1995: 5, 2002: 6, 2010: 7,
          2013: 8, 2015: 9, 2017: 10, 2019: 11, 2023: 12}

def read_fem_resp(year):
    return _FEM_READERS[year]()
```

### Scope

- [ ] Rename the 39 functions one-for-one
- [ ] Update the internal call sites
- [ ] Update the 23 call sites in `clean_nsfg.md`
- [ ] Add `read_fem_resp(year)` / `read_male_resp(year)` and the `CYCLES` registry
- [ ] Rewrite `clean_nsfg` as a loop over cycles
- [ ] Verify the output is unchanged — this task must not move a number

---

## Task 9: Fix the pandas landmines

**Status:** Done; the one live site was dead code. See the correction below.

### Correction to an earlier claim on this board

An earlier revision described `marriage.py:424` (now 425) as "on the live path"
and "the one that matters", on the grounds that `marriage.py` is imported by the
current notebooks. That was wrong. Being imported is not being called:
`FillMissingColumn` is referenced only from two **commented-out** lines
(`marriage.py:385-386`) and from its own definition. Nothing invokes it.

This was caught by testing rather than reading. Running the full ETL under
Python 3.13 / pandas 3.0.6 / numpy 2.5.3 produced **byte-identical output** —
same shapes, columns and frame hashes as Python 3.10 / pandas 2.2.3 / numpy
1.26.4. If the chained `fillna` had been on the live path, Copy-on-Write would
have changed the result.

So it is a latent bug in dead code: worth fixing or deleting, not worth blocking
on. The honest conclusion is that this repo has **no demonstrated pandas-3
breakage at all**.

**Context:** The code carries patterns that modern pandas has removed or made into silent no-ops. These do not raise:

| Location | Pattern | Consequence |
|---|---|---|
| `marriage.py:424` | `group[colname].fillna(fill, inplace=True)` | **Live path.** Chained assignment — under Copy-on-Write it succeeds and fills nothing, silently changing survival results |
| `nsfg.py:45–50` | `df.col.replace(..., inplace=True)` ×5 | Same, in legacy code |
| `survival.py:569,665` | Same | Same |
| `nsfg.py:71` | `.iteritems()` | Removed in pandas 2.0 — **already broken** on the installed version |
| `survival.py:307` | `pd.Series(index=ts)` with no `dtype` | Deprecated |

`marriage.py:424` is the one that matters. It is on the path every current run takes, it will not error, and a corrected version is *expected to change results* — because the current one is not doing its job. That is a fix, not a regression, but it needs to be verified deliberately rather than absorbed into a larger diff.

### Scope

- [ ] Fix `marriage.py:424` and verify the before/after difference explicitly
- [ ] Fix the legacy sites if those modules survive Task 1; otherwise they leave with the archive
- [ ] Add `-W error::FutureWarning` to the test run so the next one of these surfaces early

---

## Task 10: Consolidated codebook metadata

**Status:** Closed as superseded (2026-12-02).

pdt-nsfg now does what this task set out to do. It carries every variable this analysis reads, in every release, with NCHS's codes, labels and missing codes typed from the documentation, and its concepts name which variable holds the same fact in each release. On this side, the `FEMALE` and `MALE` maps in `nsfg/marriage.py` are the variable table: one entry per output column, a pdt-nsfg variable or concept, with every recode written once in `read_female` and `read_male`. `FemMarriageData.txt` is gone. `codebooks/` stays, for grepping the question text. The unchecked items below were not done and are not needed.

**Context:** The harmonization logic in `marriage.py` encodes a great deal of per-cycle knowledge — which variable holds education in which cycle, which sentinel values mean "refused", which cycles dropped `cmbirth` and need it reconstructed — and it is all implicit in the reader functions. `FemMarriageData.txt` was an attempt at documenting it, but it is 885 bytes, describes cycles 3–9 only, and predates most of the current columns.

Task 7 is a direct consequence: a coding change between cycles was invisible because nothing compares codings across cycles.

The goal is one harmonized variable table — for each output column, which source variable it comes from in each cycle, what the value coding is, and what recoding is applied.

**Started 2026-09-20.** The 2022–2023 codebooks and recode specs are now cached
as greppable text in `codebooks/`, fetched by `scripts/fetch_codebooks.py`. That
is 3.5 MB of text standing in for 24 MB of PDFs, and it is what settled Task 7.
NCHS documentation is a US government work in the public domain, so unlike the
microdata it can live in the repo.

```bash
python scripts/fetch_codebooks.py          # fetch anything missing
python scripts/fetch_codebooks.py --list   # show what is cached
grep -A16 '^HIEDUC$' codebooks/2022-2023-FemResp-Codebook.txt
```

Still to do: the older cycles, and the distillation into a real table.

### Scope

- [x] Cache the 2022–2023 codebooks and recode specs as text
- [ ] Extend `fetch_codebooks.py` to the 2002–2019 cycles
- [ ] Read the per-cycle codebooks for the variables actually used
- [ ] Build one machine-readable variable table (CSV or YAML in `nsfg/`)
- [ ] Cross-check it against what the readers actually do — discrepancies here are bugs
- [ ] Delete `FemMarriageData.txt` once it is superseded
- [ ] Consider driving the readers from the table rather than hand-coding each one

---

## Task 11: Validation coverage

**Status:** Done 2026-09-20. `make validate` (needs data) and `make tests` (does not).

`nsfg/validate.py` has three checks:

**Per-cycle counts** for all 17 readers, measured rather than assumed. The
existing `validate_*` functions asserted row counts only from 2002 on, and
covered no male reader; the table now carries rows and ever-married counts for
every cycle.

**Reconstructed-age feasibility.** For cycles 10+, `cmbirth` is derived from the
integer age at interview, so the implied age must fall in `[ager, ager+1)`.
Verified against the real bug: the pre-Task-14 `+6` offset raises, and the old
male `0` offset passes but warns, because it is biased half a year low without
ever being impossible. All 17 readers now report an offset of exactly +0.500.

**Cross-cycle continuity**, flagging variables that jump at a boundary by more
than a multiple of the typical step. On the current data it surfaces `mardat01`
and `mardis01` at 9→10 (where the year-based variables replaced the
century-month ones) and `ager` at 9→10 — the meaning change that caused Task 14.

15 unit tests in `tests/`, none needing survey data. `archive/marriage_test.py`
and `archive/survival_test.py` are deleted; the former tested two functions that
never existed.

### A bug in the checker, not the readers

The first run failed male 2017 with offsets swinging ±0.5. That was the check's
fault: the male readers *overwrite* `ager` with the implied fractional age, so it
arrives as `int + 0.5` there and as a raw integer on the female side, and
`round()` sends 30.5 down but 31.5 up. `floor()` recovers the reported integer
age under both conventions.

**Context:** There were three layers of testing and all three had holes.

`marriage.py` has `Validate1982` through `Validate2019` driven by `main()` — real assertions against known row counts and value distributions. But `main()` only exercises cycles 3–10. **There is no `Validate2023`**, none for 2019, and **none for any male reader** — so 9 of the 17 readers have no validation at all, including both readers for the new cycle.

`marriage_test.py` calls `marriage.MakeSurvivalFunction` and `marriage.EstimateHazardFunction`. Neither exists. Both tests raise `AttributeError`.

`survival_test.py` is the only test that would pass, and it tests the legacy module.

`make tests` runs `pytest --nbmake *.ipynb`, which would execute every notebook including the four that import the nonexistent `nsfg3`.

### Scope

- [ ] Write `Validate2023` for both female and male
- [ ] Write validators for the male readers
- [ ] Rewrite `marriage_test.py` against the real API
- [ ] Add a cross-cycle continuity check (from Task 7) that flags discontinuities in derived variables at cycle boundaries
- [ ] Fix `make tests` to run the unit tests, and the notebooks only when data is present

---

## Task 12: Write `CLAUDE.md`

**Status:** Done 2026-09-20 (`7f8eccb`); this section was not updated at the time.

**Context:** The traps in this repo are not guessable, and the "Traps" section at the top of this board is the raw material. A future session needs to know that readers assume the CWD is the repo root, that four notebooks import a module that does not exist, that three notebooks are nbformat v3, that `marriage.py` and `utils.py` collide on six names, and that the markdown is the source of truth and the `.ipynb` is generated.

Write this **after** Task 1, so it documents the layout that exists rather than the one being replaced.

### Scope

- [ ] Layout and where things belong
- [ ] The jupytext round-trip, and the rule that `.ipynb` is never edited
- [ ] The data situation: not in the repo, fetched by script (IPUMS not redistributable; NSFG kept out for size, see Task 20)
- [ ] Cycle numbering (3 = 1982 … 12 = 2022–2023)
- [ ] The verification ritual: baseline, change, compare

---

## Task 13: Excise `thinkstats2` in favor of `empiricaldist`

**Status:** Resolved 2026-09-20 by deleting the code, not porting it.

**Why the plan changed.** The task assumed `nsfg/survival.py` was on the live
path. It was not. A reachability analysis from the live entry points found that
nothing calls `estimate_survival`, `estimate_survival_by_cohort`,
`make_predictions`, `make_survival_ci`, `plot_survival_functions`,
`propensity_match`, `add_errors`, `fill_missing_column`, `jitter`,
`resample_resps`, or either Canada stub — not the active notebooks, not the
archived ones. Active analysis has used `lifelines` through
`utils.make_kmf_map` all along.

So `nsfg/survival.py` existed to support functions nobody called. Porting it to
`empiricaldist` would have been polishing dead code. All 12 functions and the
module are deleted — 253 lines plus the port — and the extracts come back with
identical frame hashes.

`archive/` keeps the vendored Think Stats modules as reference material.

One methodological note: the first reachability pass reported only 5 dead
functions, because it matched names in docstrings. `estimate_survival_by_cohort`
looked reachable purely because `utils.make_kmf_map` mentions it in prose.
Stripping docstrings and comments before the search took the count from 5 to 12.

**Context:** Task 1 archives the four vendored Think Stats modules but ports `EstimateHazardFunction`, `HazardFunction` and `SurvivalFunction` into `nsfg/survival.py` **verbatim** — about 150 lines, minus the `MakeCdf`/`MakePmf`/`RemainingLifetime` methods, which are the only part that actually needs `thinkstats2`. That port is deliberately mechanical so it cannot change a number, which is what makes Task 1's verification meaningful.

This task replaces that ported code with the modern equivalents, all of which are already dependencies and already used by the other half of this codebase:

| Ported Think Stats | Replacement |
|---|---|
| `SurvivalFunction` | `empiricaldist.Surv` — `make_hazard()`, `make_cdf()`, `make_pmf()` |
| `HazardFunction` | `empiricaldist.Hazard` — `make_surv()` |
| `EstimateHazardFunction(complete, ongoing)` | `lifelines.KaplanMeierFitter`, as `utils.make_kmf_map` already does |
| `Hist`, `Pmf`, `Cdf` | `empiricaldist.Hist`, `Pmf`, `Cdf` |

**This is separate because it can change results.** The old estimator computes `lams[t] = ended / at_risk` with its own tie handling; lifelines may differ at tied event times. Folded into the reorg, it would make "did the reorganization change anything?" unanswerable. Done on its own, any difference is attributable and can be judged on its merits.

The payoff beyond deleting 116 KB of vendored 2015 code: the modern notebooks already use lifelines, so this puts the whole repo on one estimator instead of two.

### Scope

- [ ] Replace `EstimateSurvival` with a lifelines implementation returning `empiricaldist.Surv`
- [ ] Update `EstimateSurvivalByCohort` and `MakePredictions` to match
- [ ] Port `survival_test.py` to the new API
- [ ] Compare survival curves before and after; account for every difference at tied event times
- [ ] Delete `archive/thinkstats2.py`, `thinkplot.py`, `survival.py`, `nsfg.py`

---

## Task 14: Reconstructed `cmbirth` was off by a year in cycles 10–12

**Status:** Fixed 2026-09-20 in `marriage.py`. **The HDFs are now stale and must
be regenerated** before any analysis — that is the first step of Task 6.

**Context:** Found by sweeping every derived variable across the cycle-11/12
boundary after Task 7 came back clean. This one was older and much larger.

From cycle 10 (2015–2017) the PUF stopped including `cmbirth` and `cmmarrhx`, so
both are reconstructed from interview date and age. The two pipelines did it
differently, and both were wrong:

```python
# before -- female 2017 / 2019 / 2023
df["cmbirth"]  = df.cmintvw - df.ager * 12 + 6
df["cmmarrhx"] = (df.mardat01 - 1900) * 12 + 6
# before -- male 2017 / 2019 / 2023
df["cmbirth"]  = df.cmintvw - df.ager * 12
df["cmmarrhx"] = (df.mardat01 - 1900) * 12
```

In the reconstructed cycles `ager` is the **raw integer** age, because those
readers bypass `clean_resp` (which, for cycles ≤ 9, overwrites `ager` with the
exact fractional age from the true `cmbirth`). Raw `ager` is the floor of exact
age — measured on cycle 9, `exact − ager` runs 0.000 to 1.000 with mean 0.498. So
birth falls somewhere in the year *before* `cmintvw - ager*12`, and the midpoint
is **−6**, not +6.

**Validated against cycle 9**, the last cycle carrying a true `cmbirth`, by
reconstructing from its raw integer `ager` and comparing:

| formula | bias | RMSE |
|---|---|---|
| `+6` (female, before) | **+0.998 yr** | 1.039 |
| `0` (male, before) | +0.498 yr | 0.576 |
| `−6` (now) | **−0.002 yr** | 0.290 |

### Correction to an earlier claim on this board

An earlier revision said "`agemarry` is safe — the `+6` cancels in the
difference." That was wrong. It cancels only when comparing the *female and male*
formulas to each other, which is why both pipelines agreed and the error hid.
Against the truth, both understated `agemarry` by exactly one year:

| cycle 12, mean | before | after |
|---|---|---|
| `agemarry`, female | 25.205 | **26.205** (+1.000) |
| `agemarry`, male | 26.624 | **27.624** (+1.000) |
| birth year, female | 90.856 | 89.856 (−1.000) |

`agemarry` is this project's headline variable. It was one year too low in the
three most recent cycles and correct in all earlier ones, so the cross-cycle
trend was distorted in the direction that **understates the shift toward later
marriage**.

Cohort assignment moves too: for cycle 12 the 1970s birth cohort goes from 796 to
947 respondents and the 2000s from 1249 to 1110.

**Independent check.** The cycle 9 → 10 discontinuity narrows as it should. For
the 1970s cohort, which is well covered in both cycles, mean `agemarry` goes from
23.43 (cycle 9, real `cmbirth`) versus 22.48 before the fix — a gap of −0.95 — to
23.20 after, a gap of −0.23. The 1960s cohort still shows −1.06, but NSFG samples
ages 15–49, so by 2015–2017 that cohort is only partly in scope and the two
cycles are not observing the same people.

### Scope

- [x] Female `cmbirth` `+6` → `−6` in `ReadFemResp2017`, `2019`, `2023`
- [x] Male `cmbirth` `0` → `−6` in `ReadMaleResp2017`, `2019`, `2023`
- [x] Male `cmmarrhx` `0` → `+6`; `mardat01` is a year, so mid-year is the midpoint
- [x] Validate the offset against cycle 9's true `cmbirth`
- [x] Quantify the effect on `agemarry` and cohort assignment
- [x] Replace the stale "off by up to 12 months" comment with the derivation
- [x] **Regenerate `FemMarriageData.hdf` and `MaleMarriageData.hdf`** — done
      2026-09-20 by re-running `clean_nsfg.ipynb`; all 310 cells executed with
      no errors, row counts and shapes identical
- [ ] Re-run the analysis notebooks and compare survival curves (Task 6)
- [ ] Add the feasibility assertion to the validation suite (Task 11): implied age
      from `cmbirth` must lie in `[ager, ager+1)`
- [ ] Check whether any published figure needs a correction note

### Result of regenerating the HDFs

The change is exactly as narrow as predicted. Cycles 3–9, which carry a real
`cmbirth`, are untouched at +0.000. Cycles 10–12 move by exactly +1.000, both
sexes. Shapes and per-cycle row counts are identical.

| mean `agemarry`, ever-married | c9 | c10 | c11 | c12 |
|---|---|---|---|---|
| female, before | 24.271 | **23.549** | 24.100 | 25.205 |
| female, after | 24.271 | **24.549** | 25.100 | 26.205 |
| male, before | 26.060 | **25.684** | 25.952 | 26.624 |
| male, after | 26.060 | **26.684** | 26.952 | 27.624 |

**The artifact was creating a spurious reversal in the headline trend.** In the
old data, age at first marriage *fell* between cycle 9 and cycle 10 — from 24.27
to 23.55 for women, and from 26.06 to 25.68 for men — a visible dip suggesting
people had started marrying younger in 2015–2017. That dip was entirely the
reconstruction error. Corrected, both series rise monotonically across all ten
cycles.

Anyone who read the pre-fix figures would have seen a reversal that did not
happen. This is the strongest argument for the correction-note item below.

Cohort assignment also moves: the female 2000s birth cohort loses 513
respondents and the 1960s gains 244.

### Why this was missed

Nothing checked a reconstructed variable against the constraint it has to
satisfy, and the female and male pipelines were wrong in ways that left them
agreeing with each other. A one-line assertion would have caught it in 2018.

---

## Task 15: `fertility.ipynb` and `intent.ipynb` reference columns the pipeline does not produce

**Status:** Done; see the summary at the top. (Confirmed 2026-09-20, when it
blocked the fertility and intent half of Task 6.)

**Context:** Found by re-running all six analysis notebooks after the Task 14
fix. Four ran clean; two did not, and the cause is pre-existing rather than
anything the fix introduced — the column sets in `FemMarriageData.hdf` are
byte-for-byte identical before and after, and none of the missing columns is
present in either.

| Notebook | Errors | Missing columns |
|---|---|---|
| `fertility.ipynb` | 36 | `birth_group`, `ftfmode`, `intent_yes`, `strl_yes` |
| `intent.ipynb` | 15 | `ftfmode` |

`clean_nsfg` produces `rwant`, `intent`, `wantkid2` and `want_yes` — so
`intent_yes` looks like a rename that never propagated, and `strl_yes` and
`birth_group` are derived columns whose defining cells no longer exist. `ftfmode`
(interview mode) is a 2022–2023 variable that no reader extracts.

This is consistent with `fertility.ipynb` never having been committed until
today: it was work in progress, and the notebook and the pipeline drifted apart.

**Severity differs sharply between the two.**

- `intent.ipynb` is **effectively fine.** All 15 errors are in diagnostic
  `df["ftfmode"].value_counts()` cells that feed nothing. All 11 figures
  regenerated correctly, changing 8.6%–31.1% of pixels — real movement from the
  Task 14 fix. Its figures have been kept.
- `fertility.ipynb` is **broken.** The failures cascade: `tables` and `diffs` are
  never defined, so `plot_table_with_errors` raises. Figures 01, 04, 05 and 06
  came out 203 pixels tall instead of 565 — essentially empty — and 02, 03 and
  07–10 were never reached. Its figures have been **restored from the pre-run
  backup**, so the repo holds a consistent stale set rather than a mix of broken
  and old.

### Scope

- [ ] Add `ftfmode` to the cycle-12 readers, or drop the diagnostic cells that use it
- [ ] Work out whether `intent_yes` is a rename of `want_yes` or a distinct derivation
- [ ] Restore or remove the cells that defined `birth_group` and `strl_yes`
- [ ] Re-run `fertility.ipynb` to completion and refresh `nsfg_fertility*.png`
- [ ] Once it runs, add both notebooks to a smoke test so this cannot drift silently again

---

## Task 16: Replace bootstrap resampling with weighted analysis where the CIs allow it

Status: done (2026-12-01, 2d0b105 to 781bf16). The extracts with `stratum` and `psu` are release `data-2026-12-01.1`. `jb/agentic_data_science.md` needs no change: its figures are frozen copies in `jb/figs/`, so its bootstrap wording still matches them.

The resampling did two jobs: applying the weights, and producing intervals. Weighted point estimates replace the first exactly; for the second, the bootstrap was not the conservative choice it looked like. Drawing respondents in proportion to their weight and then averaging gives a spread based on the raw sample size, so it misses the precision lost to unequal weights, and it ignores the clustered design entirely. Its bands were too narrow.

### What replaced it

- The extracts carry each cycle's `stratum` and `psu` from pdt-nsfg's `design_strata` and `design_psu` (2d0b105). NCHS publishes neither for 1988 or 1995, so they are NaN there.
- `nsfg/design.py`: `Design(df).mean(var, by)`, `.difference(var1, var2, by)` for two answers from the same respondents, `.km(duration, observed, grid, by)` for weighted Kaplan-Meier curves, and `independent_difference` for women against men. Weights are scaled to average 1 within each cycle, as `resample_by_cycle` implied. Variances are Taylor-linearized over strata (unique by cycle) and PSUs; a single-PSU stratum is centered at the grand mean, as R's `lonely.psu = "adjust"`. The curves' variance uses the Kaplan-Meier influence function.
- 1988 and 1995: respondents are their own PSUs, and that part of the variance is multiplied by the ratio of design variance to respondents-as-PSUs variance measured on the designed cycles for the same statistic (0.96 for women's intent, 1.09 for parity: stratification gains roughly offset clustering).
- `nsfg/intervals.design_curves` for the published cohort curves: 40 imputations of the coarse dates, each a weighted curve with its design variance, combined by Rubin's rules, 90% intervals, the same stopping rule fed the total standard error. `scripts/estimate_marriage.py --method bootstrap` keeps the old estimate for comparison; `resample_by_cycle` and `bootstrap_curve` remain.

### Checks

- Means and standard errors match R's survey package to 1e-12 on a synthetic sample with a single-PSU stratum, and on the real data, 63 cells, to machine precision (`tests/test_design.py`).
- R's `svykm(se = TRUE)` estimates exp(-cumulative hazard), not the product limit, so it can't check the curves directly; `km(_breslow=True)` matches it to 1e-12. The product limit matches lifelines' weighted fit, and its standard error equals `mean`'s exactly wherever nobody is censored, on real cohorts and in the tests. `svykm` with standard errors builds a respondents-by-event-times matrix; on the full sample it used 18 GB and was killed (2026-12-01), so run it on one small group at most.
- `design_curves` with zero-width intervals reduces to `Design.km` (`tests/test_intervals.py`).
- Weighted estimates agree with the resamples' mean, cell by cell; the plotted median of 101 resamples wandered in small cells (want minus intent, 1950s at 21: 7.35 against the old figure's 11).

### Effects

- Bands: tables 1.3–1.4x the bootstrap's width, survival curves 1.3–1.9x, the published cohort curves 1.2–1.7x.
- The published cohort curves: estimates within 0.5 points everywhere. Married by 25 moves at most 0.5 (men 1950s, 41.57 to 42.08) and 0.31 (women 1960s, 54.22 to 53.91), mostly because `bootstrap_curve` interpolated between the curve's steps where the new code reads the step. Curves end where the larger standard error trips the stopping rule: women 2000s at 21.25 (was 22.5), men 1990s at 31.5 (was 32.25), women 1990s at 33 (was 32.25). The 1930s women's peak in the stopping diagram is now about 2.35x near 21; the post says 2.2x near 20.
- Want-minus-intent differences now account for both answers coming from the same respondents; the old code resampled them independently.
- Cells with fewer than 10 respondents are dropped (two per table, of 1 to 6 respondents). Cells just above that are still fragile: want minus intent for the 2000s at 24 rests on 32 women and one or two discordant answers, and its design standard error (0.73) is smaller than the bootstrap's (1.54). Neither is reliable there.
- The survival notebooks' grid was `np.arange(13, 55, 1/12)`, whose 23 is 23.00000000000007, just past respondents interviewed at exactly 23, so the last point was cut. Whole months divided by 12 hit integer ages exactly. The 2000s first-birth curve jumps from 14.5% to 30.6% at 23 on one birth among 25 at risk (84% interval 12% to 49%); a band at a single last point has no width, so the figure shows the jump without its uncertainty.
- `fertility`'s surgical sterilization figure no longer raises `KeyError 37`.
- Run times: `intent` 11 s, `fertility` 15 s, `marriage_lifelines` 7 s, `agebaby_lifelines` 6 s, `make estimates` 24 s.

### Left

- `marriage_lifelines` and `agebaby_lifelines` keep `fill_missing`, which draws at random but is never called.

---

## Task 17: Clean up `stop` cells and dead code so every notebook executes end to end

Status: done (2026-12-01).

`fertility.md` ended in a bare `stop` that raised `NameError`, so its tail read as failure whether it was parked because slow or because dead. The goal was that every notebook executes the code it should and contains no dead code.

- The `stop` guarded a "Modeling attempts" section: an unweighted logit of `intent_yes` and an OLS of the square root of parity, neither slow, neither published. Its last cell asked for a `"2000s"` column that `fertility`'s three-year birth groups never had. Allen chose to delete it; git history keeps it.
- `KeyError: 37` at the surgical sterilization figure was fixed under Task 16 (the plot skips cohorts a table lacks).
- Dead code across the notebooks: `fill_missing` in both survival notebooks (its call was commented out), `add_question_text` in `intent` and `fertility`, the unused `rows, cols` and commented `set_palette` in `intent`'s `plot_table`, `random_seed`, unused imports (`raw`, `KaplanMeierFitter`, `round_into_bins`, `Pmf`, `seaborn`, `math`), and 21 empty cells; 256 lines in all. Every figure is byte-identical afterwards. `ruff`'s remaining F401s (`pd`, `interim` in the survival notebooks) are false positives: they are used in `%time` lines.
- `make execute` still runs every notebook and prints a verdict for each, then exits 1 if any had an error; `scripts/check_notebook.py` exits 1 on an error cell. All seven run clean, `fertility` for the first time.

---

## Task 18: Age at marriage is interval-censored from cycle 10, not exactly observed

Status: done (2026-12-01, Task 16's 781bf16 and 7feaae8).

### The problem

From cycle 10 the public-use files publish the year of first marriage (`mardat01`) and age at interview in whole years (`ager`), not century-month dates; `AGEBABY1` is whole years too. The readers rebuild dates from midpoints, which is the right point estimate but not an exactly observed time: age at first marriage is known only to within about two years, age at first birth and age at interview to within one. Treated as exact, every censored respondent lands on one of a dozen ages, the risk set falls off a cliff at each (for the 1990s cohort, 97 censored at exactly 32, the risk set falling from 131 to 34), and the tails step and spike. `min_at_risk` hid this without fixing it.

### What the comparison showed (2026-09-20)

- Turnbull's NPMLE (`lifelines` interval censoring) is the textbook estimator but no answer here: on the 2000s cohort it jumps to 100% at the exhausted tail, like Kaplan-Meier, and it ran past five minutes on the 1980s cohort (n=16,169).
- Multiple imputation, a uniform draw inside each interval per replicate, works because of the spread across draws: five draws on the 2000s cohort ended at 100%, 17%, 13%, 12% and 11%, the honest answer that the data can't say at that age. Where there is data the imputation spread is a fraction of a point.
- So the stopping rule is the spread: report the curve where draws agree (`_stable_slice`: anomalous for the cohort and above an absolute floor).

### Resolution

- `nsfg/intervals.design_curves` (Task 16) is the estimator: 40 imputations inside each respondent's interval, each a weighted Kaplan-Meier curve with design-based variance, combined by Rubin's rules, so sampling and date uncertainty are combined rather than confused (this replaces the plan to nest imputation inside the bootstrap). `_stable_slice` on the total standard error replaces `min_at_risk`. `scripts/estimate_marriage.py` uses it for the published cohort curves.
- 7feaae8: `marriage_lifelines` and `agebaby_lifelines` use it too, with `add_bounds` for marriage and a new `add_birth_bounds` for first births. Every reconstructed point estimate lies inside its interval. The year-sized steps are gone: the 2000s first-birth curve no longer jumps from 14.5% to 30.6% at exactly 23, nor the 2000s marriage curve from 6% to 29% at 22.
- Men: the readers no longer write `ager` as `int + 0.5`; since Task 22 it is the published integer in cycles 10-13, as for women, and `add_bounds` floors it either way.
- Stated where published: the 2024-2025 post's caveats describe the coarse dates and the imputation.
- Unused after this: `intervals.survival_curve` (tests only), `intervals.turnbull`, `utils.make_kmf_map`. `bootstrap_curve` and `resample_by_cycle` stay, for comparison with the earlier estimates.

---
## Task 19: Delete the pre-purge backup

**Status:** Done (2026-11-10). Verified to hold nothing unique, then deleted.

`~/MarriageNSFG-backup-20260920/git-full` is a byte copy of `.git` as it stood before the history rewrite, including the 410 MB of LFS objects. It is 496 MB and it is the only copy of the pre-purge history.

It was taken because `git filter-repo` plus a force-push cannot be undone. That risk has passed: the rewrite is pushed, a fresh clone was verified to come down at 32 MB with no data files and a working package, and everything since has been committed on top of it.

**What deleting it actually costs.** Less than it sounds. The rewritten history keeps 70 of the 73 original commits — only the data blobs were stripped, not the record of the work. The three commits that vanished did nothing but add data files. The data itself is still in `data/`, and `scripts/download_nsfg.py` can fetch it again from NCHS.

**What it costs to keep.** It contains the IPUMS extract, which was removed from the repository because IPUMS terms forbid distributing it (the NSFG files turned out not to be restricted; see Task 20). A local backup is not distribution, but it is one more place the data exists, and the reason for keeping it expires.

The `data/` half of the backup was already deleted on 2026-09-20: 73 of its 75 files were still byte-present in the working tree, and the other two were HDF extracts superseded by parquet files verified identical.

### Scope

- [x] Confirm nothing since the rewrite has needed the old history, and that the backup holds nothing unique (2026-11-10):
    - Refs: only `main` and `origin/main`, both mapped by filter-repo's `commit-map`; no stashes, no tags.
    - Commits: 70 of 73 mapped; the 3 dropped (`0b20627`, `6c36e42`, `b426fa8`, all 2025-02-18) only added or migrated data files.
    - LFS: 33 objects. 25 are byte-identical (by SHA-256, which is the LFS oid) to files in `data/`, covering every raw NSFG file and `usa_00002.csv.gz`. The other 8 are older versions of derived extracts: `FemMarriageData.hdf`, `MaleMarriageData.hdf`, `marriage_nsfg_{female,male}.csv.gz`, and four uncommitted HDF and csv.gz files left by earlier pipeline runs.
    - Plain (pre-LFS) data blobs: 44, all in `data/` except an older derived `FemMarriageData.csv` and two raw files whose decompressed content is identical to the current ones (2011–2013 FemResp, 2015–2017 FemPreg; only the gzip wrapper differs).
- [x] Delete `~/MarriageNSFG-backup-20260920` (Allen, 2026-11-10)
- [x] ~~Separately, chase the GitHub side.~~ Decided against on 2026-11-10; see Task 4

---

## Task 20: The "NSFG may not be redistributed" claim is unsupported

**Status:** Done (found and corrected 2026-11-10, while working on ThinkStats Task 5). Publishing the harmonized extracts is split out as Task 21.

The [NCHS Data User Agreement](https://www.cdc.gov/nchs/policy/data-user-agreement.html), repeated verbatim in the [2022–2023 NSFG User's Guide](https://cdc.gov/nchs/data/nsfg/guidefaqs/NSFG-2022-2023-UsersGuide-revJuly2025.pdf) (pp. 4–5), has four terms for public-use files: use for statistical reporting and analysis only; no attempt to identify anyone; no linking to individually identifiable data; no research on disclosure or re-identification methods. None of them concerns redistribution. The agreements that do bar copying (2013–2015 REGION, 2002 ACASI) cover restricted files released under special agreements, not public-use files. NCHS also asks, as a courtesy, that published work cite "National Center for Health Statistics, National Survey of Family Growth" and disclaim NCHS responsibility for the analysis.

IPUMS is different: its terms do forbid redistribution, so removing `usa_00002.csv.gz` from the repo and its history (Task 4) was right regardless.

**Where the claim appears:**

- `README.md` line 20: "NSFG and IPUMS public-use files may not be redistributed"
- `CLAUDE.md` line 7, same sentence
- `codebooks/README.md` line 31
- `PROJECT_BOARD.md` Task 4 ("The data should not be published") and Task 19
- `jb/agentic_data_science.md` line 59 — this looks like published writing, so a correction there is a judgment call

### Scope

- [x] Reword the README, CLAUDE.md and codebooks note. The NSFG raw files stay out of git for practical reasons (584 MB, re-downloadable, and re-adding them would bring back LFS); IPUMS stays out because its terms forbid redistribution. The README now links the NCHS agreement
- [x] Correct `jb/agentic_data_science.md`, still a draft: the bullet now gives the real problems with the committed data (LFS never configured, so clones got pointer stubs; a 486 MB `.git`) instead of the licensing claim
- [x] Annotate Tasks 4, 12 and 19 where they repeat the claim; the GitHub LFS purge request in Task 4 is still needed, for the IPUMS file
- [x] Keep fetching NSFG raw files from NCHS by script. Publishing the 29 MB harmonized extracts outside git is Task 21

---

## Task 21: Publish the harmonized extracts outside git

**Status:** Done 2026-11-10, published as the [`data-2026-11-10` release](https://github.com/AllenDowney/MarriageNSFG/releases/tag/data-2026-11-10).

Task 20 found that the NCHS agreement does not restrict redistributing NSFG public-use data, which reopens the question Task 4 put out of scope. Today a reader who wants to run the notebooks has to download 584 MB from NCHS and run `make data`. `data/interim` is 29 MB and is derived from NSFG files only (no IPUMS), so the parquet extracts could be published as a download and the notebooks could run from those.

Keep them out of git itself: a GitHub release asset or a Zenodo deposit (which adds a DOI) avoids bringing back LFS.

### Scope

- [x] Confirm every file to be published derives from NSFG only, with nothing from IPUMS or CPS. `clean_nsfg` reads only NSFG readers
- [x] Choose the host: a GitHub release. The two parquet files the notebooks read, the same tables as csv.gz, a README and `SHA256SUMS`. Zenodo (for a DOI) is still open if it is ever needed
- [x] Add the citation NCHS asks for ("National Center for Health Statistics, National Survey of Family Growth") and its disclaimer of responsibility for the analysis, in the README and alongside the files
- [x] Add a fetch path: `download_nsfg.py --extracts` downloads into `data/interim` and verifies the SHA-256 sums hard-coded in the script. A new release means a new tag and new sums there
- [x] Record the version of the pipeline that produced them: the tag is the code, and the release README gives the frame hashes

Found while building it: the `MaleMarriageData.parquet` on disk was stale. It was written at 13:52 on 2026-09-20, before `ca25eb7` stopped the male readers from overwriting the integer `ager` with `ager + 0.5`. Rebuilding changed `ager` in 14,117 rows, all in iterations 10–12, and nothing else; the female frame hash was unchanged (16647450329505251416). The release has the rebuilt file (male frame hash 17792672795944109241). The notebook outputs were then re-executed (`afb9099`): the men's curves in `marriage_lifelines` moved in the tails (1990s cohort near age 32 from about 50% to 57%), and the `jb/` estimates were unaffected because `add_bounds` floors `ager`.

---

## Task 22: Read the NSFG through pdt-nsfg

**Status:** Done (2026-12-02), but for one workaround waiting on pdt-nsfg #8; see the end of this section. Opened 2026-11-30.

`nsfg/marriage.py` reads each cycle with its own reader: fixed-width colspecs for 1982–1995, Stata `.dct` files for 2002–2019, SAS files for 2022–2023, plus a derived `1988FemRespDataLines.dat.gz`. [pdt-nsfg](https://github.com/AllenDowney/pdt-nsfg) now holds every file and variable those readers use (PublicDataToolkit Task 75): ten releases, the female file of each and the male file from 2002, as common-format parquet with an exact round trip to NCHS's files, and with missing codes typed from NCHS's documentation. The plan for the switch is in `PublicDataToolkit/planning/tasks/task-75.md`, "The switch, as a plan".

The division of labour: pdt-nsfg reads the files, says which codes are refused, don't know or inapplicable, and divides out implied decimals (ADDEXP/10 and AGEBABY1/100 were done here until 1641c16). Everything that harmonizes across cycles stays here, because those are this project's analysis choices: the FMARITAL 3–6 → 2–5 remap, the marend01 orderings, the +9000/+90000 month-unknown adjustments, anycoll and bdegree, rwant from WANTKID2, invalid divorce dates, 1988's cmmarrhx, `clean_resp`, `digitize_resp` and the validators.

Found while scoping: `caseid` is null for every row in cycles 3–5 and 12, for women and men. For cycle 12 the reader asks for `caseid` and the 2022–2023 file spells it `CaseID` (PublicDataToolkit Task 19); the 1982–1995 readers do not read it at all. Reading through pdt-nsfg fixes both, which changes the extracts, so it gets its own commit and a new data release.

### Scope

- [x] Rebuild the `MarriageNSFG` env (it no longer exists) and add PublicDataToolkit, pinned to a tag, with its `data` extra. `publicdatatoolkit[data] @ git+…@v0.2.9` in `pyproject.toml`; it brings `pyreadstat`, so that is no longer a direct dependency. `lifelines` still pins pandas to 2.3.3
- [x] Decided below. For now `nsfg.paths.PDT_NSFG` is `../pdt-nsfg`, overridable with the `PDT_NSFG` environment variable, and needs `make data` run there
- [x] A loader: `marriage.read_pdt(release, table, usecols)`, over `pdt.extract` with `original=True`, so values come back as NCHS's files have them and every reader's own recodes apply unchanged. Takes `{our name: NCHS name}` for 1982–1995. Blanks (pdt's ".") become NaN and dtypes follow `read_fwf`'s inference, so the frames match the old ones dtype for dtype
- [x] Move missing-code handling to pdt: `read_pdt` now returns every refused, don't know, not ascertained and inapplicable code as NaN, typed by pdt-nsfg's metadata, and 62 of the readers' own `replace(…, np.nan)` lines are gone (result below). No codes were left unresolved for the variables read here. `read_pdt(..., inap={name: value})` covers the one place inapplicable has a value: a man never asked how many children he has has none
- [x] Fixed in pdt-nsfg's data release `data-2026-11-30.1`, and the 1982 reader's replacement is gone. Was: pdt-nsfg types some codes valid whose labels say missing: 1982 AGEBABY1 9999 "Missing" (6 rows; the 1982 reader still replaces it, with a comment), 1988 QDICMO 0 "Missing", 99898 "Don't know" in 1982 FMAR1MO and 1988 F15MO, F19M1MO, A_3, F26M1MO, F27M1MO, and FMARIT 0 "Don't know/refused" in 2017–2019 and 2022–2023. Only the first occurs among the values this repo reads. Work for pdt-nsfg
- [x] Prove it: each of the 14 `.dct` and SAS reads compared table by table, then the whole of `data/interim` against the baseline (below)
- [x] Switch the readers over: all 17 now call `read_pdt`. Deleted `FixedWidthVariables`, `read_stata_dct`, `read_resp`, the colspecs and the SAS reads
- [x] Delete the NCHS fetches in `download_nsfg.py` and the derived 1988 lines file (925b2e8). The script now only downloads this project's extracts; `--extracts` is still accepted
- [x] Rebuild `data/interim`; compare frame hashes; attribute every difference
- [x] `caseid` in every cycle (a266262): it comes with every row of pdt-nsfg's table, so no cycle can leave it out
- [x] Done in pdt-nsfg: every name is uppercase, so the key is `CASEID` in every release, with NCHS's spelling kept in `published_name`. Was: pdt-nsfg should harmonize the case ID (Allen, 2026-11-30): NCHS spells it `CASEID` in every release but 2022–2023, which has `CaseID`. Keep each release's spelling in the records and give the variable one name across releases. Work for pdt-nsfg, not here; until then `read_pdt` finds `CaseID` because pdt's lookup ignores case
- [x] How this repo gets pdt-nsfg's data: pdt-nsfg's data release `data-2026-11-30.1`, read by `pdt.load` and pinned in `nsfg.paths` (1641c16). `load` downloads only the columns asked for, checks them against the release's manifest and caches them in `~/.cache/pdt`, so `download_nsfg.py` doesn't fetch them. Chosen over keeping `pdt.extract` on downloaded files because `extract` needs a pdt-nsfg checkout laid out on disk, and pdt-nsfg's `SKILL.md` names `load` as the client interface
- [x] Re-execute the notebooks (d3b5882)
- [ ] Publish a new extracts release and update `download_nsfg.py`'s tag and sums. Ask Allen first
- [ ] Decide on `figures/`: every figure re-renders differently in the rebuilt environment, including the CPS ones, which read no NSFG data, and the notebooks resample without a seed. Left at their Nov 10 versions; the new renders were not committed
- [x] CLAUDE.md's trap entry describes reading pdt-nsfg's data release (adce61e, then updated for the single request)
- [x] One pdt-nsfg request per table, every cycle in one table (95465a5, 694a7ca, a266262; result below)
- [x] Update CLAUDE.md, README and the Makefile for the new data path (2026-11-30). The README describes the sibling checkout for now; it changes again when pdt-nsfg has a release
- [x] `validate_sex_ratio` moved to `notebooks/archive/` (2026-11-30). It was not broken, as first noted here: it defines its own `read_stata` and readers. But all it runs is a tabulation of `babysex` in the 2015–2017 pregnancy file, which pdt-nsfg does not have (its pregnancy files are 2017–2019 and 2022–2023); the rest is a stale copy of the readers, defined and never called

### Result of the switch (2026-11-30)

`make data` before and after. Shapes and per-cycle counts are unchanged, as are `marriage_by_cohort_{female,male}.parquet` (identical hashes). The respondent frames differ in exactly these ways, and with them undone the frame hashes match the baseline:

- `finalwgt` in cycles 6 and 7 (2002, 2006–2010), 2,796 female and 2,299 male rows, by one ULP (relative 2.7e-16 at most). pdt's value equals the correctly rounded `float()` of the file's text in every case; `read_fwf`'s default fast float parser was off by one.
- `caseid` in cycle 12, all rows, both sexes: was null, now filled. The old reader asked for `CASEID` and the SAS file spells it `CaseID`; pyreadstat skipped the missing name without a word. pdt's lookup ignores case where that is unambiguous.
- `mar1diss` in cycle 12, men: 1,622 rows, was null, now filled, for the same reason (the file spells it `mar1diss`). The distribution is close to cycle 11's (mean 4.2 against 4.0). Nothing in the analysis uses it; only `clean_nsfg`'s consistency checks do.
- `mar1diss`, 14 female rows in cycles 6, 7 and 9: `-0.0` became `0.0`. NCHS's file writes `-0` there; `read_fwf` kept the sign and pdt reads an integer. Equal as numbers, different as hashes.
- Column order: `read_fwf` with `usecols` returned columns in file order, `read_pdt` in the order asked for. Cosmetic, but it changes the tables `clean_nsfg` displays.

New frame hashes: female 11383985706088210703, male 2729872399432582567. All validators pass, and the 22 tests.

### Result of moving missing codes to pdt (2026-11-30)

`make data` before and after; shapes, counts and the cohort tables unchanged. Every difference is a code that had been treated as data and is now NaN:

- `cmdivorcx`, cycle 12 women, 3 rows: 97170, a divorce date computed from MARDIS01's 9997 (not ascertained) as `(9997 − 1900) × 12 + 6`. `mardis01` itself: 4 rows of 9997.
- `cmdivw`, men in cycles 6–9, 40 rows: 9998 and 9999 used as century months, dates in the 2600s.
- `degrees` 9 (3 women, cycles 6–7); `evrchil` 8 and 9 (11 men, cycles 6–7); `evrchiln` 98 and 99 (3 men, cycle 6); `evbiokid` 8 and 9 (28 men, cycle 12).

Removing the 62 redundant `replace` lines was then checked on its own: identical hashes, except 1982 `agebaby1`, whose 9999 pdt-nsfg types as valid, so that one line stays. New frame hashes: female 3620412385283915453, male 15580687249238126266. Validators and tests pass.

### Result of reading pdt-nsfg's data release (2026-11-30)

What changed in pdt-nsfg since f30073b, as its `USING.md` and a coordinator's note describe it: toolkit v0.2.15; implied decimals declared and divided out (ADDEXP, AGEBABY1 through 2013–2015, MAR2P); ten more codes typed missing; 1982 FMAR1MO code 0 inapplicable by a correction; names uppercase; `pdt.load` reading a published data release.

On 2026-11-30 an outside test run rewrote the four files in `data/interim` from the local pdt-nsfg at about 20:23 and left them mode 600. They were set to 644 and treated as untrusted. The baseline is instead f30073b's extracts: they hash to the values recorded above (female 3620412385283915453, male 15580687249238126266) and were the last ones built and checked here. They are kept in `data/baseline/f30073b/` (gitignored), next to 437fb76's.

The steps, each with its own commit:

- 1641c16: `read_pdt` over `pdt.load`, pinned to `data-2026-11-30.1`; toolkit at v0.2.15; the readers' `addexp /= 10` and `agebaby1 / 100` removed, since pdt-nsfg now divides. Against f30073b, only 1982 `mar2p` changes, in 4,821 rows, by exactly a factor of 100: it is now years (12.92 to 40.58), as NCHS's label says. Nothing downstream reads it. The male frame and both cohort tables are hash-identical.
- 91d381a: dropped the replacements pdt-nsfg now makes or that no longer meet their codes: 1982 AGEBABY1 9999, 1988 AGEBABY1, QDICMO and A_3's 0 and 9999, and codes 7–9 in 1982 F18_1 and 1988 F23M1. Hash-identical. Kept: 1988's code 0 in F15MO, F19M1MO, F26M1MO and F27M1MO (thousands of rows each), which NCHS doesn't label and pdt-nsfg types valid (pdt-nsfg issue #1); and every recode and partial-date rule, which are this analysis's choices. The listed new missing codes (99898, FMARIT 0) change nothing here: the readers' month-unknown rules and recodes never met them, and no reader reads FMARIT.
- 925b2e8: from an empty cache (a fresh `HOME`), `make data` downloads 5.7 MB and writes frames hash-identical to the shared-cache build. The first try failed on an expired signed download URL (HTTP 618) and the retry worked (pdt-nsfg issue #3).

Classification against f30073b: every column identical except `mar2p` (explained, a declared scale). `make tests` 22 passed; `make validate` gives the same output as for f30073b's frames. `make estimates`: both cohort tables hash-identical, so the headline is unchanged: 80.1, 79.3, 68.3, 54.2, 44.6, 34.8 and 24.9 percent married by 25 for the 1930s to 1990s cohorts. The specified replication from pdt-nsfg (80.2, 79.6, 68.4, 54.1, 44.5, 34.8, 25.0) is within 0.3 points of each, inside every interval. `make execute`: six notebooks clean; fertility has the same three errors as the committed version (the `stop` and two KeyErrors, Task 17).

1982 R7_CM has one value 9995, which the reader's month-unknown rule makes 995 (November 1982). pdt-nsfg's `interview_date` caution says the setup program doesn't explain it. Unchanged; noted.

Filed on pdt-nsfg, working from its `USING.md` and `agent/SKILL.md` only:

- #1: 1988 F15MO, F19M1MO, F26M1MO, F27M1MO code 0 (no such marriage) typed valid; their 99595 and 99696 labels look copied from another variable.
- #2: `load` returns a variable's column all null when a concept resolving to the same variable is also asked for, while the report says it is present.
- #3: client-facing gaps: `help(load)` points to `planning/load_contract.md`; `missing=`, the cache location (ignores `XDG_CACHE_HOME`) and the frame's column order aren't documented; no retry on an expired download URL.

### One request, every cycle in one table (2026-11-30)

The switch above kept MarriageNSFG's old shape: 17 per-cycle functions, each fetching its own columns from one release. That is why the gaps kept landing here (1982–1995 never asked for `caseid`) and why the interface felt like the old one. pdt-nsfg's `SKILL.md` says not to write a loop over releases or a name map of your own; this repo had both. Now:

- `load_nsfg(table)` makes one `pdt.load` request for every variable any cycle uses, across all releases (95465a5). Men need a second, for the two child counts where inapplicable is 0, because `missing=` applies to a whole request. `COLUMNS` declares what each cycle takes, under pdt-nsfg's names: `design_weight` replaces ten weight names (checked equal in every release), and the female dates use the `interview_date` and `birth_date` concepts (each resolving to the variable the readers used). Hash-identical to 1641c16.
- pdt-nsfg fixed the three issues filed above, in data release `data-2026-11-30.2` and toolkit v0.2.17: 1988's code 0 in the marriage dates is now inapplicable, so that workaround is gone (694a7ca). Hash-identical.
- `read_female()` and `read_male()` return every cycle in one table; `clean_nsfg` reads once and looks at each cycle as a slice (a266262). Against 1641c16 the extracts change in two ways: `caseid` is filled in cycles 3–5 (27,266 rows, unique within each cycle), and `want_yes` is gone. The notebook used to set it for cycles 3 and 4 only, and every notebook that uses it recomputes it. Everything else, the male frame and the cohort tables are identical; tests, validators and the notebooks' verdicts unchanged.

Noted, not changed: for 2002–2013 the female first-marriage date is CMMARRHX. pdt-nsfg's `first_marriage_date` concept uses MARDAT01, which agrees in all but 15 of about 14,500 rows and has 81 values where CMMARRHX is blank. Switching would be an analysis change, with its own commit.

The per-cycle functions remain inside `nsfg.marriage`, holding only each cycle's recodes (code changes, partial dates, reconstructed birth dates). Nothing outside the package calls them except the validators.

### Phase 2: one harmonizing function per table (2026-11-30)

Before (a266262): `load_nsfg` stacked every cycle, `_cycle` split it by release and renamed through `COLUMNS` (about 200 entries), 17 per-cycle readers recoded, and `read_female()`/`read_male()` stacked them again. After (79dbf62, 2a671b7): `read_female()` and `read_male()` each take one request and write every recode once, naming a release only where NCHS's codes or variables differ. `marriage.py` went from 1,428 lines to about 570; `_cycle`, `COLUMNS`, `clean_resp` and the per-cycle readers are gone. pdt's types are taken as float64 (its nullable types would turn the comparisons into `<NA>`, which `np.where` rejects); no `read_fwf` dtype emulation.

What's left of the name maps:

- `FEMALE` and `MALE`: our column name for each pdt-nsfg name across releases, kept because the notebooks use MarriageNSFG's names. The women's dates use pdt-nsfg's concepts `interview_date`, `birth_date`, `first_marriage_date` and `age_at_interview`; the weight is `design_weight`.
- `FEMALE_BY_RELEASE`: 1982–1995's own variables for how the first marriage ended, its divorce date and its separation date. Survey facts, asked of pdt-nsfg as concepts (#4), with 1988's first marriage date, which is still derived here.
- `MALE_BY_RELEASE`: 2002's TIMESMAR and MARREND4, and the number of biological children (EVRCHILN, BIOKIDS, NUMBIOKID). Survey facts; pdt-nsfg has no male concepts yet (#5).
- `rmarital` from 1982's MARITAL, `rwant` from 1982–1988's WANTKID2: analysis choices (similar questions, not the same variable), kept and commented. So are the code merges (FMARITAL before 2002, HIEDUC's three code schemes, TUBS/HYST's 2 to 5) and the mid-year reconstruction from 2015-2017.
- The month-unknown decoding (1982 +9000, 1988 +90000) is one function, `_decode_month_unknown`, until pdt-nsfg decodes them (#6).

The comparison, against a266262 (79dbf62) and then 79dbf62 (2a671b7), row by row:

- `evrmarry`: 3 women (1995) and 2 men (2002) are married by FMARNO and EVRMARRY but have TIMESMAR missing; the old rule `timesmar > 0` read the missing answer as never married. This is the missing-as-False problem the refactor was asked to fix, and the only place it changed a value. The validators' counts went from 6,841 to 6,844 and 1,752 to 1,754, with comments. `stillma` changes for 2 of the women.
- `anycoll` and `bdegree` are now NaN where their source is, in every cycle (three cycles lacked it). No rows change: none of their sources is ever missing here.
- `cmdivorcx`: the divorce-before-marriage rule now applies to every cycle, not just 1982 and 2006–2010: 2 rows in 2002.
- Filled where the variable exists, since each is now read table-wide: `mardat01` in 1995 (6,844), `marstat` in 2017–2023 (11,707), `ageint` in 2015–2023 (17,281), men's `fmarno` in 2002 from TIMESMAR (4,926). Men's `marend01` in 2002 (576) is recoded to MAREND01's codes.
- 2a671b7, women's `cmmarrhx` from `first_marriage_date` (MARDAT01 instead of CMMARRHX, 2002–2013-2015): 81 ever-married women get a date where CMMARRHX is blank, 2 lose one, 15 change; 4 divorce dates follow. pdt-nsfg asked to document the choice (#7).
- Dtypes unchanged in the extracts (they were already float64); column order changed.

Cohort tables: 79dbf62 changes them only through the 5 newly married respondents, in exactly their birth cohorts (women 1950s and 1970s, at most 0.03 points; men 1950s and 1980s, at most 0.36). 2a671b7 changes the women's by at most 0.42 points at any age (1980s at 43), and adds a quarter year to the ends of the 1990s and 2000s curves; 1930s and 1940s are unchanged, as they must be. Married by 25, 1930s to 1990s, before and after: 80.10 and 80.10, 79.27 and 79.27, 68.26 and 68.35, 54.23 and 54.22, 44.56 and 44.53, 34.79 and 34.83, 24.92 and 24.91. Tests, validators and notebook verdicts unchanged.

Also learned: a check on pandas' nullable types (`(a > 0) != (b == 1)`, then `.sum()`) skips `<NA>` and reported 0 disagreements where there were 5. The rewrite found them.

Allen kept 2a671b7 (2026-12-01), and the phase 2 commits are pushed.

Toolkit v0.2.18: `missing_by` replaces the second request, so each table really is one `pdt.load`. Men's TIMESMAR and EVRCHILN are wanted both plain and with inapplicable as 0; neither ever answers 0 in any release, so the plain column is the other with 0 set back to missing, and `load_nsfg` asserts no other variable is wanted both ways. Extracts hash-identical to d22f88d; tests and validators pass.

Published the extracts as release `data-2026-12-01`, built at 1326204 from pdt-nsfg `data-2026-11-30.2` with toolkit v0.2.18; `scripts/download_nsfg.py` points to it, and a fresh download verifies. Frame hashes: women 11616495807809742134, men 14221704863110085285.

### Derived variables and cycle 13 (2026-12-01)

- d60c522: pdt-nsfg's `EVRMARRY_H`, `MAREND01_H`, the decoded 1982 and 1988 dates (`_H`), and `first_marriage_date` for 1988 replace `_decode_month_unknown`, the 1988 first-marriage fallback, and the per-release ever-married and marriage-end code. The release list is pinned, so a new cycle is added on purpose. Against 0aff5b4: 4 women in 1988 lose a first-marriage date. They married more than once and NCHS left the date blank; the old fallback gave them their current marriage's date, a later marriage. Cohort tables moved at most 0.04 points.
- 609193b: cycle 13 (2024-2025), new in that data release: 5,782 women (2,493 ever married), 4,624 men (1,609). Every variable read is there but `NCHILDHH`; NCHS's FAQ says 2022-2023 and 2024-2025 combine. Cycles 3-12 unchanged.
- 6564835: everything re-run on 1982-2025, with `marriage_by_cohort_{sex}_comparison.png`: the previous estimates (437fb76, kept in `figures/previous/`) in gray under the new ones. Matched by age, women's estimates differ by under a point at 98.6% of ages (largest 2.5, 1980s at 42); men's up to 2.9 at the young end. The 1990s cohort now reaches 35 (women 62.5% married, 90% interval 58.4-66.6) and 34 (men 57.3%, 52.8-61.8).
- cf994bb, then Allen's revisions: post `jb/marriage_2024_2025.md` announcing the results; Allen is posting it on his blog (2026-12-01).

### pdt-nsfg data-2026-12-01.2 (2026-12-01)

pdt-nsfg closed #4, #5 and #7 in this release. The pin moves to it, and its concepts replace what was left of the by-release maps:

- Women: `first_divorce_date` and `first_separation_date` replace `FEMALE_BY_RELEASE`'s 1982-1995 divorce and separation variables. What remains there is 1982's MARITAL for `rmarital`, an analysis choice.
- Men: `interview_date`, `birth_date`, `number_of_marriages` (TIMESMAR in 2002, then FMARNO), `number_of_biological_children` (EVRCHILN, BIOKIDS, NUMBIOKID) and `MAREND01_H` (2002's MARREND4 recoded) replace `MALE_BY_RELEASE`, now empty, and the 2002 MARREND4 recode in `read_male`.
- #7 was documentation only: `first_marriage_date`'s note now says why it uses MARDAT01 rather than CMMARRHX, and gives our counts.
- Men's `mardat01` stays plain MARDAT01: the male `first_marriage_date`, like the female one, leaves out the releases where MARDAT01 is a year, and `_dates_and_ages` reconstructs those.

Both frames are hash-identical to the `.1` build (women 3603937052852157259, men 17017066458015604105), so the published extracts stand.

Found on the way, filed as pdt-nsfg #8: `missing_by` on a concept also applies to its member variables asked for by name in the same request. With `number_of_marriages` read with inapplicable as 0, the plain TIMESMAR column came back with 3,174 zeros in 2002 where it had been missing; EVRCHILN the same. `load_nsfg` masks those zeros back (neither variable has a real 0), with a comment, until #8 is fixed. That replaces the old "wanted both ways" masking, which did the same thing for the by-release requests.

Waiting on: pdt-nsfg #8.

---

## Task 23: A Bayesian model of first-marriage rates by cohort

**Status:** Proposed (2026-12-02), not started. Design in `planning/bayesian_hazard.md`, written for external review and revised the same day after one review (the doc lists the changes).

A possible extension of the marriage analysis. Each cohort's age-specific rate of first marriage is a piecewise-constant hazard whose log is a second-order random walk over age, one walk per cohort, using the RW2 from OvertonParadox (`overton/apc.py`, `rw2` with `form="trend"`, the reparameterization in its `jb/rw2_reparameterization.md`). The coarse dates from cycle 10 enter the likelihood through the coarsening mechanism, an integral over the unknown birth date, instead of being imputed.

The review's main points, now in the plan: a sandwich adjustment would remove prior uncertainty where the data are thin, so design-adjusted uncertainty is its own stage; the estimand (a cohort as reconstructed from those alive and in US households at interview) needs stating; the coarse-date likelihood should be tested by coarsening the cycles with exact dates (Task 24); forecasts need hindcasts. Estimating past rates and forecasting are kept apart, so the first can be published without the second.

### Scope

In the planning doc's six stages:

- [ ] 1. The likelihood: piecewise exponential, coarse-date terms, numerical stability; the coarsening experiment (shared with Task 24)
- [ ] 2. Independent cohort models: PyMC and nutpie in `environment.yml`, the RW2 copied into `nsfg/hazard.py` with its checks, prior predictive checks, shared smoothing scale by sex, normalized and effective-sample-size weights
- [ ] 3. Descriptive validation: KM comparison as a diagnostic, cycle discrepancies, support thresholds, sensitivity. First publishable result
- [ ] 4. Design-adjusted uncertainty: finite-population simulation, the score covariance and its rank, the curvature-adjusted likelihood
- [ ] 5. Cohort models that share information (shifted schedule, adjacent-cohort smoothing, shared shape), judged by hindcasts. Second publishable result
- [ ] 6. Single-year cohorts, first births, men if not already done

---

## Task 24: Does the uniform imputation of coarse marriage dates bias the published curves?

**Status:** Done (2026-12-02). The bias is small; Allen chose to switch the published estimates to the triangular draw.

From cycle 10 the public files give the year of first marriage, the integer age at interview and the interview month. `add_bounds` turns these into an interval two years wide for age at marriage (the marriage year minus a one-year window of possible birth dates), and `impute_times` drew uniformly across it, until this task. But the difference of a date uniform within a year and a birth date uniform within a one-year window is triangular over that interval, so the uniform draw puts too much weight near the ends.

### The experiment

`scripts/check_coarsening.py`: cycles 3–9 have month-level dates, so `coarsen` renders them as cycles 10–13 publish them (completed age, marriage year, interview month), and the readers' own `_dates_and_ages` rebuilds the dates and the cohort, exactly as for a real coarse cycle. The curves are then estimated four ways with `design_curves` (40 imputations, seed 17) and compared, on the same respondents, with the curves from the real dates:

- uniform: the published method;
- triangular: the age at marriage drawn as the sum of two uniforms (`impute_times(..., method="triangular")`);
- joint: one draw of the birth date sets the age at marriage, the age at interview and the cohort, and a marriage can't follow the interview (`impute_joint`).

Women, 58,488 respondents; men, 24,652. About 2 minutes and 20 seconds.

### Results

- Beyond age 19 the coarsening hardly matters. Every method is within 0.2–0.3 standard errors of the truth on average, and the signed differences average under 0.2 points in every cohort with more than a few hundred respondents.
- Below 19 every method overstates the share married. For women born in the 1940s–1960s the uniform draw is up to 1.3 points high at 17.75–18, about 3 standard errors. The cause is in the real dates: the rate of first marriage steps up at the 18th birthday (women in cycles 3–9: about 150 a month at 17 years 9–11 months, 313 at 18 years 0 months, then 240–300 a month), and a draw spread over two years can't keep that step. The triangular draw cuts the error at 13–19 by about 30% (mean |z| 1.57 to 1.10 for women, 0.88 to 0.56 for men at 17–19), but doesn't remove it.
- Averaged over all ages, the triangular draw reduces the error in every cohort, by 10–35% in mean |z|.
- The joint draw adds nothing measurable over the triangular. The readers put only 2.4% of women and 2.7% of men in the wrong decade of birth, far fewer than the fifth near a decade boundary suggested.
- Run on the real data, the triangular draw would change the published curves by at most 0.64 points (women born in the 1990s, at 34), and by 0.15 standard errors or less on average in every cohort. The cohorts with no coarse dates move by up to 0.3 points, which is the Monte Carlo noise of the imputation itself.

Implications for Task 23: the step in first-marriage rates at 18, presumably the age of marriage without parental consent, is real and sharp, and an RW2 on the log hazard would smooth across it. Annual bins whose edges fall on integer ages let the rate jump at 18; quarterly bins would need a break there. Coarse dates can't resolve it either way, which the likelihood will have to live with.

### Scope

- [x] A coarsening function that reproduces what cycles 10–13 publish, tested by hand (`coarsen`, `tests/test_intervals.py`)
- [x] Coarsened against real curves for cycles 3–9, women and men
- [x] The triangular draw, and the joint draw with cohorts redrawn
- [x] Switch the published estimates to the triangular draw: `design_curves` defaults to `impute="triangular"`, which applies only to the rows `add_bounds` marks `triangular` (coarse marriage ages), so first births are unchanged

The switch moved the published curves by 0.03 points on average and at most 0.64 (women born in the 1990s, at 34.25). At the ages the blog post quotes: women born in the 1990s, 62.5% (58.4–66.6) married by 35 becomes 61.9% (58.1–65.7); men born in the 1990s, 57.3% (52.8–61.8) by 34 becomes 57.6% (53.0–62.3); women born in the 2000s, 7.5% by 22 becomes 7.4%; men born in the 2000s, 6.1% by 23 becomes 6.2%; women born in the 1980s at 22, 17.52% becomes 17.49%. The figures in `figures/` are re-rendered. The blog post (`jb/marriage_2024_2025.md`) stays as published, a snapshot of the 2026-12-01 estimates, with its frozen figures in `jb/figs/` (Allen, 2026-12-02); its numbers are the old ones above.

---

## Task 25: Update the divorce analysis

**Status:** All six stages done (2026-12-02 and 03). Planned 2026-12-02 and revised after one external review. pdt-nsfg fixed #9 and #10 (data-2026-12-02) and #11 and #12 (data-2026-12-02.1), which is pinned. Estimates in `notebooks/divorce.md`; design and results in `planning/divorce_update.md`.

**Revision (2026-12-04):** asked whether the 2010s decline could come from age shifts within the two standardization bands (<25, 25–29). Partly: within women's under-25 band, the share married before 20 fell from 53% to 17%. Now standardized over three bands under 30, chosen for support to 10 years in the 2010s without losing a decade and closeness to two-year bands: women <22, 22–24, 25–29; men <24, 24–25, 26–29 (`nsfg.divorce.UNDER_30_EDGES`). Women's 2010s by 10 years 29.5% against 36.8% for the 2000s (were 26.3% and 34.2%); men's 24.5% against 29.2% (23.8%, 29.0%). Within the 2022–2025 cycles the decline is 6 points for both. Details in the plan's "Revision: finer age bands".

The divorce analysis was written in January 2017 (600babe, 88ddc48) and archived in Task 1 as `notebooks/archive/divorce.md`. It used women from 2002–2017 and men from 2006–2015, MAR1DISS as the duration, legal divorce as the event, and the old resampling estimator with propensity matching on age at marriage. Its helpers have since been removed, so it doesn't run, and its results weren't kept.

The review found problems in the current extracts, independent of the update:

- Men's `mar1diss` is months through 2013–2015 and a five-category code (0–12, 13–24, 25–36, 37–48 months, more than 4 years) from 2015–2017, under one name (pdt-nsfg #9). Nothing uses it yet, but the extracts carry it. pdt-nsfg now marks the change and cautions on load, but still returns one column.
- Women's `cmdivorcx` was the legal divorce date through cycle 9 and, from cycle 10, NCHS's MARDIS01: the earlier of divorce and the end of living together. Fixed in 7813905: NaN from cycle 10, which publishes no divorce date.
- pdt-nsfg had no men's MARDIS01, although NCHS's 2022–2023 male codebook does (pdt-nsfg #10). Now added as `mardis01`; in 2002, 129 men have a date but no MARREND4.
- No widowhood date for 1982–1995 in pdt-nsfg's metadata. Wrong as a finding: pdt-nsfg carries only what clients ask for. NCHS's files have death dates and, in 1982 and 1988 DISFIRST and in 1995 MARDIS01, a recode with MARDIS01's definition (checked against the component dates on NCHS's files).

The external review moved two problems to the center: selection by the survey's age limits (long durations are seen only for people who married young, who divorce more), and competing risks (Aalen–Johansen cumulative incidence, not one minus Kaplan-Meier). Age at marriage became part of the primary strategy, with marginal, age-specific and age-standardized estimates.

### Scope

In the planning doc's six stages:

- [x] 1. Data semantics and availability (finished 2026-12-03 on data-2026-12-02.1, pdt-nsfg #11 and #12; women's `cmmarend` from 1982): pdt-nsfg #9 and #10 (done, data-2026-12-02); stop filling `cmdivorcx` from MARDIS01 (done, 7813905); separation and widowhood definitions, end codes compared, feasibility (done, findings 6–10 in the plan); availability matrix (`scripts/divorce_availability.py`). #11 and #12 fixed in data-2026-12-02.1; added in 866f7fa with a column-by-column comparison
- [x] 2. Selection and support: age at marriage in the risk sets by duration, marriage cohort and cycle; support measures (2026-12-02, `nsfg/divorce.py`, `scripts/divorce_support.py`). The tilt toward young marriages raises the hazard by at most 5% where it can be measured; beyond that a marginal curve describes marriages before 30. Adopted: standardize over the two bands under 30, reported 13–21 years; marginal curves stop where the tilt can no longer be measured. Rerun with 1982–1995 and joint draws in stage 5
- [x] 3. Joint constrained date imputation in `nsfg/intervals.py`, and the coarsening experiment against midpoint, uniform and triangular draws (2026-12-02, `draw_marriage_dates`, `nsfg.divorce.impute`, `scripts/check_divorce_coarsening.py`). Joint with the MAR1DISS category is best: mean error 0.2–0.35 points against 1.1–1.2 for midpoint dates, which pile ends up at one year. Women need their category from pdt-nsfg (#11). Calibration moves to stage 4
- [x] 4. Weighted Aalen–Johansen with design-based variance in `nsfg/design.py`, with its tests (2026-12-02: `Design.cumulative_incidence`, `standardized_incidence`, `nsfg.divorce.incidence_curves`; `scripts/check_divorce_variance.py`). Linearized se within 3% of a PSU jackknife; imputed 90% intervals cover as often as real-date ones (88–89%); censored KM differs from Aalen–Johansen by under half a se
- [x] 5. Marginal, age-specific and age-standardized estimates by decade of marriage; `scripts/estimate_divorce.py`, figures, `notebooks/divorce.md`. First publishable result (2026-12-03). Standardized to ages at marriage under 30, women's dissolution by 10 years rose from 26% (1960s marriages) to 33–36% (1970s–2000s) and fell to 26% for the 2010s; men's fell from 34% (1980s) to 24% (2010s)
- [x] 6. Secondary: legal divorce, birth cohorts, sensitivity, the comparison with 2017 one change at a time (2026-12-03, `scripts/divorce_secondary.py`). Legal divorce 4–7 points below separation or divorce at 10 years, same trends. Cycles disagree for 1990s marriages (Q p = 0.002 for women at 10 years); within the same cycles the 2010s decline is 5–6 points at 10 years, not 8. From 2017 to now the biggest change is counting separation (1.5–9 points)
