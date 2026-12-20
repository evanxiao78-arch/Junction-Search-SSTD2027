"""Paired spatial recount of the span by depth interaction and Table 2 comparisons.

Run with Python 3.12 and NumPy: python -B code/verify_interaction.py data/Evidence.zip
Use all four masks and draws, own request lists, fixed A, one shared check out of 12.
The single extension with more proofs over each entire panel is held fixed in
all comparisons. The intervals are pointwise, with no adjustment for selection.
"""
import argparse
import csv
import gzip
import hashlib
import io
import json
from collections import defaultdict
from pathlib import Path
from zipfile import ZipFile

import numpy as np

SHA256 = "d42a7fef84a6a6aec788c4e23ee365d041ece4efb2375c5446d5a8c22f244bf3"
PANELS = {"Main": ({"Chesterfield", "ElPasoCounty", "Baytown"}, 7144, 284),
          "BF": ({"BakersfieldCA"}, 5760, 73)}


def read_inputs(z):
    def records(name):
        return json.loads(gzip.decompress(z.read("joint19/" + name + ".gz")))

    blocks = {(r["city"], r["cell"], r["draw"], r["mask"]): tuple(r["block"][1])
              for r in records("end2end_main_bf")}
    assert len(blocks) == 12904
    results = {k: {} for k in blocks}
    first = {}
    for name, arms in [("full19", ("A2", "I2F", "A2F", "A3", "A3F")),
                       ("independent_paths.json", ("I3", "I3_d0")),
                       ("additional_paths.json", ("I2",))]:
        for key, row in records(name):
            k = tuple(key)
            policies = row if name == "full19" else row["1"]
            for arm in arms:
                codes, proofs = policies[arm][:2]
                assert len(codes) == len({i // 2 for i in codes}) == 12
                assert first.setdefault(k, codes[0]) == codes[0]
                ids = {i for i, _ in proofs}
                label = "I3F" if arm == "I3_d0" else arm
                assert len(ids) == len(proofs) and label not in results[k]
                results[k][label] = len(ids)
    assert all(len(a) == 8 for a in results.values())
    rows = csv.DictReader(io.StringIO(z.read("joint19/comparisons.csv").decode("utf-8-sig")))
    archived = {(r["panel"], r["comparison"]): r for r in rows if r["shared"] == "1"}
    return blocks, results, archived


def intervals(keys, values, blocks):
    # Match verify_regions.py: all draws, masks and arms for a block stay together.
    groups = defaultdict(lambda: defaultdict(list))
    for key, row in zip(keys, values, strict=True):
        groups[key[0]][blocks[key]].append(row)
    rng = np.random.default_rng(20261217)
    totals = np.zeros((10000, values.shape[1]))
    for city in sorted(groups):
        cells = [groups[city][b] for b in sorted(groups[city])]
        n = len(cells)
        sizes = np.array([len(v) for v in cells])
        sums = np.vstack([np.sum(v, axis=0) for v in cells])
        weights = rng.multinomial(n, np.ones(n) / n, size=10000)
        totals += (weights @ sums) * (sizes.sum() / (weights @ sizes))[:, None]
    return np.percentile(totals * 100 / len(keys), [2.5, 97.5], axis=0).T


def manuscript_rows():
    """Read proof totals in Table 2 and the unnumbered interval table in Sec. 5.4."""
    tables = Path(__file__).resolve().parents[1] / "results" / "tables"
    rows = (tables / "rows_full.tex").read_text(encoding="utf-8").splitlines()
    counts = {}
    for line in rows:
        fields = [s.strip() for s in line.split("&")]
        name = fields[0].replace(" + $D_0$", "F")
        if name[:2] in ("A2", "I2", "A3", "I3"):
            counts[name] = tuple(int(fields[j].removeprefix(r"\textbf{").rstrip("}").replace(",", ""))
                                 for j in (1, 6))
    text = (tables / "manuscript_refs" / "sharing.tex").read_text(encoding="utf-8")
    bands = {}
    for line in text.splitlines():
        label, *cells = line.split(" & ")
        if label in ("Off", "On", "On minus off"):
            assert len(cells) == 2 and label not in bands
            bands[label] = [s.rstrip("\\").strip("$").replace("\\ ", " ") for s in cells]
    return counts, bands


def main(path):
    assert hashlib.sha256(path.read_bytes()).hexdigest() == SHA256
    with ZipFile(path) as z:
        blocks, results, archived = read_inputs(z)
    print("12 checks, 1 shared, fixed A, own lists. Pointwise 95% CIs per 100 maps.")
    print("10,000 block resamples within registers, fixed register weights, seed 20261217.")
    counts, printed = manuscript_rows()
    for col_id, (panel, (cities, n, nb)) in enumerate(PANELS.items()):
        assert panel == ("Main", "BF")[col_id]
        keys = sorted(k for k in results if k[0] in cities)
        assert len(keys) == n and len({(k[0], blocks[k]) for k in keys}) == nb
        arms = {a: np.array([results[k][a] for k in keys]) for a in results[keys[0]]}
        assert set(counts) == set(arms)
        for arm, vector in arms.items():
            assert vector.sum() == counts[arm][col_id], (panel, arm)
        best = max(("I2F", "A3F"), key=lambda a: arms[a].sum())
        def interaction(f):
            return arms["I3" + f] - arms["I2" + f] - arms["A3" + f] + arms["A2" + f]
        off, on = interaction(""), interaction("F")
        delta = arms["I3F"] - arms[best]
        values = np.column_stack([off, on, on - off, delta])
        bands = intervals(keys, values, blocks)
        for j, label in enumerate(("Off", "On", "On minus off")):
            low, high = bands[j]
            estimate = f"{100 * values[:, j].mean():.2f} [{low:.2f},{high:.2f}]"
            assert estimate == printed[label][col_id], (panel, label, estimate, printed[label][col_id])
        assert tuple(values[:, :3].sum(axis=0)) == ((196, 247, 51), (325, 377, 52))[col_id]
        assert min(bands[:2, 0]) > 0 and bands[2, 0] <= 0 <= bands[2, 1]
        names = ("span_by_depth", "span_by_depth_F", "filtered minus unfiltered", "I3F-" + best)
        print(f"\n{panel} | {n} maps | {nb} blocks | I3F {arms['I3F'].sum()} vs {best} {arms[best].sum()}")
        for name, col, (lo, hi) in zip(names, values.T, bands, strict=True):
            net, rate = col.sum(), 100 * col.mean()
            if name != names[2]:
                ref = archived[panel, name]
                assert net == int(ref["proofs"])
                assert max(abs(x - float(ref[k])) for x, k in
                           zip((rate, lo, hi), ("per100", "lo", "hi"))) < 1e-6
            print(f"  {name}: {net:+d} | {rate:+.6f} [{lo:.6f}, {hi:.6f}]")
        wtl = [int(np.count_nonzero(x)) for x in (delta > 0, delta == 0, delta < 0)]
        assert wtl == [int(archived[panel, names[-1]][k]) for k in ("wins", "ties", "losses")]
        print("  I3F vs " + best + " wins/ties/losses:", "/".join(map(str, wtl)))
    print("PASS archived interactions, single-extension comparisons and paired recount.")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O to enable checks.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path)
    main(parser.parse_args().evidence)
