#!/usr/bin/env python3
"""01_fetch.py - download every raw input and log its provenance.

Plain-language note: this script downloads the CMS lab list and the Census files and
writes a receipt for each one (size, fingerprint, link, date) to data/raw/PROVENANCE.txt.
You do not need to open it. Run it first.

Usage:
  python code/01_fetch.py                      # download everything
  python code/01_fetch.py --clia-local FILE    # use a CMS file you already downloaded

CMS rotates download links every quarter. The current link is discovered from the
CMS catalog (https://data.cms.gov/data.json) by picking the newest
"Provider of Services File - Clinical Laboratories" CSV distribution.
"""
import argparse, json, os, shutil, subprocess, sys, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "raw")
PROV = os.path.join(RAW, "PROVENANCE.txt")
CATALOG = "https://data.cms.gov/data.json"
ACS_YEAR = 2024  # ACS 5-year 2020-2024
ACS_URL = f"https://api.census.gov/data/{ACS_YEAR}/acs/acs5?get=NAME,B01003_001E&for=county:*"
ACS_STATE_URL = f"https://api.census.gov/data/{ACS_YEAR}/acs/acs5?get=NAME,B01003_001E&for=state:*"
BOUNDARY_URL = "https://www2.census.gov/geo/tiger/GENZ2024/shp/cb_2024_us_county_20m.zip"
STATE_BOUNDARY_URL = "https://www2.census.gov/geo/tiger/GENZ2024/shp/cb_2024_us_state_20m.zip"
LAYOUT_URL = ("https://data.cms.gov/sites/default/files/2023-07/"
              "50eacc07-7930-4e62-97e3-e04a2dc1e2a3/P.QWB.POSQ.CLIA.LAYOUT.MAR23.pdf")


def log(path, url, note=""):
    subprocess.run([sys.executable, os.path.join(ROOT, "code", "provenance.py"), path, url,
                    "--log", PROV, "--note", note], check=True)


def get(url, dest):
    req = urllib.request.Request(url, headers={"User-Agent": "clia-lab-capacity/1.0"})
    with urllib.request.urlopen(req, timeout=600) as r, open(dest, "wb") as f:
        shutil.copyfileobj(r, f)
    return dest


def latest_clia_url():
    with urllib.request.urlopen(CATALOG, timeout=120) as r:
        cat = json.load(r)
    best = None
    for d in cat["dataset"]:
        if "Provider of Services File - Clinical Laboratories" not in d.get("title", ""):
            continue
        for x in d.get("distribution", []):
            if x.get("mediaType") != "text/csv":
                continue
            end = (x.get("temporal") or [{}])[0].get("endDate", "") if isinstance(x.get("temporal"), list) else ""
            if best is None or end > best[0]:
                best = (end, x["downloadURL"], x.get("title", ""))
    return best


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--clia-local", help="path to a CMS CLIA CSV already downloaded")
    ap.add_argument("--clia-url", help="override the CMS download URL")
    a = ap.parse_args()
    os.makedirs(RAW, exist_ok=True)

    if a.clia_local:
        dest = os.path.join(RAW, os.path.basename(a.clia_local))
        if os.path.abspath(a.clia_local) != os.path.abspath(dest):
            shutil.copy(a.clia_local, dest)
        url = a.clia_url or "https://data.cms.gov/sites/default/files/2026-10/fb46beda-9e19-4141-882e-7da5fd35b6da/Clia_Data.Q3_2026.csv"
        log(dest, url, "supplied locally; URL found via https://data.cms.gov/data.json")
    else:
        end, url, title = (None, a.clia_url, "override") if a.clia_url else latest_clia_url()
        dest = get(url, os.path.join(RAW, url.rsplit("/", 1)[-1]))
        log(dest, url, f"newest CSV in https://data.cms.gov/data.json: {title} (period end {end})")

    for url, name in [(ACS_URL, f"acs5_{ACS_YEAR}_B01003_county.json"),
                      (ACS_STATE_URL, f"acs5_{ACS_YEAR}_B01003_state.json"),
                      (BOUNDARY_URL, BOUNDARY_URL.rsplit("/", 1)[-1]),
                      (STATE_BOUNDARY_URL, STATE_BOUNDARY_URL.rsplit("/", 1)[-1]),
                      (LAYOUT_URL, LAYOUT_URL.rsplit("/", 1)[-1])]:
        p = os.path.join(RAW, name)
        if not os.path.exists(p):
            get(url, p)
            log(p, url)
    print("Fetched. Receipts in", PROV)


if __name__ == "__main__":
    main()
