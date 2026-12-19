"""Generate vector supplementary figures S1-S4 directly from data/*.zip.

Usage (from the supplementary directory root):
    python -B -X utf8 figures/make_supp_figures.py

Requires: numpy, matplotlib (optional for verify.py, which uses NumPy only).
All plotted values are computed directly from data/Evidence.zip and
data/I3F_controls.zip, except Fig. S1(b), which plots the residual-gap split
asserted in code/verify_nominations.py (lines 562-563; sums +247/+377 match
Level-1 joint19/by_mask.csv).
"""
from __future__ import annotations

import csv
import gzip
import io
import json
import math
from pathlib import Path
from statistics import median, quantiles
from zipfile import ZipFile

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
EV_ZIP = ROOT / "data" / "Evidence.zip"
CT_ZIP = ROOT / "data" / "I3F_controls.zip"
OUT_DIR = ROOT / "figures"

# Editorial palette matching main paper Figures 1-6
INK = "#1E293B"
ROYAL = "#0F5C99"
TEAL = "#0D7A5F"
TEAL_LIGHT = "#5AB09A"
RUST = "#C85219"
GOLD = "#B7791F"
SLATE = "#64748B"
SLATE_FILL = "#CBD5E1"
GRID = "#E2E8F0"
SOFT_BG = "#F8FAFC"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 8.0,
    "axes.edgecolor": "#94A3B8",
    "axes.linewidth": 0.75,
    "axes.labelcolor": INK,
    "xtick.color": "#475569",
    "ytick.color": "#475569",
    "text.color": INK,
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
    "svg.fonttype": "none",
})


def style_ax(ax: plt.Axes, grid_axis: str = "y") -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis=grid_axis, color=GRID, linewidth=0.65, zorder=0)
    ax.set_axisbelow(True)


def add_header_bar(fig: plt.Figure, x0: float, x1: float, y: float, label: str, color: str) -> None:
    fig.text(x0, y + 0.025, label, fontsize=9.1, fontweight="bold", color=INK, ha="left", va="bottom")
    line = plt.Line2D([x0, x1], [y, y], transform=fig.transFigure, color=color, linewidth=1.8, clip_on=False)
    fig.add_artist(line)


def read_csv_zip(zf: ZipFile, member: str) -> list[dict[str, str]]:
    with zf.open(member) as fp:
        return list(csv.DictReader(io.TextIOWrapper(fp, encoding="utf-8-sig")))


def load_timing_stats(ct_zip: Path) -> tuple[dict, dict, float]:
    """Match verify_timing.py: samples = [shared_ns, separate_ns], counts = [shared, separate, fallback]."""
    with ZipFile(ct_zip) as z:
        rows = json.loads(gzip.decompress(z.read("timing.json.gz")))
    items = []
    for key, _step, _chosen, counts, samples in rows:
        sh_scans, sep_scans, _fb = counts
        sh_ms = median(samples[0]) / 1e6
        sep_ms = median(samples[1]) / 1e6
        items.append({"city": key[0], "sep_scans": int(sep_scans), "sh_scans": int(sh_scans),
                      "sep_ms": sep_ms, "sh_ms": sh_ms})
    q1, q2, q3 = quantiles([it["sep_scans"] for it in items], n=4, method="inclusive")
    buckets = {
        "Q1": [it for it in items if it["sep_scans"] <= q1],
        "Q2": [it for it in items if q1 < it["sep_scans"] <= q2],
        "Q3": [it for it in items if q2 < it["sep_scans"] < q3],
        "Q4": [it for it in items if it["sep_scans"] >= q3],
    }
    qstats = {}
    for k, grp in buckets.items():
        ratios = [it["sep_ms"] / it["sh_ms"] for it in grp]
        sum_ratio = sum(it["sep_ms"] for it in grp) / sum(it["sh_ms"] for it in grp)
        qstats[k] = (len(grp), median(ratios), sum_ratio)
    total_saved = sum(it["sep_ms"] - it["sh_ms"] for it in items)
    q4_saved = sum(it["sep_ms"] - it["sh_ms"] for it in buckets["Q4"])
    q4_share = 100.0 * q4_saved / total_saved

    p95 = {}
    for label, cond in [
        ("El Paso\nCo.", lambda it: it["city"] == "ElPasoCounty"),
        ("Chester-\nfield", lambda it: it["city"] == "Chesterfield"),
        ("Baytown", lambda it: it["city"] == "Baytown"),
        ("All\n(1,728)", lambda it: True),
    ]:
        grp = [it for it in items if cond(it)]
        p95[label] = (
            float(np.percentile([it["sep_ms"] for it in grp], 95)),
            float(np.percentile([it["sh_ms"] for it in grp], 95)),
        )
    return qstats, p95, q4_share


