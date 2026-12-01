# Previous estimates

The cohort marriage curves as published before the 2026-12-01 update, for the comparison figures (`marriage_by_cohort_{sex}_comparison.png`). They are aggregate estimates (percent ever married by birth cohort and age), not respondent data.

They come from `scripts/estimate_marriage.py` at commit 437fb76: this repository's own reading of the NSFG public-use files for cycles 3 to 12 (1982 to 2022–2023), with 90% intervals from 101 weighted bootstrap resamples. The current estimates read the NSFG through pdt-nsfg, add cycle 13 (2024–2025), and take their intervals from the survey design (Task 16 on the project board).
