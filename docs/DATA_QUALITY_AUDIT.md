# Data quality audit: CMS Provider of Services File, Clinical Laboratories, Q3 2026

*Plain-language note: what we checked in the federal file and what we found. This becomes its own short report in the release.*

| Check | Result |
|---|---|
| Records | 686,058; 103 columns; 0 rows with the wrong number of fields |
| Duplicate CLIA numbers | 0 |
| Open (code 00) vs closed | 299,345 open; 386,713 closed |
| Program vs CLIA termination code agree | Yes, on every record |
| Largest closure reasons | 08 nonpayment of fees (191,197); 01 merger/closure (136,223); 12 no longer testing (25,939) |
| Codes not in the published layout | 95 (98 records) |
| Open labs with expired certificate date (before 2026-10-01) | 1,180 |
| Open labs with no county code | 329 (largest: foreign "FN" 116, Mississippi 66, Georgia 41) |
| Open labs with county codes not in Census 2024 | 3,303 before fixes; 288 after Connecticut legacy-county and Virginia merger handling |
| Connecticut | CMS still uses the 8 former counties; Census replaced them with 9 planning regions in 2022 |
| Alaska | 10 outdated borough codes (02010, 02040, 02080, 02120, 02190, 02200, 02210, 02260, 02270, 02280) |
| AABB-accredited open labs | 246 (too few to stand in for blood bank testing) |
| Specialty fields | None in the public file |

