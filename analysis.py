#!/usr/bin/env python3
"""
The Email That Sells — A/B test analysis on the Hillstrom MineThatData dataset.

Source (primary, verified): Kevin Hillstrom, "The MineThatData E-Mail Analytics
And Data Mining Challenge" (20 March 2008), blog.minethatdata.com.
Dataset URL: http://www.minethatdata.com/Kevin_Hillstrom_MineThatData_E-MailAnalytics_DataMiningChallenge_2008.03.20.csv

The dataset was published publicly for analysis; the challenge post encourages
participants to write papers and share findings. No formal license (e.g. CC)
is stated on the source page, so this repository does NOT redistribute the raw
file: this script downloads it from the primary source.

Usage:  python3 analysis.py [path_to_csv]
Output: data/stats.json and charts/*.svg (next to this script).
Requires: pandas, numpy, scipy.
"""
import hashlib
import json
import math
import os
import sys
import urllib.request

import numpy as np
import pandas as pd
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
DATA_URL = ("http://www.minethatdata.com/"
            "Kevin_Hillstrom_MineThatData_E-MailAnalytics_DataMiningChallenge_2008.03.20.csv")
BLOG_URL = "https://blog.minethatdata.com/2008/03/minethatdata-e-mail-analytics-and-data.html"
RNG_SEED = 20261211
N_BOOT = 5000
ALPHA = 0.05


# ----------------------------------------------------------------------------- data
def load_data(path=None):
    if path is None:
        path = os.path.join(HERE, "data", "hillstrom_raw.csv")
    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        print(f"Downloading dataset from {DATA_URL}")
        urllib.request.urlretrieve(DATA_URL, path)
    with open(path, "rb") as fh:
        raw = fh.read()
    sha = hashlib.sha256(raw).hexdigest()
    df = pd.read_csv(path)
    return df, {"path": os.path.basename(path), "bytes": len(raw), "sha256": sha}


# ----------------------------------------------------------------------------- helpers
def z_test_props(x1, n1, x2, n2):
    """Two-proportion z-test (pooled SE for p-value, unpooled SE for CI)."""
    p1, p2 = x1 / n1, x2 / n2
    diff = p1 - p2
    p_pool = (x1 + x2) / (n1 + n2)
    se_pool = math.sqrt(p_pool * (1 - p_pool) * (1 / n1 + 1 / n2))
    z = diff / se_pool if se_pool > 0 else 0.0
    p = 2 * (1 - stats.norm.cdf(abs(z)))
    se = math.sqrt(p1 * (1 - p1) / n1 + p2 * (1 - p2) / n2)
    zc = stats.norm.ppf(1 - ALPHA / 2)
    return {"p1": p1, "p2": p2, "diff": diff, "se": se, "z": z, "p": p,
            "ci_lo": diff - zc * se, "ci_hi": diff + zc * se,
            "rel_lift": diff / p2 if p2 > 0 else None}


def boot_diff_mean(a, b, n_boot=N_BOOT, seed=RNG_SEED):
    """Bootstrap CI for mean(a) - mean(b), chunked for memory."""
    rng = np.random.default_rng(seed)
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    diffs = []
    chunk = 500
    done = 0
    while done < n_boot:
        k = min(chunk, n_boot - done)
        ia = rng.integers(0, len(a), size=(k, len(a)))
        ib = rng.integers(0, len(b), size=(k, len(b)))
        diffs.append(a[ia].mean(axis=1) - b[ib].mean(axis=1))
        done += k
    diffs = np.concatenate(diffs)
    return float(np.percentile(diffs, 2.5)), float(np.percentile(diffs, 97.5))


def mean_effect(a, b):
    """Difference in means with Welch t-test and bootstrap CI."""
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    diff = a.mean() - b.mean()
    t, p = stats.ttest_ind(a, b, equal_var=False)
    lo, hi = boot_diff_mean(a, b)
    return {"mean1": float(a.mean()), "mean2": float(b.mean()), "diff": float(diff),
            "t": float(t), "p": float(p), "boot_ci_lo": lo, "boot_ci_hi": hi,
            "rel_lift": float(diff / b.mean()) if b.mean() != 0 else None}


