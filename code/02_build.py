#!/usr/bin/env python3
"""02_build.py - clean, classify and aggregate the CMS lab list.

Plain-language note: this script keeps one row per lab, marks which labs are open,
sorts each lab into a certificate class and a lab type, attaches its county, and
counts labs per county and per state against Census population. You do not need
to open it. Every rule it applies is listed in docs/CODEBOOK.md.

Outputs (data/processed/):
  clia_labs_<Q>.csv              every record, cleaned, with flags (open and closed)
  clia_county_capacity_<Q>.csv   one row per county: counts and rates per 100,000
  clia_state_capacity_<Q>.csv    one row per state or territory
"""
import glob, json, os, re, sys
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW, OUT = os.path.join(ROOT, "data", "raw"), os.path.join(ROOT, "data", "processed")

# Provisional rules. Each one is a judgment call the author rules on (docs/VERIFY_CHECKLIST.md).
CERT_CLASS = {"1": "moderate_high", "3": "moderate_high", "2": "waived",
              "4": "ppm", "9": "registration"}
CERT_NAME = {"1": "Compliance", "2": "Waiver", "3": "Accreditation",
             "4": "Provider-performed microscopy", "9": "Registration"}
LAB_TYPE = {"14": "hospital", "15": "independent", "21": "physician_office"}
FAC_NAME = {"01": "Ambulance", "02": "Ambulatory surgery center", "03": "Ancillary test site",
            "04": "Assisted living facility", "05": "Blood bank", "06": "Community clinic",
            "07": "Comprehensive outpatient rehab", "08": "ESRD dialysis",
            "09": "Federally qualified health center", "10": "Health fair",
            "11": "Health maintenance organization", "12": "Home health agency", "13": "Hospice",
            "14": "Hospital", "15": "Independent", "16": "Industrial", "17": "Insurance",
            "18": "ICF/IID", "19": "Mobile lab", "20": "Pharmacy", "21": "Physician office",
            "22": "Other practitioner", "23": "Prison", "24": "Public health laboratory",
            "25": "Rural health clinic", "26": "School/student health service",
            "27": "Skilled nursing/nursing facility", "28": "Tissue bank/repository", "29": "Other"}
ACCREDITORS = ["A2LA", "AABB", "AOA", "ASHI", "CAP", "COLA", "JCAHO"]
CLASSES = ["waived", "ppm", "registration", "moderate_high"]
TYPES = ["hospital", "independent", "physician_office", "other"]


def quarter_tag(path):
    m = re.search(r"Q(\d)_(\d{4})", os.path.basename(path), re.I)
    return f"Q{m.group(1)}_{m.group(2)}" if m else "unknown"


def load_acs(name):
    rows = json.load(open(os.path.join(RAW, name)))
    df = pd.DataFrame(rows[1:], columns=rows[0])
    df["population"] = pd.to_numeric(df["B01003_001E"], errors="coerce")
    return df


