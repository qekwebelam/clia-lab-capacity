# CLIA Laboratory Capacity Dataset and Public Map

**Status: v1.0.0.** [![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25838470.svg)](https://doi.org/10.5281/zenodo.25838470) Data quarter: July to September 2026 (CMS Provider of Services file, Q3 2026 release).

Every US laboratory that tests human specimens must hold a certificate under the Clinical Laboratory Improvement Amendments of 1988 (CLIA). This project turns the federal list of those laboratories into a clean county and state table: how many open labs each place has, whether they run only simple waived tests or moderate and high complexity testing, what kind of lab they are (hospital, independent, physician office), and how that compares to population. It supplies the denominators for measuring laboratory quality as rates, and a public map anyone can use.

## What is in it

| File | What it is |
|---|---|
| `data/processed/clia_county_capacity_Q3_2026.csv` | One row per county: counts and rates per 100,000 |
| `data/processed/clia_state_capacity_Q3_2026.csv` | One row per state and territory |
| `map/` | The interactive map (open `map/index.html` through any web server) |
| `docs/DATA_QUALITY_AUDIT.md` | What we found checking the CMS file |
| `docs/CODEBOOK.md`, `docs/LIMITATIONS.md` | Every column defined; what the data cannot tell you |
| `data/qa/browser_profile_Q3_2026.json` | Totals from a full pass over the CMS file, used to check the pipeline |

## How to rebuild

```
python code/01_fetch.py            # downloads CMS + Census files, logs provenance
python code/02_build.py            # lab-level table and counts from the CMS file
python code/02b_join_capacity.py   # joins population, writes county/state tables and paper/stats.json
python code/04_figures.py          # figures and extra statistics (paper/figures/)
```
v1.0 counts were produced by streaming the full CMS file in a browser (the build machine could not reach data.cms.gov); `data/qa/browser_profile_Q3_2026.json` holds the totals that `02_build.py` must reproduce exactly.

## Sources
- CMS, Provider of Services File, Clinical Laboratories, Q3 2026: https://data.cms.gov/provider-characteristics/hospitals-and-other-facilities/provider-of-services-file-clinical-laboratories
- US Census Bureau, ACS 5-year 2020-2024, table B01003 (2017-2021 for Connecticut legacy counties)
- County boundaries: us-atlas 3.0.1 (Census cartographic boundary files)

See `data/raw/PROVENANCE.txt` for file sizes, fingerprints and dates.

## License and citation
Code MIT; data and documents CC BY 4.0. Cite as: Ekwebelam, Q. (2026). *CLIA Laboratory Capacity Dataset and Public Map* (v1.0.0). Zenodo. https://doi.org/10.5281/zenodo.25838470

All versions: https://doi.org/10.5281/zenodo.25838469

Maintainer: Queenesther Ekwebelam, Independent Researcher, Indianapolis, Indiana, USA · ORCID [0009-0003-9366-6812](https://orcid.org/0009-0003-9366-6812) · ekwebelamqueen@gmail.com

AI assistance: Claude assisted with code and data handling. The author makes every classification decision and checks every count against the source file.