def load_by_mask_proofs(ev_zip: Path) -> dict[tuple[str, int, str, str], int]:
    with ZipFile(ev_zip) as z:
        rows = read_csv_zip(z, "joint19/by_mask.csv")
    return {(r["panel"], int(r["shared"]), r["mask"], r["arm"]): int(r["proofs"]) for r in rows}


def make_fig_s1(ev_zip: Path, ct_zip: Path) -> None:
    qstats, p95, q4_share = load_timing_stats(ct_zip)
    bm = load_by_mask_proofs(ev_zip)
    masks = ("random", "connected", "band", "mix")

    def panel_sum(panel: str, arm: str) -> int:
        return sum(bm[(panel, 1, m, arm)] for m in masks)

    def bench_vals(panel: str) -> list[int]:
        a2f, i2f, a3f, i3f = (panel_sum(panel, a) for a in ("A2F", "I2F", "A3F", "I3F"))
        best_pm = sum(max(bm[(panel, 1, m, "I2F")], bm[(panel, 1, m, "A3F")]) for m in masks)
        return [i3f - max(i2f, a3f), i3f - i2f - a3f + a2f, i3f - best_pm]

    with ZipFile(ev_zip) as z:
        full = json.loads(gzip.decompress(z.read("joint19/full19.gz")))
        ind = json.loads(gzip.decompress(z.read("joint19/independent_paths.json.gz")))
    ind_map = {tuple(k): len(v["1"]["I3_d0"][1]) for k, v, *_ in ind}
    oracle_diff = {"Main": 0, "BF": 0}
    for k, arms in full:
        p = "BF" if k[0] == "BakersfieldCA" else "Main"
        oracle_diff[p] += ind_map[tuple(k)] - max(len(arms["I2F"][1]), len(arms["A3F"][1]))

    main_vals = bench_vals("Main") + [oracle_diff["Main"]]
    bf_vals = bench_vals("BF") + [oracle_diff["BF"]]

    fig = plt.figure(figsize=(10.2, 3.05))
    ax1 = fig.add_axes([0.055, 0.24, 0.255, 0.57])
    ax2 = fig.add_axes([0.380, 0.24, 0.255, 0.57])
    ax3 = fig.add_axes([0.708, 0.24, 0.270, 0.57])

    add_header_bar(fig, 0.015, 0.318, 0.90, "(a) Speedup by unshared scan quartile", TEAL)
    add_header_bar(fig, 0.345, 0.642, 0.90, "(b) P95 selector latency (ms)", ROYAL)
    add_header_bar(fig, 0.668, 0.985, 0.90, "(c) I3F vs. single-extension benchmarks", RUST)

    # Panel (a)
    style_ax(ax1)
    q_labels = [f"\u226496\n(n={qstats['Q1'][0]})", f"97\u2013180\n(n={qstats['Q2'][0]})",
                f"181\u2013404\n(n={qstats['Q3'][0]})", f"\u2265405\n(n={qstats['Q4'][0]})"]
    x, w = np.arange(4), 0.35
    meds = [qstats[k][1] for k in ("Q1", "Q2", "Q3", "Q4")]
    tots = [qstats[k][2] for k in ("Q1", "Q2", "Q3", "Q4")]
    ax1.axhline(1.0, color=INK, linestyle="--", linewidth=0.95, zorder=1)
    b1 = ax1.bar(x - w / 2, meds, w, color=TEAL, edgecolor=INK, linewidth=0.45, label="Median ratio", zorder=3)
    b2 = ax1.bar(x + w / 2, tots, w, color=TEAL_LIGHT, edgecolor=TEAL, linewidth=0.55, label="Total ratio", zorder=3)
    for bar, v in zip(b1, meds):
        ax1.text(bar.get_x() + bar.get_width() / 2 - 0.015, v + 0.06, f"{v:.2f}\u00d7",
                 ha="center", va="bottom", fontsize=5.85, fontweight="bold", color=TEAL)
    for bar, v in zip(b2, tots):
        ax1.text(bar.get_x() + bar.get_width() / 2 + 0.015, v + 0.06, f"{v:.2f}\u00d7",
                 ha="center", va="bottom", fontsize=5.85, color=INK)
    ax1.set_xticks(x)
    ax1.set_xticklabels(q_labels, fontsize=7.2)
    ax1.set_ylim(0, 3.68)
    ax1.set_yticks([0, 1, 2, 3])
    ax1.set_ylabel("Separate / Shared")
    ax1.legend(loc="upper left", frameon=False, fontsize=6.8, handlelength=1.1, handletextpad=0.4)
    ax1.text(3.42, 3.30, f"Q4: {q4_share:.1f}% of net savings",
             ha="right", va="center", fontsize=6.3, fontweight="bold", color=INK,
             bbox=dict(boxstyle="round,pad=0.25", facecolor=SOFT_BG, edgecolor=TEAL, linewidth=0.7))

    # Panel (b)
    style_ax(ax2)
    labels2 = list(p95.keys())
    sep2 = [p95[k][0] for k in labels2]
    sh2 = [p95[k][1] for k in labels2]
    b1 = ax2.bar(x - w / 2, sep2, w, color=SLATE_FILL, edgecolor=SLATE, linewidth=0.55, label="Separate", zorder=3)
    b2 = ax2.bar(x + w / 2, sh2, w, color=ROYAL, edgecolor=INK, linewidth=0.45, label="Shared", zorder=3)
    for i, (bar, v) in enumerate(zip(b1, sep2)):
        ax2.text(bar.get_x() + bar.get_width() / 2, v + 0.25, f"{v:.3f}" if i == 3 else f"{v:.2f}",
                 ha="center", va="bottom", fontsize=6.3, color=SLATE)
    for i, (bar, v) in enumerate(zip(b2, sh2)):
        ax2.text(bar.get_x() + bar.get_width() / 2, v + 0.25, f"{v:.3f}" if i == 3 else f"{v:.2f}",
                 ha="center", va="bottom", fontsize=6.3, fontweight="bold", color=ROYAL)
    ax2.set_xticks(x)
    ax2.set_xticklabels(labels2, fontsize=7.2)
    ax2.set_ylim(0, 13.0)
    ax2.set_yticks([0, 3, 6, 9, 12])
    ax2.set_ylabel("P95 latency (ms)")
    ax2.legend(loc="upper left", frameon=False, fontsize=6.8, handlelength=1.1, handletextpad=0.4)

    # Panel (c)
    style_ax(ax3)
    ax3.axhline(0, color=INK, linewidth=0.9, zorder=2)
    ax3.axvline(2.5, color="#94A3B8", linestyle=":", linewidth=1.0, zorder=1)
    b1 = ax3.bar(x - w / 2, main_vals, w, color=ROYAL, edgecolor=INK, linewidth=0.45, label="Main (7,144)", zorder=3)
    b2 = ax3.bar(x + w / 2, bf_vals, w, color=RUST, edgecolor=INK, linewidth=0.45, label="Bakersfield (5,760)", zorder=3)
    for bars, col in ((b1, ROYAL), (b2, RUST)):
        for bar, v in zip(bars, main_vals if col == ROYAL else bf_vals):
            ax3.text(bar.get_x() + bar.get_width() / 2, v + (28 if v >= 0 else -30),
                     f"+{v}" if v > 0 else f"\u2212{abs(v)}",
                     ha="center", va="bottom" if v >= 0 else "top", fontsize=6.4, fontweight="bold", color=col)
    ax3.set_xticks(x)
    ax3.set_xticklabels(["vs. best\npooled", "Inter-\naction", "vs. best\nper mask", "vs. map\noracle*"], fontsize=7.0)
    ax3.set_ylim(-850, 820)
    ax3.set_yticks([-600, -300, 0, 300, 600])
    ax3.set_ylabel("Net proofs (shared = 1)")
    ax3.legend(loc="upper right", frameon=False, fontsize=6.7, handlelength=1.1, handletextpad=0.4)

    fig.text(0.5, 0.03,
             "*Per-map hindsight oracle selects max(I2F, A3F) separately per map after observing all 12 replies; "
             "neither trajectory is selectable online.",
             ha="center", va="bottom", fontsize=6.5, style="italic", color=SLATE)
    fig.savefig(OUT_DIR / "fig_s2_scaling_bounds.pdf", format="pdf")
    fig.savefig(OUT_DIR / "fig_s2_scaling_bounds.png", dpi=200)
    plt.close(fig)


