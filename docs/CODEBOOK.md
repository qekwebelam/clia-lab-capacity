# Codebook: CLIA Laboratory Capacity Dataset, Q3 2026

*Plain-language note: this lists every column in the county and state tables, what it means, and where it comes from. Open it when you want to know exactly what a number counts.*

Unit: one row per county (`clia_county_capacity_Q3_2026.csv`) or per state or territory (`clia_state_capacity_Q3_2026.csv`).
Universe: **open** laboratories only, meaning CMS program termination code `PGM_TRMNTN_CD = 00` ("Active provider"). In this release the CLIA termination code agrees with it on every record.

| Column | Definition | Source field and rule |
|---|---|---|
| fips_county | 5-digit county FIPS code | `FIPS_STATE_CD` + `FIPS_CNTY_CD` (zero-padded). 51515→51019 and 51560→51005 (former Virginia cities merged into counties) |
| state / state_fips | State postal code / 2-digit FIPS | `STATE_CD` |
| population | Total population | ACS 5-year 2020-2024, B01003_E001. Connecticut: ACS 5-year 2017-2021 for the 8 legacy counties (see `population_source`) |
| total | Open labs | count of records |
| waived | Labs holding a Certificate of Waiver | `CRTFCT_TYPE_CD = 2` |
| ppm | Provider-performed microscopy certificate | `CRTFCT_TYPE_CD = 4` |
| registration | Registration certificate (applied for nonwaived testing, survey pending) | `CRTFCT_TYPE_CD = 9` |
| moderate_high | Labs certified for moderate or high complexity testing | `CRTFCT_TYPE_CD` in {1 Compliance, 3 Accreditation} |
| hospital / independent / physician_office | Lab type | `GNRL_FAC_TYPE_CD` = 14 / 15 / 21 |
| other | All other facility types (pharmacy, nursing facility, clinic, etc.) | `GNRL_FAC_TYPE_CD` not in {14,15,21} |
| hospital_mh, independent_mh, physician_office_mh | Lab type × moderate/high complexity | both rules above |
| aabb | AABB-accredited (a yes/no accreditation flag, **not** a testing specialty) | `AABB_ACRDTD_CD = X` |
| active_expired | Open, but certificate expiration date before 2026-10-01 | `TRMNTN_EXPRTN_DT` < 20261001 |
| *_per_100k | Count ÷ population × 100,000, rounded to 2 decimals | computed |

Not available in the public file: testing specialties and subspecialties (chemistry, hematology, immunohematology, microbiology). See LIMITATIONS.
