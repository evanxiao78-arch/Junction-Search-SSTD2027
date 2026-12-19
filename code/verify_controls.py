"""Check the archived FullUnified control rows and the exploratory comparison against paired archived counts."""
import csv
from pathlib import Path
import sys

if not __debug__:
    raise RuntimeError("Run without -O")
paper = Path(__file__).resolve().parent
root = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(root / "trackB25"))
import recount_b as audit

with (root / "trackB25/fullunified.csv").open(encoding="utf-8", newline="") as f:
    records = {(row["subset"], row["metric"]): row for row in csv.DictReader(f)}
assert len(records) == 64
lines = (paper / "rows_update.tex").read_text(encoding="utf-8").splitlines()
labels = ["Main", r"\quad Draw 1 (development)", r"\quad Draw 2", "Outside",
          r"\quad Outside, draw 2", "Bakersfield"]
subsets = ["Main", "Main_draw1", "Main_draw2", "OutsideChesterfield",
           "OutsideChesterfield_draw2", "Bakersfield"]
for line, label, key in zip(lines, labels, subsets, strict=True):
    row = records[key, "proofs"]
    expected = [label, f"{int(row['maps']):,}", f"{int(row['net']):+d}",
                f"{float(row['per100']):.2f}",
                f"[{float(row['low']):.2f},{float(row['high']):.2f}]"]
    assert line.endswith(r"\\")
    assert [x.strip().strip("$") for x in line[:-2].split("&")] == expected, key

rows, extra = audit.validate(root)
assert len(rows) == 12904
assert int(records["Main_draw2", "proofs"]["net"]) == 217
assert int(records["Chesterfield_draw2", "proofs"]["net"]) == 202
for name, more, less, disjoint, simple, pct in [
    ("Main", 1069, -589, 131, 309, 0.83),
    ("Bakersfield", 291, -29, -2, 304, 1.08),
]:
    subset = [r for r in rows if (r[1] == "BakersfieldCA") == (name == "Bakersfield")]
    assert len(subset) == int(records[name, "proofs"]["maps"])
    raw = audit.recount(subset, extra)["comparisons"]
    stats = {(c["method"], c["reference"], c["metric"]): c for c in raw}
    for metric in audit.METRICS:
        c = stats["FullUnified", "I3F", metric]
        row = records[name, metric]
        assert c["net"] == int(row["net"])
        assert c["ci95_per100"] == [float(row[k]) for k in ["low", "high"]]
    assert int(records[name, "multi"]["net"]) == more
    assert int(records[name, "proofs"]["net"]) == more + less
    assert int(records[name, "disjoint"]["net"]) == disjoint
    assert round(stats["FullUnified", "I3F", "proofs"]["relative_pct"], 2) == pct
    assert stats["ArbOut_IncHit", "I3F", "proofs"]["net"] == simple
    head = stats["FullUnified", "ArbOut_IncHit", "proofs"]
    assert head["net"] == more + less - simple
    lo, hi = head["ci95_per100"]
    assert lo < 0 < hi
    print(name, "FullUnified minus simpler rule per 100 maps", head["per100"], lo, hi)
print("PASS the archived FullUnified control rows, proof counts by initial gap class and comparison with simpler rule.")
