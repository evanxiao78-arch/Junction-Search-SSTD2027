"""Cross-check Supplementary Tables S2-S7 directly against data/*.zip.

Pure Python standard library (no NumPy/SciPy/Matplotlib required).
Usage:
    python -B -X utf8 code/verify_supplementary_tables.py data/Evidence.zip data/I3F_controls.zip
"""
from __future__ import annotations

import csv
import gzip
import io
import json
import math
import sys
from collections import Counter
from pathlib import Path
from statistics import median, quantiles
from zipfile import ZipFile


def read_csv(zf: ZipFile, member: str) -> list[dict[str, str]]:
    with zf.open(member) as fp:
        return list(csv.DictReader(io.TextIOWrapper(fp, encoding="utf-8-sig")))


def check_table_s2(ev: ZipFile) -> None:
    rows = {r["city"]: r for r in read_csv(ev, "filter18/structure.csv")}
    expected = {
        "Chesterfield": (697, 37342, 561),
        "ElPasoCounty": (75, 741, 4),
        "Baytown": (121, 2503, 219),
        "BakersfieldCA": (180, 2066, 8),
        "VirginiaBeachVA": (471, 15251, 452),
        "Beaverton": (138, 4380, 500),
        "Kamloops": (86, 1212, 15),
        "Austin": (587, 13130, 372),
    }
    for city, (cells, drained, multi) in expected.items():
        r = rows[city]
        assert (int(r["cells"]), int(r["drained"]), int(r["multi"])) == (cells, drained, multi), city
    print("  Table S2 (8 registers, multi-outlet counts & shares): OK")


def check_table_s3(ev: ZipFile) -> None:
    bm = {(r["panel"], int(r["shared"]), r["mask"], r["arm"]): int(r["proofs"])
          for r in read_csv(ev, "joint19/by_mask.csv")}
    comp = {(r["panel"], int(r["shared"]), r["comparison"]): int(r["proofs"])
            for r in read_csv(ev, "joint19/comparisons.csv")}
    masks = ("random", "connected", "band", "mix")

    expected_bounds = {
        ("Main", 1): (57744, 57297, 447, 247, 57514, 230),
        ("BF", 1): (24252, 23596, 656, 377, 23856, 396),
        ("ElPasoCounty", 1): (1884, 1875, 9, 9, 1886, -2),
        ("Baytown", 1): (3648, 3602, 46, 48, 3633, 15),
        ("Main", 6): (57414, 57093, 321, 192, 57290, 124),
        ("BF", 6): (23858, 23415, 443, 279, 23567, 291),
        ("ElPasoCounty", 6): (1882, 1873, 9, 9, 1883, -1),
        ("Baytown", 6): (3667, 3631, 36, 44, 3660, 7),
    }
    for (panel, sh), (i3f_e, pool_e, vs_pool_e, inter_e, pm_e, vs_pm_e) in expected_bounds.items():
        if panel in ("Main", "BF"):
            a2f = sum(bm[(panel, sh, m, "A2F")] for m in masks)
            i2f = sum(bm[(panel, sh, m, "I2F")] for m in masks)
            a3f = sum(bm[(panel, sh, m, "A3F")] for m in masks)
            i3f = sum(bm[(panel, sh, m, "I3F")] for m in masks)
            pm = sum(max(bm[(panel, sh, m, "I2F")], bm[(panel, sh, m, "A3F")]) for m in masks)
            assert i3f == i3f_e and max(i2f, a3f) == pool_e and i3f - max(i2f, a3f) == vs_pool_e
            assert i3f - i2f - a3f + a2f == inter_e
            assert pm == pm_e and i3f - pm == vs_pm_e
        else:
            # Verify regional interactions (EP sh=6: +9, Bay sh=6: +44) directly from comparisons.csv
            assert comp[(panel, sh, "span_by_depth_F")] == inter_e, (panel, sh)
            assert comp[(panel, sh, "I3F-I2F")] > 0 or comp[(panel, sh, "I3F-A3F")] > 0
            assert min(comp[(panel, sh, "I3F-I2F")], comp[(panel, sh, "I3F-A3F")]) == vs_pool_e, (panel, sh)

    # Confirm sh=1 per-map hindsight oracle against full19.gz + independent_paths.json.gz
    full = json.loads(gzip.decompress(ev.read("joint19/full19.gz")))
    ind = {tuple(k): len(v["1"]["I3_d0"][1])
           for k, v, *_ in json.loads(gzip.decompress(ev.read("joint19/independent_paths.json.gz")))}
    oracle_gap = Counter()
    oracle_tot = Counter()
    for k, arms in full:
        kt = tuple(k)
        city = k[0]
        panel = "BF" if city == "BakersfieldCA" else "Main"
        best = max(len(arms["I2F"][1]), len(arms["A3F"][1]))
        for grp in (panel, city):
            if grp in ("Main", "BF", "ElPasoCounty", "Baytown"):
                oracle_tot[grp] += best
                oracle_gap[grp] += ind[kt] - best
    assert dict(oracle_tot) == {"Main": 58415, "BF": 24257, "ElPasoCounty": 1906, "Baytown": 3736}
    assert dict(oracle_gap) == {"Main": -671, "BF": -5, "ElPasoCounty": -22, "Baytown": -88}
    assert comp[("Chesterfield", 6, "span_by_depth_F")] + comp[("OtherMain", 6, "span_by_depth_F")] == 192
    assert comp[("ElPasoCounty", 6, "span_by_depth_F")] + comp[("Baytown", 6, "span_by_depth_F")] == 53
    print("  Table S3 (pooled, interaction incl. EP/Bay sh=6, per-pattern, sh=1 oracle): OK")


