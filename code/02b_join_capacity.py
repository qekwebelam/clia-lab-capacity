#!/usr/bin/env python3
"""02b_join_capacity.py - join county/state lab counts to Census population.

Plain-language note: this script takes the lab counts per county and per state,
adds how many people live there, and works out labs per 100,000 residents.
You do not need to open it. Rules it applies are in docs/CODEBOOK.md.

Input: data/processed/browser_aggregates_Q3_2026.csv (counts of OPEN labs, produced
by streaming the full CMS file; reproduced by 02_build.py when the CMS file is local)
       data/raw/acs5_2024_B01003_county_state.csv, data/raw/acs5_2021_B01003_CT_AK_legacy.csv
Output: data/processed/clia_county_capacity_Q3_2026.csv, clia_state_capacity_Q3_2026.csv,
        paper/stats.json (every number any document quotes)
"""
import json, os
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
Q = "Q3_2026"
# Former Virginia independent cities merged into counties (Census-documented changes).
MERGED = {"51515": "51019", "51560": "51005"}
COUNTS = ["total", "waived", "ppm", "registration", "moderate_high", "hospital", "independent",
          "physician_office", "other", "hospital_mh", "independent_mh", "physician_office_mh",
          "aabb", "active_expired"]
STATE_FIPS = {"AL":"01","AK":"02","AZ":"04","AR":"05","CA":"06","CO":"08","CT":"09","DE":"10","DC":"11","FL":"12",
 "GA":"13","HI":"15","ID":"16","IL":"17","IN":"18","IA":"19","KS":"20","KY":"21","LA":"22","ME":"23","MD":"24",
 "MA":"25","MI":"26","MN":"27","MS":"28","MO":"29","MT":"30","NE":"31","NV":"32","NH":"33","NJ":"34","NM":"35",
 "NY":"36","NC":"37","ND":"38","OH":"39","OK":"40","OR":"41","PA":"42","RI":"44","SC":"45","SD":"46","TN":"47",
 "TX":"48","UT":"49","VT":"50","VA":"51","WA":"53","WV":"54","WI":"55","WY":"56","PR":"72"}


def rates(df):
    for c in ["total", "waived", "ppm", "registration", "moderate_high"]:
        df[f"{c}_per_100k"] = (df[c] / df["population"] * 1e5).round(2)
    return df


def main():
    a = pd.read_csv(P("data/processed", f"browser_aggregates_{Q}.csv"), dtype={"key": str})
    pop = pd.read_csv(P("data/raw/acs5_2024_B01003_county_state.csv"), dtype={"fips": str})
    leg = pd.read_csv(P("data/raw/acs5_2021_B01003_CT_AK_legacy.csv"), dtype={"fips": str})

    cty = a[a.level == "county"].rename(columns={"key": "cms_fips"}).drop(columns="level")
    nofips = cty[cty.cms_fips.str.startswith("NOFIPS")]
    cty = cty[~cty.cms_fips.str.startswith("NOFIPS")].copy()
    cty["fips_county"] = cty.cms_fips.replace(MERGED)
    cty = cty.groupby("fips_county", as_index=False)[COUNTS].sum()

    pc = pop[pop.level == "county"][["fips", "population"]].assign(population_source="ACS 5-year 2020-2024")
    pc = pc[~pc.fips.str.startswith("09")]  # Connecticut planning regions replaced by legacy counties below
    pc = pd.concat([pc, leg.assign(population_source="ACS 5-year 2017-2021 (Connecticut legacy county)")])
    pc = pc.rename(columns={"fips": "fips_county"})
    m = pc.merge(cty, on="fips_county", how="outer", indicator=True)
    unmatched = m[m._merge == "right_only"].copy()   # lab codes with no population row
    out = m[m._merge != "right_only"].drop(columns="_merge").copy()
    out[COUNTS] = out[COUNTS].fillna(0).astype(int)
    out["state_fips"] = out.fips_county.str[:2]
    out = rates(out).sort_values("fips_county")
    out.to_csv(P("data/processed", f"clia_county_capacity_{Q}.csv"), index=False)

    st = a[a.level == "state"].rename(columns={"key": "state"}).drop(columns="level")
    st["state_fips"] = st.state.map(STATE_FIPS)
    ps = pop[pop.level == "state"][["fips", "population"]].rename(columns={"fips": "state_fips"})
    st = st.merge(ps, on="state_fips", how="left")
    st = rates(st).sort_values("state")
    st.to_csv(P("data/processed", f"clia_state_capacity_{Q}.csv"), index=False)

    us = st[st.state_fips.notna() & (st.state != "PR")]
    T = lambda c: int(a[a.level == "state"][c].sum())
    stats = {
        "quarter": Q, "cms_records": 686058, "open_labs": T("total"), "closed_records": 686058 - T("total"),
        "waived": T("waived"), "ppm": T("ppm"), "registration": T("registration"), "moderate_high": T("moderate_high"),
        "hospital": T("hospital"), "independent": T("independent"), "physician_office": T("physician_office"),
        "hospital_mh": T("hospital_mh"), "independent_mh": T("independent_mh"), "physician_office_mh": T("physician_office_mh"),
        "aabb": T("aabb"), "open_but_expired": T("active_expired"),
        "open_labs_no_county_code": int(nofips.total.sum()),
        "open_labs_county_code_unmatched": int(unmatched.total.sum()),
        "unmatched_county_codes": sorted(unmatched.fips_county.tolist()),
        "counties_with_population": int(len(out)),
        "counties_with_zero_open_labs": int((out.total == 0).sum()),
        "counties_with_zero_moderate_high": int((out.moderate_high == 0).sum()),
        "pop_in_counties_zero_moderate_high": int(out.loc[out.moderate_high == 0, "population"].sum()),
        "us50dc_population": int(us.population.sum()),
        "us50dc_moderate_high_per_100k": round(us.moderate_high.sum() / us.population.sum() * 1e5, 2),
        "us50dc_total_per_100k": round(us.total.sum() / us.population.sum() * 1e5, 2),
        "state_mh_per_100k_max": us.sort_values("moderate_high_per_100k").iloc[-1][["state", "moderate_high_per_100k"]].tolist(),
        "state_mh_per_100k_min": us.sort_values("moderate_high_per_100k").iloc[0][["state", "moderate_high_per_100k"]].tolist(),
    }
    os.makedirs(P("paper"), exist_ok=True)
    json.dump(stats, open(P("paper/stats.json"), "w"), indent=1, default=str)
    print(json.dumps(stats, indent=1, default=str))


if __name__ == "__main__":
    main()