def make_fig_s2(ev_zip: Path, ct_zip: Path) -> None:
    with ZipFile(ct_zip) as z:
        fb = json.loads(gzip.decompress(z.read("feedback.json.gz")))
    with ZipFile(ev_zip) as z:
        ind = json.loads(gzip.decompress(z.read("joint19/independent_paths.json.gz")))
        main_maps = json.loads(gzip.decompress(z.read("own/scores.gz")))
        def sj_vals(member: str) -> list[int]:
            d = {r["list"]: int(r["uniform"]) for r in read_csv_zip(z, member)
                 if r["city"] == "sanjose" and r["left"] == "X" and r["right"] == "T"}
            return [d["original"], d["projected"], d["replan"]]
        sj_a = sj_vals("trackB25/new_reversal.csv")
        sj_b = sj_vals("trackB25/rep_reversal.csv")
        assert sj_a == [33, 39, 66] and sj_b == [-24, -2, 59], (sj_a, sj_b)

    ind_map = {tuple(k): v["6"]["I3_d0"][:2] for k, v, *_ in ind}
    totals: dict[tuple[str, int], dict[str, int]] = {}
    subset = {"Main": {"once": 0, "blind": 0, "adaptive": 0, "n": 0},
              "BF": {"once": 0, "blind": 0, "adaptive": 0, "n": 0}}
    for row in fb:
        k = tuple(row["key"])
        panel = "BF" if k[0] == "BakersfieldCA" else "Main"
        for sh in (1, 6):
            t = totals.setdefault((panel, sh), {"once": 0, "blind": 0, "adaptive": 0, "maps": 0})
            t["maps"] += 1
            for arm in ("once", "blind", "adaptive"):
                t[arm] += len(row[str(sh)][arm][1])
        trace, items = ind_map[k]
        hits = [step for step, code in enumerate(trace, 1) if code % 2]
        paired = set()
        for req, masks in items:
            supports = [{step for i, step in enumerate(hits) if m & (1 << i)} for m in masks]
            avail = [s for s in supports if max(s) <= 8]
            if avail and all({7, 8} <= s for s in avail):
                paired.add(req)
        subset[panel]["n"] += len(paired)
        for arm in ("once", "blind", "adaptive"):
            subset[panel][arm] += len(set(row["6"][arm][1]) & paired)

    # Exact Main X-T across Own / Rescore / Replan (matches code/verify_regions.py lines 160-165)
    main_xt = [0, 0, 0]
    for row in main_maps:
        pending = set(range(len(row["labels"])))
        matched = set(row["idx"])
        outcomes = row["proofs"]
        for i, (plan, targets) in enumerate((("O6", pending), ("O6", matched), ("C6", matched))):
            main_xt[i] += len(targets.intersection(outcomes[plan + "X"]))
            main_xt[i] -= len(targets.intersection(outcomes[plan + "T"]))
    assert main_xt == [1073, 311, 478]

    fig = plt.figure(figsize=(10.2, 3.15))
    ax1 = fig.add_axes([0.058, 0.23, 0.285, 0.58])
    ax2 = fig.add_axes([0.415, 0.23, 0.220, 0.58])
    ax3 = fig.add_axes([0.708, 0.23, 0.270, 0.58])

    add_header_bar(fig, 0.015, 0.355, 0.90, "(a) I3F feedback arms (proofs per 100 maps)", ROYAL)
    add_header_bar(fig, 0.375, 0.648, 0.90, "(b) Both-hits-by-8 subset (% proved)", RUST)
    add_header_bar(fig, 0.668, 0.985, 0.90, "(c) X \u2212 T across list rules (6 shared)", TEAL)

    arms_spec = [("blind", "Blind", SLATE_FILL, SLATE),
                 ("once", "Once", TEAL_LIGHT, TEAL),
                 ("adaptive", "Adaptive", ROYAL, INK)]

    # Panel (a)
    style_ax(ax1)
    groups = [("Main\nsh=1", ("Main", 1)), ("BF\nsh=1", ("BF", 1)),
              ("Main\nsh=6", ("Main", 6)), ("BF\nsh=6", ("BF", 6))]
    x, w = np.arange(4), 0.25
    for idx, (arm, lbl, fc, ec) in enumerate(arms_spec):
        vals = [100.0 * totals[k][arm] / totals[k]["maps"] for _, k in groups]
        ax1.bar(x + (idx - 1) * w, vals, w, color=fc, edgecolor=ec, linewidth=0.5, label=lbl, zorder=3)
        if arm == "adaptive":
            for i, (_, k) in enumerate(groups):
                gain = 100.0 * (totals[k]["adaptive"] - totals[k]["once"]) / totals[k]["maps"]
                ax1.text(x[i] + w, vals[i] + 18, f"+{gain:.0f}",
                         ha="center", va="bottom", fontsize=5.9, fontweight="bold", color=ROYAL)
    ax1.set_xticks(x)
    ax1.set_xticklabels([g[0] for g in groups], fontsize=7.2)
    ax1.set_ylim(0, 1050)
    ax1.set_yticks([0, 200, 400, 600, 800])
    ax1.set_ylabel("Proofs per 100 maps")
    ax1.legend(loc="upper right", ncol=3, frameon=False, fontsize=6.2,
               handlelength=0.95, handletextpad=0.32, columnspacing=0.75)
    ax1.text(0.02, 0.94, "Top labels: Adaptive \u2212 Once", transform=ax1.transAxes,
             fontsize=5.8, color=ROYAL, va="top")

    # Panel (b)
    style_ax(ax2)
    x2 = np.arange(2)
    panels2 = [("Main\n(n=1,473)", "Main"), ("Bakersfield\n(n=883)", "BF")]
    for idx, (arm, lbl, fc, ec) in enumerate(arms_spec):
        pcts = [100.0 * subset[p][arm] / subset[p]["n"] for _, p in panels2]
        bars = ax2.bar(x2 + (idx - 1) * w, pcts, w, color=fc, edgecolor=ec, linewidth=0.5, zorder=3)
        for bar, p_pct, (_, pkey) in zip(bars, pcts, panels2):
            col = RUST if arm == "blind" else (TEAL if arm == "once" else ROYAL)
            ax2.text(bar.get_x() + bar.get_width() / 2, p_pct + 2.4, f"{subset[pkey][arm]}",
                     ha="center", va="bottom", fontsize=6.0, fontweight="bold", color=col)
    ax2.set_xticks(x2)
    ax2.set_xticklabels([p[0] for p in panels2], fontsize=7.2)
    ax2.set_ylim(0, 122)
    ax2.set_yticks([0, 25, 50, 75, 100])
    ax2.set_ylabel("% proved by check 12")
    ax2.text(0.03, 0.95, "Bar labels = proof counts", transform=ax2.transAxes,
             fontsize=5.8, color=SLATE, va="top")

    # Panel (c)
    style_ax(ax3)
    x3 = np.arange(3)
    series3 = [
        ("Main (7,144; 4 masks)", main_xt, 71.44, ROYAL),
        ("San Jos\u00e9 A (530; unif.)", sj_a, 5.30, TEAL),
        ("San Jos\u00e9 B (530; unif.)", sj_b, 5.30, RUST),
    ]
    ax3.axhline(0, color=INK, linewidth=0.9, zorder=2)
    for idx, (lbl, raw, div, col) in enumerate(series3):
        vp_list = [v / div for v in raw]
        bars = ax3.bar(x3 + (idx - 1) * w, vp_list, w, color=col, edgecolor=INK,
                       linewidth=0.45, label=lbl, zorder=3)
        for bar, r_val, vp in zip(bars, raw, vp_list):
            txt = f"+{r_val:,}" if r_val > 0 else f"\u2212{abs(r_val):,}"
            ax3.text(bar.get_x() + bar.get_width() / 2, vp + (0.55 if vp >= 0 else -0.60), txt,
                     ha="center", va="bottom" if vp >= 0 else "top",
                     fontsize=5.6, fontweight="bold", color=col)
    ax3.set_xticks(x3)
    ax3.set_xticklabels(["Own\nlists", "Rescore\n(matched)", "Replan\n(matched)"], fontsize=7.2)
    ax3.set_ylim(-7.5, 23.5)
    ax3.set_yticks([-5, 0, 5, 10, 15])
    ax3.set_ylabel("Net X \u2212 T per 100 maps")
    ax3.legend(loc="upper right", frameon=False, fontsize=5.6, handlelength=0.9, handletextpad=0.32)

    fig.text(0.5, 0.03,
             "Bar values in (c) report raw net proof counts (Main: +1,073 / +311 / +478; "
             "San Jos\u00e9 B turns positive only after replanning: \u221224 / \u22122 / +59).",
             ha="center", va="bottom", fontsize=6.5, style="italic", color=SLATE)
    fig.savefig(OUT_DIR / "fig_s3_feedback_lists.pdf", format="pdf")
    fig.savefig(OUT_DIR / "fig_s3_feedback_lists.png", dpi=200)
    plt.close(fig)