def main():
    files = sorted(glob.glob(os.path.join(RAW, "*[Cc]lia*[Dd]ata*.csv")))
    if not files:
        sys.exit("No CMS CLIA CSV in data/raw. Run 01_fetch.py first.")
    src = files[-1]
    q = quarter_tag(src)
    df = pd.read_csv(src, dtype=str, keep_default_na=False, encoding="latin-1")
    n_raw = len(df)

    lab = pd.DataFrame({
        "clia_number": df["PRVDR_NUM"].str.strip(),
        "facility_name": df["FAC_NAME"].str.strip(),
        "address": df["ST_ADR"].str.strip(),
        "city": df["CITY_NAME"].str.strip(),
        "state": df["STATE_CD"].str.strip(),
        "zip5": df["ZIP_CD"].str.strip().str[:5],
        "fips_county": (df["FIPS_STATE_CD"].str.strip().str.zfill(2) +
                        df["FIPS_CNTY_CD"].str.strip().str.zfill(3)).where(
                            (df["FIPS_STATE_CD"].str.strip() != "") & (df["FIPS_CNTY_CD"].str.strip() != ""), ""),
        "termination_code": df["PGM_TRMNTN_CD"].str.strip(),
        "clia_termination_code": df["CLIA_TRMNTN_CD"].str.strip(),
        "certificate_type_code": df["CRTFCT_TYPE_CD"].str.strip(),
        "facility_type_code": df["GNRL_FAC_TYPE_CD"].str.strip(),
        "lab_classification_code": df["CURRENT_CLIA_LAB_CLSFCTN_CD"].str.strip(),
        "certificate_expiration_date": df["TRMNTN_EXPRTN_DT"].str.strip(),
        "certificate_effective_date": df["CRTFCT_EFCTV_DT"].str.strip(),
        "original_certification_date": df["ORGNL_PRTCPTN_DT"].str.strip(),
        "accreditation_schedule_code": df["ACRDTN_SCHDL_CD"].str.strip(),
        "compliance_schedule_code": df["FORM_1557_CRTFCT_SCHDL_CD"].str.strip(),
        "annual_test_volume_116": pd.to_numeric(df["FORM_116_TEST_VOL_CNT"], errors="coerce"),
        "waived_test_volume": pd.to_numeric(df["WVD_TEST_VOL_CNT"], errors="coerce"),
        "ppm_test_volume": pd.to_numeric(df["PPMP_TEST_VOL_CNT"], errors="coerce"),
        "cbsa_urban_rural": df["CBSA_URBN_RRL_IND"].str.strip(),
    })
    for a in ACCREDITORS:
        lab[f"accredited_{a.lower()}"] = df[f"{a}_ACRDTD_CD"].str.strip().eq("X")
    lab["active"] = lab["termination_code"].eq("00")
    lab["certificate_type"] = lab["certificate_type_code"].map(CERT_NAME).fillna("Unknown")
    lab["certificate_class"] = lab["certificate_type_code"].map(CERT_CLASS).fillna("unknown")
    lab["facility_type"] = lab["facility_type_code"].map(FAC_NAME).fillna("Unknown")
    lab["lab_type"] = lab["facility_type_code"].map(LAB_TYPE).fillna("other")
    # Data quality flags (flag, never silently drop)
    lab["flag_duplicate_clia_number"] = lab["clia_number"].duplicated(keep=False)
    key = lab["facility_name"].str.upper() + "|" + lab["address"].str.upper() + "|" + lab["zip5"]
    lab["flag_same_name_address_other_number"] = lab["active"] & key.duplicated(keep=False) & lab["active"].groupby(key).transform("sum").gt(1)
    lab["flag_missing_county"] = lab["fips_county"].eq("")
    lab["flag_active_but_expired"] = lab["active"] & lab["certificate_expiration_date"].ne("") & \
        (lab["certificate_expiration_date"] < "20261001")
    lab["flag_termination_code_not_in_layout"] = ~lab["termination_code"].isin(
        [f"{i:02d}" for i in list(range(0, 18)) + [20, 33, 80, 99]])
    lab["flag_termination_codes_disagree"] = lab["termination_code"].ne(lab["clia_termination_code"])

    acs_c = load_acs([f for f in os.listdir(RAW) if f.endswith("_county.json")][0])
    acs_c["fips_county"] = acs_c["state"] + acs_c["county"]
    lab["flag_county_not_in_census"] = ~lab["flag_missing_county"] & ~lab["fips_county"].isin(acs_c["fips_county"])

    os.makedirs(OUT, exist_ok=True)
    lab.to_csv(os.path.join(OUT, f"clia_labs_{q}.csv"), index=False)

    act = lab[lab["active"]]

    def wide(g, by):
        a = pd.crosstab(g[by], g["certificate_class"]).reindex(columns=CLASSES, fill_value=0)
        b = pd.crosstab(g[by], g["lab_type"]).reindex(columns=TYPES, fill_value=0).add_prefix("type_")
        c = pd.crosstab(g[by], [g["lab_type"], g["certificate_class"]])
        c.columns = [f"{t}_{k}" for t, k in c.columns]
        c = c.reindex(columns=[f"{t}_{k}" for t in TYPES for k in CLASSES], fill_value=0)
        out = pd.concat([a, b, c], axis=1)
        out.insert(0, "labs_total", a.sum(axis=1))
        out["accredited_aabb"] = g.groupby(by)["accredited_aabb"].sum()
        return out.fillna(0).astype(int).reset_index()

    cty = acs_c[["fips_county", "NAME", "population"]].rename(columns={"NAME": "county_name"})
    cty = cty.merge(wide(act[act["fips_county"].ne("")], "fips_county"), on="fips_county", how="left").fillna(0)
    count_cols = [c for c in cty.columns if c not in ("fips_county", "county_name", "population")]
    cty[count_cols] = cty[count_cols].astype(int)
    for col in ["labs_total"] + CLASSES:
        cty[f"{col}_per_100k"] = (cty[col] / cty["population"] * 1e5).round(2)
    cty["state_fips"] = cty["fips_county"].str[:2]
    cty.to_csv(os.path.join(OUT, f"clia_county_capacity_{q}.csv"), index=False)

    st = wide(act, "state")
    acs_s = load_acs([f for f in os.listdir(RAW) if f.endswith("_state.json")][0])
    acs_s["state"] = acs_s["state"].map(lab[lab["fips_county"].ne("")].assign(sf=lambda d: d["fips_county"].str[:2])
                                        .groupby("sf")["state"].agg(lambda s: s.mode().iat[0]))
    st = st.merge(acs_s[["state", "NAME", "population"]].rename(columns={"NAME": "state_name"}), on="state", how="left")
    for col in ["labs_total"] + CLASSES:
        st[f"{col}_per_100k"] = (st[col] / st["population"] * 1e5).round(2)
    st.to_csv(os.path.join(OUT, f"clia_state_capacity_{q}.csv"), index=False)
    print(f"{q}: {n_raw} records, {int(lab['active'].sum())} active; {len(cty)} counties; {len(st)} states/territories")


if __name__ == "__main__":
    main()
