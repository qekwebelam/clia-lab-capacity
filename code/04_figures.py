#!/usr/bin/env python3
"""04_figures.py - preprint figures and extra statistics.

Plain-language note: draws the county map and the state ranking used in the
preprint, and adds the county-size table numbers to paper/stats.json. You do not
need to open it. Run with --final only after the author has verified the numbers;
without it every figure carries a DRAFT mark.
"""
import json, math, os, sys
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
from matplotlib.patches import Patch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(ROOT, *a)
FINAL = "--final" in sys.argv
RAMP = ["#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#256abf", "#184f95", "#0d366b"]
ZERO, NODATA, INK2 = "#c9c7c1", "#ecebe7", "#4a4a46"
plt.rcParams.update({"font.family": "serif", "font.serif": ["DejaVu Serif"], "font.size": 8,
                     "axes.edgecolor": "#9a9a94", "axes.linewidth": 0.6})


def draft(fig):
    if not FINAL:
        fig.text(0.98, 0.90, "DRAFT - not verified", ha="right", va="top", fontsize=7, color="#b23b3b")


# ---------- topojson decoding ----------
def decode(topo):
    sx, sy = topo["transform"]["scale"]; tx, ty = topo["transform"]["translate"]
    arcs = []
    for arc in topo["arcs"]:
        x = y = 0; pts = []
        for dx, dy in arc:
            x += dx; y += dy; pts.append((x * sx + tx, y * sy + ty))
        arcs.append(pts)

    def ring(idx):
        out = []
        for i in idx:
            pts = arcs[i] if i >= 0 else arcs[~i][::-1]
            out.extend(pts if not out else pts[1:])
        return out

    feats = {}
    for g in topo["objects"]["counties"]["geometries"]:
        if g.get("type") == "Polygon":
            polys = [[ring(r) for r in g["arcs"]]]
        elif g.get("type") == "MultiPolygon":
            polys = [[ring(r) for r in p] for p in g["arcs"]]
        else:
            continue
        feats[g["id"]] = polys
    return feats


def albers(lon, lat, lon0=-96, lat0=23, p1=29.5, p2=45.5):
    r = math.radians
    n = (math.sin(r(p1)) + math.sin(r(p2))) / 2
    C = math.cos(r(p1)) ** 2 + 2 * n * math.sin(r(p1))
    rho0 = math.sqrt(C - 2 * n * math.sin(r(lat0))) / n
    rho = np.sqrt(C - 2 * n * np.sin(np.radians(lat))) / n
    th = n * np.radians(lon - lon0)
    return rho * np.sin(th), rho0 - rho * np.cos(th)


def project(fips, ring):
    a = np.array(ring)
    lon, lat = a[:, 0], a[:, 1]
    st = fips[:2]
    if st == "02":
        lon = np.where(lon > 0, lon - 360, lon)
        x, y = albers(lon, lat, lon0=-154, lat0=50, p1=55, p2=65)
        return np.c_[x * 0.35 - 0.33, y * 0.35 + 0.05]
    if st == "15":
        x, y = albers(lon, lat, lon0=-157, lat0=13, p1=8, p2=18)
        return np.c_[x - 0.19, y - 0.06]
    x, y = albers(lon, lat)
    return np.c_[x, y]


def county_map(cty, out):
    topo = json.load(open(P("map/data/counties-10m.json")))
    feats = decode(topo)
    rate = dict(zip(cty.fips_county, cty.moderate_high / cty.population * 1e5))
    vals = np.array([v for v in rate.values() if v > 0 and np.isfinite(v)])
    qs = np.quantile(vals, np.linspace(0, 1, 8)[1:-1])
    polys, colors = [], []
    for fips, pp in feats.items():
        if fips[:2] in {"60", "66", "69", "72", "78"}:
            continue
        v = rate.get(fips)
        col = NODATA if v is None or not np.isfinite(v) else ZERO if v == 0 else RAMP[int(np.searchsorted(qs, v, side="right"))]
        for poly in pp:
            polys.append(project(fips, poly[0])); colors.append(col)
    fig, ax = plt.subplots(figsize=(7.0, 4.2))
    ax.add_collection(PolyCollection(polys, facecolors=colors, edgecolors="white", linewidths=0.08))
    ax.autoscale_view(); ax.set_aspect("equal"); ax.axis("off")
    edges = np.r_[vals.min(), qs, vals.max()]
    handles = [Patch(fc=RAMP[i], label=f"{edges[i]:.1f}-{edges[i+1]:.1f}") for i in range(7)]
    handles += [Patch(fc=ZERO, label="0"), Patch(fc=NODATA, ec="#bbb", lw=0.4, label="No data")]
    ax.legend(handles=handles, loc="upper center", frameon=False, fontsize=6.5, ncol=5, handlelength=1.6,
              columnspacing=1.0, title="Moderate/high complexity labs per 100,000 residents (quantile bins)",
              title_fontsize=6.8, bbox_to_anchor=(0.5, 0.02))
    draft(fig)
    fig.savefig(out, bbox_inches="tight", dpi=300); plt.close(fig)
    return [round(float(x), 2) for x in edges]