def make_fig_s3(ev_zip: Path) -> None:
    bm = load_by_mask_proofs(ev_zip)
    mask_order = [("random", "Uniform"), ("connected", "Connected"), ("band", "Band"), ("mix", "Mixed")]
    main_pat = [bm[("Main", 1, m, "I3F")] - bm[("Main", 1, m, "I2F")]
                - bm[("Main", 1, m, "A3F")] + bm[("Main", 1, m, "A2F")] for m, _ in mask_order]
    bf_pat = [bm[("BF", 1, m, "I3F")] - bm[("BF", 1, m, "I2F")]
              - bm[("BF", 1, m, "A3F")] + bm[("BF", 1, m, "A2F")] for m, _ in mask_order]

    # Residual-gap split asserted in code/verify_nominations.py lines 562-563 (sums equal L1 totals)
    main_res = [-79, 24, 39, 101, 162]
    bf_res = [-33, -10, 112, 47, 261]
    assert sum(main_res) == sum(main_pat) == 247
    assert sum(bf_res) == sum(bf_pat) == 377

    bs = [6, 8, 12, 20, 40]
    ffix_vals, lb_vals, asym_vals = [], [], []
    for B in bs:
        m = B // 2
        ffix_vals.append(max(0.75 * min(m * r, B - r) / m for r in range(B + 1)))
        p_hit = 1.0 - ((m - 1) / m) ** (m - 1)
        lb_vals.append(p_hit * (m - 1) * 0.75)
        asym_vals.append(0.75 * (1.0 - math.exp(-0.5)) * (m - 1))

    fig = plt.figure(figsize=(10.2, 3.10))
    ax1 = fig.add_axes([0.055, 0.24, 0.265, 0.57])
    ax2 = fig.add_axes([0.382, 0.24, 0.265, 0.57])
    ax3 = fig.add_axes([0.715, 0.24, 0.260, 0.57])

    add_header_bar(fig, 0.015, 0.332, 0.90, "(a) Span \u00d7 Depth interaction by pattern", ROYAL)
    add_header_bar(fig, 0.345, 0.658, 0.90, "(b) Interaction by residual hits (check 1)*", TEAL)
    add_header_bar(fig, 0.672, 0.985, 0.90, "(c) Theorem 2 two-gap tree bounds", RUST)

    # Panel (a)
    style_ax(ax1)
    x, w = np.arange(4), 0.35
    b1 = ax1.bar(x - w / 2, main_pat, w, color=ROYAL, edgecolor=INK, linewidth=0.45, label="Main (+247 total)", zorder=3)
    b2 = ax1.bar(x + w / 2, bf_pat, w, color=RUST, edgecolor=INK, linewidth=0.45, label="BF (+377 total)", zorder=3)
    for bar, v in zip(b1, main_pat):
        ax1.text(bar.get_x() + bar.get_width() / 2, v + 3.0, f"+{v}",
                 ha="center", va="bottom", fontsize=6.1, fontweight="bold", color=ROYAL)
    for bar, v in zip(b2, bf_pat):
        ax1.text(bar.get_x() + bar.get_width() / 2, v + 3.0, f"+{v}",
                 ha="center", va="bottom", fontsize=6.1, fontweight="bold", color=RUST)
    ax1.set_xticks(x)
    ax1.set_xticklabels([lbl for _, lbl in mask_order], fontsize=7.2)
    ax1.set_ylim(0, 168)
    ax1.set_yticks([0, 40, 80, 120, 160])
    ax1.set_ylabel("Interaction proofs (shared = 1)")
    ax1.legend(loc="upper left", frameon=False, fontsize=6.2, handlelength=1.0, handletextpad=0.35)

    # Panel (b)
    style_ax(ax2)
    x2, w2 = np.arange(5), 0.36
    ax2.axhline(0, color=INK, linewidth=0.9, zorder=2)
    b1 = ax2.bar(x2 - w2 / 2, main_res, w2, color=ROYAL, edgecolor=INK, linewidth=0.45, label="Main", zorder=3)
    b2 = ax2.bar(x2 + w2 / 2, bf_res, w2, color=RUST, edgecolor=INK, linewidth=0.45, label="Bakersfield", zorder=3)
    for bars, vals, col in ((b1, main_res, ROYAL), (b2, bf_res, RUST)):
        for bar, v in zip(bars, vals):
            ax2.text(bar.get_x() + bar.get_width() / 2, v + (7 if v >= 0 else -8),
                     f"+{v}" if v > 0 else f"\u2212{abs(v)}",
                     ha="center", va="bottom" if v >= 0 else "top", fontsize=5.6, fontweight="bold", color=col)
    ax2.set_xticks(x2)
    ax2.set_xticklabels(["1\nhit", "2\nhits", "3\nrun", "3\nsep.", "4\u201311\nhits"], fontsize=7.0)
    ax2.set_ylim(-120, 315)
    ax2.set_yticks([-100, 0, 100, 200, 300])
    ax2.set_ylabel("Interaction proofs")
    ax2.legend(loc="upper left", frameon=False, fontsize=6.4, handlelength=1.0, handletextpad=0.35)

    # Panel (c)
    style_ax(ax3)
    ax3.axhline(1.5, color=SLATE, linestyle=":", linewidth=1.0, label="Upper bound 3B/(4m) = 1.50", zorder=1)
    ax3.plot(bs, lb_vals, color=RUST, marker="o", markersize=4.6, linewidth=1.8, label="Adaptive LB (exact p)", zorder=4)
    ax3.plot(bs, asym_vals, color=GOLD, linestyle="--", marker="s", markersize=3.5, linewidth=1.25, label="Asymptotic LB", zorder=3)
    ax3.plot(bs, ffix_vals, color=ROYAL, marker="^", markersize=4.5, linewidth=1.6, label="Exact fixed F_fix", zorder=4)
    idx12 = bs.index(12)
    ax3.annotate(
        f"B=12 (m=6)\nLB {lb_vals[idx12]:.2f} vs. {ffix_vals[idx12]:.2f}\n({lb_vals[idx12]/ffix_vals[idx12]:.2f}\u00d7)",
        xy=(12, lb_vals[idx12]), xytext=(16.8, 5.55),
        fontsize=5.9, fontweight="bold", color=INK,
        bbox=dict(boxstyle="round,pad=0.25", facecolor=SOFT_BG, edgecolor=RUST, linewidth=0.7),
        arrowprops=dict(arrowstyle="->", color=RUST, lw=0.9),
    )
    ax3.text(40, lb_vals[-1] + 0.35, f"{lb_vals[-1]:.2f}", ha="center", va="bottom",
             fontsize=6.1, fontweight="bold", color=RUST)
    ax3.text(40, ffix_vals[-1] - 0.50, f"{ffix_vals[-1]:.2f}", ha="center", va="top",
             fontsize=6.0, color=ROYAL)
    ax3.set_xticks(bs)
    ax3.set_xticklabels([str(b) for b in bs], fontsize=7.2)
    ax3.set_xlim(4, 43.5)
    ax3.set_ylim(0, 10.4)
    ax3.set_yticks([0, 2, 4, 6, 8, 10])
    ax3.set_xlabel("Budget B  (m = B/2 branches)")
    ax3.set_ylabel("Expected verified requests")
    ax3.legend(loc="upper left", frameon=False, fontsize=5.75, handlelength=1.4, handletextpad=0.35)

    fig.text(0.5, 0.03,
             "*Panel (b) plots residual-gap classes asserted in code/verify_nominations.py (Level-2 cell replay; "
             "sums +247 and +377 match Level-1 joint19/by_mask.csv). Panel (c) evaluates the Theorem 2 tree family directly.",
             ha="center", va="bottom", fontsize=6.4, style="italic", color=SLATE)
    fig.savefig(OUT_DIR / "fig_s1_interaction_thm2.pdf", format="pdf")
    fig.savefig(OUT_DIR / "fig_s1_interaction_thm2.png", dpi=200)
    plt.close(fig)