def power_prop(p0, mde, n1, n2, alpha=ALPHA):
    """Normal-approx power for two proportions, baseline p0, effect mde."""
    p1 = p0 + mde
    if p1 <= 0 or p1 >= 1:
        return 0.0
    p_pool = (p1 * n1 + p0 * n2) / (n1 + n2)
    se0 = math.sqrt(p_pool * (1 - p_pool) * (1 / n1 + 1 / n2))
    se1 = math.sqrt(p1 * (1 - p1) / n1 + p0 * (1 - p0) / n2)
    za = stats.norm.ppf(1 - alpha / 2)
    return float(stats.norm.cdf((mde - za * se0) / se1) + stats.norm.cdf((-mde - za * se0) / se1))


def mde_prop(p0, n1, n2, target=0.80):
    lo, hi = 1e-9, min(0.5, 1 - p0 - 1e-9)
    for _ in range(80):
        mid = (lo + hi) / 2
        if power_prop(p0, mid, n1, n2) < target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def smd_binary(p1, p2):
    denom = math.sqrt((p1 * (1 - p1) + p2 * (1 - p2)) / 2)
    return float((p1 - p2) / denom) if denom > 0 else 0.0


def smd_numeric(a, b):
    denom = math.sqrt((np.var(a, ddof=1) + np.var(b, ddof=1)) / 2)
    return float((np.mean(a) - np.mean(b)) / denom) if denom > 0 else 0.0


def r6(x):
    if x is None:
        return None
    if isinstance(x, (np.floating, np.integer)):
        x = x.item()
    return round(float(x), 6) if isinstance(x, float) else x


def clean(obj):
    if isinstance(obj, dict):
        return {k: clean(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [clean(v) for v in obj]
    if isinstance(obj, float):
        if obj != 0 and abs(obj) < 1e-4:
            return float(f"{obj:.3e}")
        return round(obj, 6)
    if isinstance(obj, (np.floating, np.integer)):
        return clean(obj.item())
    if isinstance(obj, (np.bool_,)):
        return bool(obj)
    return obj


# ----------------------------------------------------------------------------- charts (hand-rolled SVG)
def svg_bars(path, title, labels, values, los, his, ylabel, fmt="{:.2f}", color="#2563eb"):
    w, h, ml, mr, mt, mb = 640, 380, 70, 20, 46, 56
    iw, ih = w - ml - mr, h - mt - mb
    vmax = max(his) * 1.15 if max(his) > 0 else 1
    vmin = min(0.0, min(los) * 1.15)
    span = vmax - vmin

    def Y(v):
        return mt + ih - (v - vmin) / span * ih

    n = len(labels)
    bw = iw / n * 0.55
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
             f'viewBox="0 0 {w} {h}" font-family="sans-serif" font-size="13">',
             f'<rect width="{w}" height="{h}" fill="white"/>',
             f'<text x="{w/2}" y="26" text-anchor="middle" font-size="16" font-weight="bold">{title}</text>']
    for i in range(6):
        v = vmin + span * i / 5
        y = Y(v)
        parts.append(f'<line x1="{ml}" y1="{y:.1f}" x2="{ml+iw}" y2="{y:.1f}" stroke="#e5e7eb"/>')
        parts.append(f'<text x="{ml-8}" y="{y+4:.1f}" text-anchor="end">{fmt.format(v)}</text>')
    y0 = Y(0)
    parts.append(f'<line x1="{ml}" y1="{y0:.1f}" x2="{ml+iw}" y2="{y0:.1f}" stroke="#9ca3af"/>')
    for i, (lab, v, lo, hi) in enumerate(zip(labels, values, los, his)):
        cx = ml + iw * (i + 0.5) / n
        yv, ylo, yhi = Y(v), Y(lo), Y(hi)
        top, bot = min(yv, y0), max(yv, y0)
        parts.append(f'<rect x="{cx-bw/2:.1f}" y="{top:.1f}" width="{bw:.1f}" height="{max(bot-top,1):.1f}" fill="{color}"/>')
        parts.append(f'<line x1="{cx:.1f}" y1="{yhi:.1f}" x2="{cx:.1f}" y2="{ylo:.1f}" stroke="#111827" stroke-width="2"/>')
        parts.append(f'<line x1="{cx-7:.1f}" y1="{yhi:.1f}" x2="{cx+7:.1f}" y2="{yhi:.1f}" stroke="#111827" stroke-width="2"/>')
        parts.append(f'<line x1="{cx-7:.1f}" y1="{ylo:.1f}" x2="{cx+7:.1f}" y2="{ylo:.1f}" stroke="#111827" stroke-width="2"/>')
        parts.append(f'<text x="{cx:.1f}" y="{yhi-8:.1f}" text-anchor="middle" font-weight="bold">{fmt.format(v)}</text>')
        parts.append(f'<text x="{cx:.1f}" y="{h-mb+20}" text-anchor="middle">{lab}</text>')
    parts.append(f'<text x="18" y="{h/2}" text-anchor="middle" transform="rotate(-90 18 {h/2})">{ylabel}</text>')
    parts.append("</svg>")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(parts))