def check_table_s4(ct: ZipFile) -> None:
    rows = json.loads(gzip.decompress(ct.read("timing.json.gz")))
    assert len(rows) == 1728
    items = []
    for key, _step, _chosen, counts, samples in rows:
        sh_scans, sep_scans, fb = counts
        items.append((key[0], int(sh_scans), int(sep_scans), int(fb),
                      median(samples[0]) / 1e6, median(samples[1]) / 1e6))
    tot_sep = sum(x[2] for x in items)
    tot_sh = sum(x[1] for x in items)
    assert (tot_sep, tot_sh) == (520859, 47947)
    assert sum(x[3] for x in items) == 152
    q1, q2, q3 = quantiles([x[2] for x in items], n=4, method="inclusive")
    assert (q1, q2, q3) == (96.0, 180.0, 405.0)
    q4 = [x for x in items if x[2] >= q3]
    assert len(q4) == 436
    q4_share = 100.0 * sum(x[5] - x[4] for x in q4) / sum(x[5] - x[4] for x in items)
    assert abs(q4_share - 81.90) < 0.05
    assert abs(median(x[5] / x[4] for x in items) - 1.39195) < 0.001
    assert abs(sum(x[5] for x in items) / sum(x[4] for x in items) - 2.10738) < 0.001
    print("  Table S4 (1,728 states, scans, Q4 share 81.9%, ratios 1.39x / 2.11x): OK")


