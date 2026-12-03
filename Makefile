PROJECT_NAME = MarriageNSFG

# Notebooks are edited as jupytext markdown under notebooks/. The .md is the
# source of truth and is tracked; the .ipynb is generated and gitignored.
NB_DIR = notebooks
NOTEBOOKS = $(basename $(notdir $(wildcard $(NB_DIR)/*.md)))

help:
	@echo "make env         create the environment (mamba)"
	@echo "make env-update  update it from environment.yml"
	@echo "make install     install the nsfg package in editable mode"
	@echo "make data        rebuild the harmonized data from pdt-nsfg's data release"
	@echo "make notebooks   .md -> .ipynb"
	@echo "make markdown    .ipynb -> .md (after editing in Jupyter)"
	@echo "make execute     run every notebook in place"
	@echo "make codebooks   fetch the NSFG codebooks"
	@echo "make estimates   estimate the cohort marriage curves"
	@echo "make figures     plot them"
	@echo "make divorce-estimates  estimate separation and divorce by decade of marriage"
	@echo "make divorce-figures    plot them"
	@echo "make site        build the blog posts in jb/"
	@echo "make validate    check the readers against pdt-nsfg's data"
	@echo "make lint / format / tests / clean"

## mamba, not conda -- the conda solver takes minutes on this environment
CONDA = mamba

env:
	$(CONDA) env create -f environment.yml

env-update:
	$(CONDA) env update -f environment.yml --prune

env-remove:
	$(CONDA) env remove -n MarriageNSFG

install:
	python -m pip install -e ".[dev]"

notebooks:
	@for nb in $(NOTEBOOKS); do \
	  jupytext --to ipynb --update -o $(NB_DIR)/$$nb.ipynb $(NB_DIR)/$$nb.md || exit 1; \
	done

markdown:
	@for nb in $(NOTEBOOKS); do \
	  jupytext --to md:myst -o $(NB_DIR)/$$nb.md $(NB_DIR)/$$nb.ipynb || exit 1; \
	done

## Execute every notebook and summarize each; fail if any had an error.
## Every notebook runs even after one fails, so the summary is complete.
execute: notebooks
	@failed=0; for nb in $(NOTEBOOKS); do \
	  printf '  %-26s ' $$nb; \
	  if jupyter nbconvert --execute --inplace --allow-errors \
	      $(NB_DIR)/$$nb.ipynb >/dev/null 2>&1; then \
	    python scripts/check_notebook.py $(NB_DIR)/$$nb.ipynb || failed=1; \
	  else echo "FAILED TO RUN"; failed=1; fi; \
	done; exit $$failed

## clean_nsfg is the hub: it reads pdt-nsfg's data release (nsfg.paths) and writes data/interim
data:
	jupytext --to ipynb --update -o $(NB_DIR)/clean_nsfg.ipynb $(NB_DIR)/clean_nsfg.md
	jupyter nbconvert --execute --inplace $(NB_DIR)/clean_nsfg.ipynb

## Design-based estimates of marriage by cohort, over imputations of the coarse dates. Needs data/interim.
estimates:
	python scripts/estimate_marriage.py

figures: estimates
	python scripts/plot_marriage.py

## Separation and divorce by decade of marriage (Task 25). Needs data/interim.
divorce-estimates:
	python scripts/estimate_divorce.py

divorce-figures: divorce-estimates
	python scripts/plot_divorce.py

codebooks:
	python scripts/fetch_codebooks.py

## Blog posts -> GitHub Pages. See jb/Makefile for the rest.
site:
	$(MAKE) -C jb build-local

site-deploy:
	$(MAKE) -C jb deploy

lint:
	ruff check nsfg/ scripts/ tests/

format:
	ruff format nsfg/ scripts/ tests/
	jupytext --pipe black $(NB_DIR)/*.md

## Unit tests. These need no survey data.
tests:
	pytest -q

## Per-cycle counts, reconstructed-age feasibility, cross-cycle continuity.
## Reads pdt-nsfg's data release.
validate:
	python -m nsfg.validate

clean:
	rm -f $(NB_DIR)/*.ipynb $(NB_DIR)/archive/*.ipynb
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true

.PHONY: help env env-update env-remove install validate estimates figures divorce-estimates divorce-figures site site-deploy notebooks markdown execute data codebooks lint format tests clean