def svg_forest(path, title, labels, diffs, los, his, xlabel, fmt="{:.2f}"):
    n = len(labels)
    ml = int(max(210, 16 + max(len(l) for l in labels) * 7.4))
    w, h, mr, mt, mb = 470 + ml, 60 + n * 34, 30, 46, 50
    iw, ih = w - ml - mr, h - mt - mb
    vmin = min(min(los), 0) * 1.1 - 0.05
    vmax = max(max(his), 0) * 1.1 + 0.05
    span = vmax - vmin

    def X(v):
        return ml + (v - vmin) / span * iw

    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
             f'viewBox="0 0 {w} {h}" font-family="sans-serif" font-size="13">',
             f'<rect width="{w}" height="{h}" fill="white"/>',
             f'<text x="{w/2}" y="26" text-anchor="middle" font-size="16" font-weight="bold">{title}</text>']
    x0 = X(0)
    parts.append(f'<line x1="{x0:.1f}" y1="{mt}" x2="{x0:.1f}" y2="{mt+ih}" stroke="#9ca3af" stroke-dasharray="4 3"/>')
    for i, (lab, d, lo, hi) in enumerate(zip(labels, diffs, los, his)):
        y = mt + ih * (i + 0.5) / n
        sig = lo > 0 or hi < 0
        col = "#2563eb" if sig else "#9ca3af"
        parts.append(f'<text x="{ml-10}" y="{y+4:.1f}" text-anchor="end">{lab}</text>')
        parts.append(f'<line x1="{X(lo):.1f}" y1="{y:.1f}" x2="{X(hi):.1f}" y2="{y:.1f}" stroke="{col}" stroke-width="2"/>')
        parts.append(f'<circle cx="{X(d):.1f}" cy="{y:.1f}" r="4.5" fill="{col}"/>')
        parts.append(f'<text x="{X(hi)+8:.1f}" y="{y+4:.1f}">{fmt.format(d)}</text>')
    for i in range(6):
        v = vmin + span * i / 5
        parts.append(f'<text x="{X(v):.1f}" y="{h-mb+20}" text-anchor="middle">{fmt.format(v)}</text>')
    parts.append(f'<text x="{ml+iw/2}" y="{h-8}" text-anchor="middle">{xlabel}</text>')
    parts.append("</svg>")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(parts))