def state_bars(st, us_rate, out):
    s = st.sort_values("moderate_high_per_100k")
    fig, ax = plt.subplots(figsize=(7.0, 3.0))
    x = np.arange(len(s))
    ax.bar(x, s.moderate_high_per_100k, width=0.72, color=RAMP[4], edgecolor="white", linewidth=0.3)
    ax.axhline(us_rate, color=INK2, lw=0.8, ls="--")
    ax.text(0.3, us_rate + 0.4, f"US (50 states + DC): {us_rate:.2f}", fontsize=6.5, color=INK2)
    ax.set_xticks(x); ax.set_xticklabels(s.state, rotation=90, fontsize=6)
    ax.set_xlim(-0.7, len(s) - 0.3)
    ax.set_ylabel("Moderate/high complexity labs\nper 100,000 residents")
    ax.grid(axis="y", color="#e3e2dd", lw=0.5); ax.set_axisbelow(True)
    for sp in ["top", "right"]:
        ax.spines[sp].set_visible(False)
    draft(fig)
    fig.savefig(out, bbox_inches="tight", dpi=300); plt.close(fig)


def main():
    stats = json.load(open(P("paper/stats.json")))
    cty = pd.read_csv(P("data/processed/clia_county_capacity_Q3_2026.csv"), dtype={"fips_county": str})
    st = pd.read_csv(P("data/processed/clia_state_capacity_Q3_2026.csv"))
    st = st[st.state_fips.notna() & (st.state != "PR")]
    os.makedirs(P("paper/figures"), exist_ok=True)
    stats["fig1_bins"] = county_map(cty, P("paper/figures/fig1_county_map.pdf"))
    county_map(cty, P("paper/figures/fig1_county_map.png"))
    state_bars(st, stats["us50dc_moderate_high_per_100k"], P("paper/figures/fig2_state_rates.pdf"))
    state_bars(st, stats["us50dc_moderate_high_per_100k"], P("paper/figures/fig2_state_rates.png"))

    c = cty[cty.population > 0].copy()
    c["tier"] = pd.cut(c.population, [0, 1e4, 5e4, 2.5e5, 1e10], right=False,
                       labels=["<10,000", "10,000-49,999", "50,000-249,999", ">=250,000"])
    tiers = []
    for t, g in c.groupby("tier", observed=True):
        z = g.moderate_high == 0
        tiers.append({"tier": str(t), "counties": int(len(g)), "population": int(g.population.sum()),
                      "labs": int(g.total.sum()), "mh": int(g.moderate_high.sum()),
                      "total_per_100k": round(g.total.sum() / g.population.sum() * 1e5, 1),
                      "mh_per_100k": round(g.moderate_high.sum() / g.population.sum() * 1e5, 1),
                      "zero_mh": int(z.sum()), "zero_mh_pop": int(g.population[z].sum())})
    stats["tiers"] = tiers
    zc = c[c.moderate_high == 0]
    stats["zero_mh_median_pop"] = int(zc.population.median())
    stats["zero_mh_max_pop"] = int(zc.population.max())
    stats["hospital_labs_in_zero_mh_counties"] = int(zc.hospital.sum())
    stats["county_mh_rate_median"] = round(float(c.moderate_high_per_100k.median()), 2)
    stats["county_mh_rate_iqr"] = [round(float(x), 2) for x in c.moderate_high_per_100k.quantile([.25, .75])]
    stats["state_mh_rate_median"] = round(float(st.moderate_high_per_100k.median()), 2)
    stats["marion_in"] = c[c.fips_county == "18097"][["population", "total", "moderate_high", "moderate_high_per_100k"]].iloc[0].tolist()
    # values recorded from the full-file profile (data/qa/browser_profile_Q3_2026.json, docs/DATA_QUALITY_AUDIT.md)
    stats.update({"term_08": 191197, "term_01": 136223, "term_12": 25939, "exempt": 15457, "va": 1111,
                  "cap": 7419, "cola": 5800, "jcaho": 3280, "pharmacy": 22634, "public_health": 1049,
                  "compliance": 15237, "accreditation": 15821, "term95": 98,
                  "cms_summary_registered_dec2026": 296849})
    json.dump(stats, open(P("paper/stats.json"), "w"), indent=1, default=str)
    print("figures written; tiers:", tiers)


if __name__ == "__main__":
    main()