def check_table_s5_s6(ev: ZipFile, ct: ZipFile) -> None:
    fb = json.loads(gzip.decompress(ct.read("feedback.json.gz")))
    totals: dict[tuple[str, int], Counter] = {}
    for r in fb:
        city = r["key"][0]
        groups = ["BF"] if city == "BakersfieldCA" else (["Main"] if city == "Chesterfield" else ["Main", "OtherMain"])
        for sh in (1, 6):
            for g in groups:
                c = totals.setdefault((g, sh), Counter())
                c["maps"] += 1
                c["prefix"] += r[str(sh)]["prefix"]
                for arm in ("once", "blind", "adaptive"):
                    c[arm] += len(r[str(sh)][arm][1])
    exp_fb = {
        ("Main", 1): (7144, 1963, 49707, 42492, 57744),
        ("OtherMain", 1): (1568, 170, 4581, 3511, 5532),
        ("BF", 1): (5760, 601, 17942, 12187, 24252),
        ("Main", 6): (7144, 35100, 53474, 51813, 57414),
        ("BF", 6): (5760, 15416, 21106, 19634, 23858),
    }
    for k, vals in exp_fb.items():
        c = totals[k]
        assert (c["maps"], c["prefix"], c["once"], c["blind"], c["adaptive"]) == vals, k

    by_map = read_csv(ev, "tables/by_map.csv")
    xh = Counter()
    for r in by_map:
        if r["city"] in ("Chesterfield", "ElPasoCounty", "Baytown") and r["arm"] in ("Hs", "Hb", "H", "Xs", "Xb", "X", "T"):
            xh[r["arm"]] += int(r["total"])
    assert (xh["Xs"], xh["Xb"], xh["X"]) == (7377, 7024, 8578)
    assert (xh["Hs"], xh["Hb"], xh["H"]) == (7164, 7001, 8327)
    assert xh["X"] - xh["T"] == 478

    # Table S6: Main own/rescore/replan & San Jose batches A/B
    main_maps = json.loads(gzip.decompress(ev.read("own/scores.gz")))
    main_xt = [0, 0, 0]
    for row in main_maps:
        pending = set(range(len(row["labels"])))
        matched = set(row["idx"])
        out = row["proofs"]
        for i, (plan, tg) in enumerate((("O6", pending), ("O6", matched), ("C6", matched))):
            main_xt[i] += len(tg.intersection(out[plan + "X"])) - len(tg.intersection(out[plan + "T"]))
    assert main_xt == [1073, 311, 478]

    for member, expected_sj in [
        ("trackB25/new_reversal.csv", [33, 39, 66]),
        ("trackB25/rep_reversal.csv", [-24, -2, 59]),
    ]:
        d = {r["list"]: int(r["uniform"]) for r in read_csv(ev, member)
             if r["city"] == "sanjose" and r["left"] == "X" and r["right"] == "T"}
        assert [d["original"], d["projected"], d["replan"]] == expected_sj, member
    print("  Tables S5 & S6 (feedback arms, X/H matched, X-T & San Jose A/B): OK")


def check_table_s7() -> None:
    expected = [
        (6, 3, 1.000, 1.500, 0.556, 0.833, 0.833),
        (8, 4, 1.125, 1.500, 0.578, 1.301, 1.156),
        (12, 6, 1.250, 1.500, 0.598, 2.243, 1.794),
        (20, 10, 1.350, 1.500, 0.613, 4.135, 3.063),
        (40, 20, 1.425, 1.500, 0.623, 8.873, 6.226),
    ]
    for B, m, ffix_e, ub_e, phit_e, lb_e, ratio_e in expected:
        assert m == B // 2
        ffix = max(0.75 * min(m * r, B - r) / m for r in range(B + 1))
        ub = 3.0 * B / (4.0 * m)
        phit = 1.0 - ((m - 1) / m) ** (m - 1)
        lb = phit * (m - 1) * 0.75
        ratio = lb / ffix
        assert round(ffix, 3) == ffix_e, (B, ffix)
        assert round(ub, 3) == ub_e, (B, ub)
        assert round(phit, 3) == phit_e, (B, phit)
        assert round(lb, 3) == lb_e, (B, lb)
        assert round(ratio, 3) == ratio_e, (B, ratio)
    asym12 = 0.75 * (1.0 - math.exp(-0.5)) * 5
    assert round(asym12, 3) == 1.476, asym12
    print("  Table S7 (Theorem 2 exact tree values, B=6..40, asym12=1.476): OK")


def main() -> int:
    if not __debug__ or len(sys.argv) != 3:
        raise SystemExit("Usage: python -B -X utf8 code/verify_supplementary_tables.py Evidence.zip I3F_controls.zip")
    ev_path, ct_path = Path(sys.argv[1]), Path(sys.argv[2])
    with ZipFile(ev_path) as ev, ZipFile(ct_path) as ct:
        check_table_s2(ev)
        check_table_s3(ev)
        check_table_s4(ct)
        check_table_s5_s6(ev, ct)
    check_table_s7()
    print("PASS Supplementary Tables S2-S7 cross-check.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