def svg_power(path, title, lifts_pct, powers_conv, powers_spend):
    w, h, ml, mr, mt, mb = 640, 380, 70, 20, 46, 56
    iw, ih = w - ml - mr, h - mt - mb
    xmax = max(lifts_pct)

    def X(v):
        return ml + v / xmax * iw

    def Y(v):
        return mt + ih - v * ih

    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
             f'viewBox="0 0 {w} {h}" font-family="sans-serif" font-size="13">',
             f'<rect width="{w}" height="{h}" fill="white"/>',
             f'<text x="{w/2}" y="26" text-anchor="middle" font-size="16" font-weight="bold">{title}</text>']
    for i in range(6):
        v = i / 5
        parts.append(f'<line x1="{ml}" y1="{Y(v):.1f}" x2="{ml+iw}" y2="{Y(v):.1f}" stroke="#e5e7eb"/>')
        parts.append(f'<text x="{ml-8}" y="{Y(v)+4:.1f}" text-anchor="end">{v:.1f}</text>')
    parts.append(f'<line x1="{ml}" y1="{Y(0.8):.1f}" x2="{ml+iw}" y2="{Y(0.8):.1f}" stroke="#dc2626" stroke-dasharray="5 3"/>')
    parts.append(f'<text x="{ml+iw-4}" y="{Y(0.8)-6:.1f}" text-anchor="end" fill="#dc2626">80% power</text>')
    for series, col, lab in [(powers_conv, "#2563eb", "Conversion"), (powers_spend, "#059669", "Spend")]:
        pts = " ".join(f"{X(x):.1f},{Y(y):.1f}" for x, y in zip(lifts_pct, series))
        parts.append(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="2.5"/>')
        for x, y in zip(lifts_pct, series):
            parts.append(f'<circle cx="{X(x):.1f}" cy="{Y(y):.1f}" r="3.5" fill="{col}"/>')
    parts.append(f'<line x1="{ml+12}" y1="{mt+8}" x2="{ml+34}" y2="{mt+8}" stroke="#2563eb" stroke-width="2.5"/>')
    parts.append(f'<text x="{ml+40}" y="{mt+12}">Conversion</text>')
    parts.append(f'<line x1="{ml+12}" y1="{mt+28}" x2="{ml+34}" y2="{mt+28}" stroke="#059669" stroke-width="2.5"/>')
    parts.append(f'<text x="{ml+40}" y="{mt+32}">Spend per customer</text>')
    for x in lifts_pct:
        parts.append(f'<text x="{X(x):.1f}" y="{h-mb+20}" text-anchor="middle">{x:.0f}%</text>')
    parts.append(f'<text x="{ml+iw/2}" y="{h-10}" text-anchor="middle">True relative lift vs control</text>')
    parts.append(f'<text x="18" y="{h/2}" text-anchor="middle" transform="rotate(-90 18 {h/2})">Statistical power</text>')
    parts.append("</svg>")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(parts))


