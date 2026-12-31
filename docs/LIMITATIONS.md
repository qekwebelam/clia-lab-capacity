# Limitations

*Plain-language note: what this dataset cannot tell you. Every credible dataset has a list like this; reviewers look for it.*

1. **No testing specialties.** The public CMS file has no chemistry, hematology, immunohematology or microbiology fields. Specialty grouping needs data CMS has not published (a Freedom of Information Act request is listed in NEXT_STEPS).
2. **Labs, not tests.** Counts treat a 200-bed hospital lab and a single-room clinic lab equally. Test volume fields exist in the CMS file and are planned for v1.1.
3. **Small-county rates swing.** In a county of 1,800 people, one lab moves the rate by more than 50 per 100,000. Read rates for small counties with care.
4. **County of registration, not service area.** People cross county lines for testing; a county with no moderate/high complexity lab may be served by a neighbor.
5. **Multi-site certificates.** Some organizations hold one certificate for several sites (`MLT_SITE_EXCPTN_SW`), which undercounts physical sites.
6. **State-exempt programs.** New York and Washington run CLIA-exempt state programs; 15,457 open labs are flagged CLIA-exempt and are included.
7. **Geography mismatches.** 329 open labs have no county code; 288 carry codes matching no current county (outdated Alaska borough codes; Guam, Northern Mariana Islands, US Virgin Islands). They are in state totals only. Connecticut uses legacy counties with 2017-2021 population. Alaska boroughs 02063 and 02066 appear in the table but not on the map (the map uses 2017 boundaries).
8. **Point in time.** One quarter (July to September 2026). CMS updates the file quarterly.
9. **Source accuracy.** Records are as reported to CMS; 1,180 open labs show an expired certificate date and 98 records use closure code 95, which is not in the published code list.