def make_fig_s4(ev_zip: Path) -> None:
    with ZipFile(ev_zip) as z:
        syn = read_csv_zip(z, "synergy26/effects.csv")
        comp = read_csv_zip(z, "joint19/comparisons.csv")

    def syn_get(grp: str, cmp_key: str) -> tuple[int, float, float, float]:
        r = next(x for x in syn if x["group"] == grp and x["comparison"] == cmp_key and x["metric"] == "proofs")
        return int(r["net"]), float(r["per100"]), float(r["low"]), float(r["high"])

    def comp_get(panel: str, cmp_key: str) -> tuple[int, float, float, float]:
        r = next(x for x in comp if x["panel"] == panel and x["shared"] == "1" and x["comparison"] == cmp_key)
        return int(r["proofs"]), float(r["per100"]), float(r["lo"]), float(r["hi"])

    fig = plt.figure(figsize=(10.2, 3.10))
    ax1 = fig.add_axes([0.115, 0.22, 0.350, 0.54])
    ax2 = fig.add_axes([0.585, 0.22, 0.390, 0.54])

    add_header_bar(fig, 0.015, 0.480, 0.905, "(a) Score-update controls vs. I3F (per 100 maps)", RUST)
    add_header_bar(fig, 0.505, 0.985, 0.905, "(b) Regional I3F \u2212 A2F and interaction (shared = 1)", TEAL)

    # Panel (a)
    style_ax(ax1, grid_axis="x")
    ax1.axvline(0, color=INK, linestyle="--", linewidth=0.9, zorder=2)
    labels_a = [
        ("Interaction\n(Both\u2212Out\u2212Inc+I3F)", "Joint-ArbOut-IncHit+I3F"),
        ("Both\n(Outdeg. + Incident)", "Joint-I3F"),
        ("Incident update\n(IncHit \u2212 I3F)", "IncHit-I3F"),
        ("Outdegree discount\n(ArbOut \u2212 I3F)", "ArbOut-I3F"),
    ]
    grps = [("Main_draw1", "Main draw 1 (3,572)", RUST, "o", 0.22),
            ("Main_draw2", "Main draw 2 (3,572)", ROYAL, "s", 0.0),
            ("Bakersfield", "Bakersfield (5,760)", TEAL, "^", -0.22)]
    for row_i, (_, cmp_key) in enumerate(labels_a):
        for gkey, glbl, col, mk, dy in grps:
            net, pt, lo, hi = syn_get(gkey, cmp_key)
            ax1.errorbar(pt, row_i + dy, xerr=[[pt - lo], [hi - pt]],
                         fmt=mk, color=col, ecolor=col, elinewidth=1.25,
                         capsize=2.3, markersize=4.4, zorder=4,
                         label=glbl if row_i == 0 else None)
            if cmp_key == "Joint-ArbOut-IncHit+I3F":
                ax1.text(hi + 0.35, row_i + dy, f"+{net}" if net > 0 else f"\u2212{abs(net)}",
                         va="center", ha="left", fontsize=5.8, fontweight="bold", color=col)
    ax1.set_yticks(range(len(labels_a)))
    ax1.set_yticklabels([lbl for lbl, _ in labels_a], fontsize=6.8)
    ax1.set_xlim(-6.2, 14.5)
    ax1.set_xticks([-4, 0, 4, 8, 12])
    ax1.set_xlabel("Proofs per 100 maps (95% block CI)")
    ax1.legend(loc="lower center", bbox_to_anchor=(0.46, 1.02), ncol=3, frameon=False,
               fontsize=5.55, handletextpad=0.25, columnspacing=0.75)

    # Panel (b)
    style_ax(ax2, grid_axis="x")
    ax2.axvline(0, color=INK, linestyle="--", linewidth=0.9, zorder=2)
    regs = [
        ("Bakersfield\n(5,760)", "BF"),
        ("El Paso Co.\n(600)", "ElPasoCounty"),
        ("Baytown\n(968)", "Baytown"),
        ("OtherMain\n(1,568)", "OtherMain"),
        ("Chesterfield\n(5,576)", "Chesterfield"),
        ("Main panel\n(7,144)", "Main"),
    ]
    ax2.axhline(0.5, color="#94A3B8", linestyle=":", linewidth=0.9, zorder=1)
    for row_i, (_, pkey) in enumerate(regs):
        n1, pt1, lo1, hi1 = comp_get(pkey, "I3F-A2F")
        n2, pt2, lo2, hi2 = comp_get(pkey, "span_by_depth_F")
        ax2.errorbar(pt1, row_i + 0.14, xerr=[[pt1 - lo1], [hi1 - pt1]],
                     fmt="o", color=ROYAL, ecolor=ROYAL, elinewidth=1.25,
                     capsize=2.2, markersize=4.4, zorder=4,
                     label="I3F \u2212 A2F" if row_i == 0 else None)
        ax2.errorbar(pt2, row_i - 0.14, xerr=[[pt2 - lo2], [hi2 - pt2]],
                     fmt="s", color=TEAL, ecolor=TEAL, elinewidth=1.25,
                     capsize=2.2, markersize=4.2, zorder=4,
                     label="Span \u00d7 Depth interaction" if row_i == 0 else None)
        ax2.text(hi1 + 0.45, row_i + 0.14, f"+{n1}", va="center", ha="left",
                 fontsize=5.6, color=ROYAL, fontweight="bold")
        ax2.text(hi2 + 0.45, row_i - 0.14, f"+{n2}", va="center", ha="left",
                 fontsize=5.6, color=TEAL, fontweight="bold")
    ax2.set_yticks(range(len(regs)))
    ax2.set_yticklabels([lbl for lbl, _ in regs], fontsize=6.8)
    ax2.set_xlim(-5.2, 26.2)
    ax2.set_xticks([-4, 0, 4, 8, 12, 16, 20, 24])
    ax2.set_xlabel("Proofs per 100 maps (labels = net proofs)")
    ax2.legend(loc="lower center", bbox_to_anchor=(0.48, 1.02), ncol=2, frameon=False,
               fontsize=5.9, handletextpad=0.3, columnspacing=1.2)

    fig.text(0.5, 0.03,
             "In (a), the draw-1 interaction (+221) drops to \u221212 on draw 2 and +18 in Bakersfield. "
             "In (b), OtherMain (El Paso Co. + Baytown) keeps a positive interaction (+57, CI [0.50, 7.08]).",
             ha="center", va="bottom", fontsize=6.4, style="italic", color=SLATE)
    fig.savefig(OUT_DIR / "fig_s4_updates_regions.pdf", format="pdf")
    fig.savefig(OUT_DIR / "fig_s4_updates_regions.png", dpi=200)
    plt.close(fig)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    make_fig_s1(EV_ZIP, CT_ZIP)
    make_fig_s2(EV_ZIP, CT_ZIP)
    make_fig_s3(EV_ZIP)
    make_fig_s4(EV_ZIP)
    print("Generated fig_s1..fig_s4 (.pdf and .png) in", OUT_DIR)


if __name__ == "__main__":
    main()