# ----------------------------------------------------------------------------- main analysis
def main():
    path = sys.argv[1] if len(sys.argv) > 1 else None
    df, fileinfo = load_data(path)
    os.makedirs(os.path.join(HERE, "data"), exist_ok=True)
    os.makedirs(os.path.join(HERE, "charts"), exist_ok=True)

    out = {}
    out["source"] = {
        "name": "Hillstrom MineThatData E-Mail Analytics and Data Mining Challenge (2008)",
        "blog_url": BLOG_URL, "data_url": DATA_URL,
        "license_note": ("Published publicly by Kevin Hillstrom for analysis; the challenge post "
                         "encourages participants to write papers and share findings. No formal "
                         "license is stated on the source page, so the raw file is downloaded "
                         "from the primary source instead of being redistributed here."),
        "file": fileinfo,
    }
    out["dataset"] = {
        "rows": int(len(df)), "cols": list(df.columns),
        "missing_total": int(df.isna().sum().sum()),
        "missing_by_col": {c: int(v) for c, v in df.isna().sum().items()},
        "exact_duplicate_rows": int(df.duplicated().sum()),
        "segments": {k: int(v) for k, v in df["segment"].value_counts().sort_index().items()},
        "zip_values": sorted(df["zip_code"].dropna().unique().tolist()),
        "channel_values": sorted(df["channel"].dropna().unique().tolist()),
        "history_segment_values": sorted(df["history_segment"].dropna().unique().tolist()),
        "spend_zero_share": float((df["spend"] == 0).mean()),
        "spend_gt0_equals_conversion": bool(((df["spend"] > 0).astype(int) == df["conversion"]).all()),
        "spend_max": float(df["spend"].max()),
        "visit_ge_conversion_violations": int(((df["conversion"] == 1) & (df["visit"] == 0)).sum()),
    }

    groups = {"Mens E-Mail": df[df.segment == "Mens E-Mail"],
              "Womens E-Mail": df[df.segment == "Womens E-Mail"],
              "No E-Mail": df[df.segment == "No E-Mail"]}
    pooled = df[df.segment != "No E-Mail"]
    ctrl = groups["No E-Mail"]

    # --- randomization balance
    bal = {}
    for col in ["recency", "history"]:
        means = {g: float(d[col].mean()) for g, d in groups.items()}
        f, p = stats.f_oneway(*[d[col] for d in groups.values()])
        bal[col] = {"means": means, "anova_F": float(f), "anova_p": float(p),
                    "smd_mens_vs_ctrl": smd_numeric(groups["Mens E-Mail"][col], ctrl[col]),
                    "smd_womens_vs_ctrl": smd_numeric(groups["Womens E-Mail"][col], ctrl[col])}
    for col in ["newbie", "mens", "womens"]:
        props = {g: float(d[col].mean()) for g, d in groups.items()}
        tab = pd.crosstab(df["segment"], df[col])
        chi2, p, dof, _ = stats.chi2_contingency(tab)
        bal[col] = {"props": props, "chi2": float(chi2), "chi2_p": float(p),
                    "smd_mens_vs_ctrl": smd_binary(props["Mens E-Mail"], props["No E-Mail"]),
                    "smd_womens_vs_ctrl": smd_binary(props["Womens E-Mail"], props["No E-Mail"])}
    for col in ["history_segment", "zip_code", "channel"]:
        tab = pd.crosstab(df["segment"], df[col], normalize="index") * 100
        chi2, p, dof, _ = stats.chi2_contingency(pd.crosstab(df["segment"], df[col]))
        bal[col] = {"pct_by_group": {g: {k: float(v) for k, v in row.items()}
                                     for g, row in tab.iterrows()},
                    "chi2": float(chi2), "chi2_p": float(p)}
    out["balance"] = bal

    # --- outcomes by group
    def group_stats(d):
        buyers = d[d.conversion == 1]
        return {"n": int(len(d)),
                "visit_rate": float(d.visit.mean()),
                "conversion_rate": float(d.conversion.mean()),
                "spend_mean": float(d.spend.mean()),
                "spend_sd": float(d.spend.std(ddof=1)),
                "spend_total": float(d.spend.sum()),
                "buyers": int(len(buyers)),
                "spend_mean_buyers": float(buyers.spend.mean()) if len(buyers) else None}

    out["groups"] = {g: group_stats(d) for g, d in groups.items()}
    out["groups"]["Pooled E-Mail"] = group_stats(pooled)

    # --- main effects
    def effects(treat, name):
        e = {}
        for metric in ["conversion", "visit"]:
            e[metric] = z_test_props(int(treat[metric].sum()), len(treat),
                                     int(ctrl[metric].sum()), len(ctrl))
        e["spend"] = mean_effect(treat.spend, ctrl.spend)
        tb, cb = treat[treat.conversion == 1].spend, ctrl[ctrl.conversion == 1].spend
        e["spend_buyers_only"] = mean_effect(tb, cb)
        e["spend_buyers_only"]["n_treat"] = int(len(tb))
        e["spend_buyers_only"]["n_ctrl"] = int(len(cb))
        e["prob_buy"] = z_test_props(int((treat.spend > 0).sum()), len(treat),
                                     int((ctrl.spend > 0).sum()), len(ctrl))
        # economics
        d = e["spend"]["diff"]
        lo, hi = e["spend"]["boot_ci_lo"], e["spend"]["boot_ci_hi"]
        e["economics"] = {
            "incremental_per_1000_emails": d * 1000,
            "incremental_per_1000_ci": [lo * 1000, hi * 1000],
            "incremental_total_campaign": d * len(treat),
            "incremental_total_ci": [lo * len(treat), hi * len(treat)],
            "emails_sent": int(len(treat)),
            "breakeven_cost_per_email": d,
            "breakeven_conservative_lower_ci": lo,
        }
        return e

    out["effects"] = {"Mens vs Control": effects(groups["Mens E-Mail"], "Mens"),
                      "Womens vs Control": effects(groups["Womens E-Mail"], "Womens"),
                      "Pooled E-Mail vs Control": effects(pooled, "Pooled")}
    # Mens vs Womens head-to-head
    mh = {}
    for metric in ["conversion", "visit"]:
        mh[metric] = z_test_props(int(groups["Mens E-Mail"][metric].sum()), len(groups["Mens E-Mail"]),
                                  int(groups["Womens E-Mail"][metric].sum()), len(groups["Womens E-Mail"]))
    mh["spend"] = mean_effect(groups["Mens E-Mail"].spend, groups["Womens E-Mail"].spend)
    out["effects"]["Mens vs Womens"] = mh

    # --- power / MDE (pooled email vs control and per campaign)
    def power_block(treat):
        p0 = float(ctrl.conversion.mean())
        n1, n2 = len(treat), len(ctrl)
        mde = mde_prop(p0, n1, n2)
        sd_pool = math.sqrt(((n1 - 1) * treat.spend.var(ddof=1) + (n2 - 1) * ctrl.spend.var(ddof=1)) / (n1 + n2 - 2))
        za, zb = stats.norm.ppf(1 - ALPHA / 2), stats.norm.ppf(0.80)
        mde_spend = (za + zb) * sd_pool * math.sqrt(1 / n1 + 1 / n2)
        lifts = [0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.40, 0.50]
        pc = [power_prop(p0, p0 * L, n1, n2) for L in lifts]
        base_spend = float(ctrl.spend.mean())
        ps = []
        for L in lifts:
            delta = base_spend * L
            se = sd_pool * math.sqrt(1 / n1 + 1 / n2)
            ps.append(float(stats.norm.cdf(delta / se - za)))
        obs_conv = float(treat.conversion.mean() - p0)
        obs_spend = float(treat.spend.mean() - base_spend)
        se_s = sd_pool * math.sqrt(1 / n1 + 1 / n2)
        return {"baseline_conversion": p0, "n_treat": n1, "n_ctrl": n2,
                "mde_conversion_abs": mde, "mde_conversion_rel": mde / p0,
                "mde_spend_abs": float(mde_spend), "mde_spend_rel": float(mde_spend / base_spend),
                "spend_sd_pooled": float(sd_pool), "baseline_spend": base_spend,
                "power_at_observed_conversion": power_prop(p0, obs_conv, n1, n2) if obs_conv > 0 else None,
                "power_at_observed_spend": float(stats.norm.cdf(obs_spend / se_s - za)) if obs_spend > 0 else None,
                "curve_lifts_pct": [L * 100 for L in lifts],
                "curve_power_conversion": pc, "curve_power_spend": ps}

    out["power"] = {"Mens vs Control": power_block(groups["Mens E-Mail"]),
                    "Womens vs Control": power_block(groups["Womens E-Mail"]),
                    "Pooled E-Mail vs Control": power_block(pooled)}

    # --- segments (pooled email vs control), plus affinity x campaign
    def seg_effects(sub_treat, sub_ctrl):
        if len(sub_treat) < 30 or len(sub_ctrl) < 30:
            return None
        conv = z_test_props(int(sub_treat.conversion.sum()), len(sub_treat),
                            int(sub_ctrl.conversion.sum()), len(sub_ctrl))
        spend = mean_effect(sub_treat.spend, sub_ctrl.spend)
        return {"n_treat": int(len(sub_treat)), "n_ctrl": int(len(sub_ctrl)),
                "conv_diff": conv["diff"], "conv_ci": [conv["ci_lo"], conv["ci_hi"]], "conv_p": conv["p"],
                "spend_diff": spend["diff"], "spend_ci": [spend["boot_ci_lo"], spend["boot_ci_hi"]],
                "spend_p": spend["p"], "ctrl_spend_mean": float(sub_ctrl.spend.mean()),
                "ctrl_conv_rate": float(sub_ctrl.conversion.mean())}

    segs = {}
    for col in ["history_segment", "channel", "newbie"]:
        segs[col] = {}
        for val in sorted(df[col].dropna().unique().tolist(), key=str):
            r = seg_effects(pooled[pooled[col] == val], ctrl[ctrl[col] == val])
            if r:
                segs[col][str(val)] = r

    def affinity(d):
        return np.where((d.mens == 1) & (d.womens == 1), "Both Mens+Womens",
                np.where(d.mens == 1, "Mens only",
                np.where(d.womens == 1, "Womens only", "Neither")))

    df["affinity"] = affinity(df)
    pooled2 = df[df.segment != "No E-Mail"]
    ctrl2 = df[df.segment == "No E-Mail"]
    segs["affinity_pooled"] = {}
    for val in ["Mens only", "Womens only", "Both Mens+Womens", "Neither"]:
        r = seg_effects(pooled2[pooled2.affinity == val], ctrl2[ctrl2.affinity == val])
        if r:
            segs["affinity_pooled"][val] = r
    # matched campaign vs control within affinity
    segs["affinity_matched"] = {}
    mens_df = df[df.segment == "Mens E-Mail"]
    womens_df = df[df.segment == "Womens E-Mail"]
    for val, tdf in [("Mens only", mens_df), ("Both Mens+Womens", mens_df)]:
        r = seg_effects(tdf[tdf.affinity == val], ctrl2[ctrl2.affinity == val])
        if r:
            segs["affinity_matched"][f"Mens E-Mail | {val}"] = r
    for val, tdf in [("Womens only", womens_df), ("Both Mens+Womens", womens_df)]:
        r = seg_effects(tdf[tdf.affinity == val], ctrl2[ctrl2.affinity == val])
        if r:
            segs["affinity_matched"][f"Womens E-Mail | {val}"] = r
    # mismatched (mens email to womens-only etc.) for completeness
    segs["affinity_mismatched"] = {}
    r = seg_effects(mens_df[mens_df.affinity == "Womens only"], ctrl2[ctrl2.affinity == "Womens only"])
    if r:
        segs["affinity_mismatched"]["Mens E-Mail | Womens only"] = r
    r = seg_effects(womens_df[womens_df.affinity == "Mens only"], ctrl2[ctrl2.affinity == "Mens only"])
    if r:
        segs["affinity_mismatched"]["Womens E-Mail | Mens only"] = r

    n_tests = sum(len(v) for v in segs.values()) * 2  # spend + conversion per cell
    out["segments"] = segs
    out["multiple_comparisons"] = {"segment_tests_count": int(n_tests),
                                   "bonferroni_alpha": ALPHA / n_tests}

    # --- aggregate tables
    agg = []
    for g, d in list(groups.items()) + [("Pooled E-Mail", pooled)]:
        s = group_stats(d)
        agg.append({"group": g, **s})
    pd.DataFrame(agg).to_csv(os.path.join(HERE, "data", "group_summary.csv"), index=False)

    eff_rows = []
    for name, e in out["effects"].items():
        eff_rows.append({"comparison": name,
                         "conversion_diff_pp": e["conversion"]["diff"] * 100,
                         "conversion_p": e["conversion"]["p"],
                         "visit_diff_pp": e["visit"]["diff"] * 100,
                         "visit_p": e["visit"]["p"],
                         "spend_diff_usd": e["spend"]["diff"],
                         "spend_ci_lo": e["spend"]["boot_ci_lo"],
                         "spend_ci_hi": e["spend"]["boot_ci_hi"],
                         "spend_p_welch": e["spend"]["p"]})
    pd.DataFrame(eff_rows).to_csv(os.path.join(HERE, "data", "effects_summary.csv"), index=False)

    seg_rows = []
    for block, cells in segs.items():
        for label, r in cells.items():
            seg_rows.append({"block": block, "segment": label, **r,
                             "spend_ci_lo": r["spend_ci"][0], "spend_ci_hi": r["spend_ci"][1],
                             "conv_ci_lo": r["conv_ci"][0], "conv_ci_hi": r["conv_ci"][1]})
            seg_rows[-1].pop("spend_ci")
            seg_rows[-1].pop("conv_ci")
    pd.DataFrame(seg_rows).to_csv(os.path.join(HERE, "data", "segment_effects.csv"), index=False)

    # --- charts
    gnames = ["No E-Mail", "Mens E-Mail", "Womens E-Mail"]
    for metric, fname, title, ylab, scale, fmt in [
            ("conversion_rate", "conversion_by_group.svg", "Conversion rate by group (95% CI)", "Conversion rate", 100, "{:.2f}%"),
            ("spend_mean", "spend_by_group.svg", "Spend per customer by group (95% CI)", "USD per customer", 1, "${:.2f}")]:
        vals, los, his = [], [], []
        for g in gnames:
            d = groups[g]
            if metric == "conversion_rate":
                p = d.conversion.mean()
                se = math.sqrt(p * (1 - p) / len(d))
                vals.append(p * scale)
                los.append((p - 1.96 * se) * scale)
                his.append((p + 1.96 * se) * scale)
            else:
                m = d.spend.mean()
                lo, hi = boot_diff_mean(d.spend, np.zeros(2))  # placeholder replaced below
                rng = np.random.default_rng(RNG_SEED)
                arr = d.spend.to_numpy(dtype=float)
                boots = []
                done = 0
                while done < N_BOOT:
                    k = min(500, N_BOOT - done)
                    idx = rng.integers(0, len(arr), size=(k, len(arr)))
                    boots.append(arr[idx].mean(axis=1))
                    done += k
                boots = np.concatenate(boots)
                vals.append(m)
                los.append(float(np.percentile(boots, 2.5)))
                his.append(float(np.percentile(boots, 97.5)))
        svg_bars(os.path.join(HERE, "charts", fname), title,
                 ["Control", "Mens E-Mail", "Womens E-Mail"], vals, los, his, ylab, fmt=fmt)

    # effect forest: spend diffs main comparisons
    labels, diffs, los, his = [], [], [], []
    for name in ["Mens vs Control", "Womens vs Control", "Pooled E-Mail vs Control", "Mens vs Womens"]:
        e = out["effects"][name]["spend"]
        labels.append(name)
        diffs.append(e["diff"])
        los.append(e["boot_ci_lo"])
        his.append(e["boot_ci_hi"])
    svg_forest(os.path.join(HERE, "charts", "spend_effects.svg"),
               "Incremental spend per customer (95% CI)", labels, diffs, los, his,
               "USD per customer vs comparison group", fmt="{:.2f}")

    # segment forest (history segment, pooled)
    labels, diffs, los, his = [], [], [], []
    for label, r in segs["history_segment"].items():
        labels.append(label)
        diffs.append(r["spend_diff"])
        los.append(r["spend_ci"][0])
        his.append(r["spend_ci"][1])
    svg_forest(os.path.join(HERE, "charts", "segment_history_spend.svg"),
               "Email effect on spend by past-spend segment (95% CI)", labels, diffs, los, his,
               "USD per customer, pooled email vs control", fmt="{:.2f}")

    # affinity forest
    labels, diffs, los, his = [], [], [], []
    for block in ["affinity_matched", "affinity_mismatched"]:
        for label, r in segs[block].items():
            labels.append(label)
            diffs.append(r["spend_diff"])
            los.append(r["spend_ci"][0])
            his.append(r["spend_ci"][1])
    svg_forest(os.path.join(HERE, "charts", "segment_affinity_spend.svg"),
               "Campaign effect by product affinity (95% CI)", labels, diffs, los, his,
               "USD per customer vs control in same affinity group", fmt="{:.2f}")

    pw = out["power"]["Pooled E-Mail vs Control"]
    svg_power(os.path.join(HERE, "charts", "power_curve.svg"),
              "Power by true effect size (pooled email vs control)",
              pw["curve_lifts_pct"], pw["curve_power_conversion"], pw["curve_power_spend"])

    # economics chart
    labels, vals, los, his = [], [], [], []
    for name in ["Mens vs Control", "Womens vs Control", "Pooled E-Mail vs Control"]:
        ec = out["effects"][name]["economics"]
        labels.append(name.replace(" vs Control", ""))
        vals.append(ec["incremental_per_1000_emails"])
        los.append(ec["incremental_per_1000_ci"][0])
        his.append(ec["incremental_per_1000_ci"][1])
    svg_bars(os.path.join(HERE, "charts", "economics_per_1000.svg"),
             "Incremental revenue per 1,000 emails (95% CI)", labels, vals, los, his,
             "USD per 1,000 emails", fmt="${:.0f}", color="#059669")

    out = clean(out)
    with open(os.path.join(HERE, "data", "stats.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=2, ensure_ascii=False)
    print("Wrote data/stats.json and charts/")
    print(json.dumps({"groups": out["groups"]}, indent=2))


if __name__ == "__main__":
    main()
