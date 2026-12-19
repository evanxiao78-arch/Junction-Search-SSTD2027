"""Check Sections 5.4 and 5.5 from archived proof IDs. No planner or training code is invoked."""
import csv
import gzip
import io
import json
from collections import defaultdict
from pathlib import Path
import sys
from zipfile import ZipFile

import numpy as np

if not __debug__ or len(sys.argv) != 2:
    raise SystemExit("Run python -B -X utf8 verify_regions.py /path/to/Evidence.zip without -O")

source = Path(__file__).with_name("sharing.tex").read_text(encoding="utf8")
archive = ZipFile(sys.argv[1])


def records(name):
    return json.loads(gzip.decompress(archive.read("joint19/" + name + ".gz")))


def reference(name):
    with archive.open("joint19/" + name + ".csv") as data:
        return list(csv.DictReader(io.TextIOWrapper(data, encoding="utf-8-sig")))


def proofs(record, first):
    actions, items, _ = record[:3]
    assert actions[0] == first and len(actions) == len({i // 2 for i in actions}) == 12
    ids = {i for i, _ in items}
    assert len(ids) == len(items)
    return ids


# The four masks on a cell and draw share the same list in the matched analysis.
blocks = {(r["city"], r["cell"], r["draw"], r["mask"]): tuple(r["block"][1])
          for r in records("end2end_main_bf")}
own, anchors = {}, {}
for key, arms in records("full19"):
    key = tuple(key)
    anchors[key] = arms["A2F"][0][0]
    own[key] = [proofs(arms[a], anchors[key]) for a in ("A2F", "I2F", "A3F")]
for key, controls in records("independent_paths.json"):
    key = tuple(key)
    own[key].append(proofs(controls["1"]["I3_d0"], anchors[key]))

matched = records("matched19")
common, differences = {}, {}
for key, ids, arms in matched:
    group = tuple(key[:3])
    common[group] = common.get(group, set(ids)).intersection(ids)
for key, ids, arms in matched:
    key = tuple(key)
    keep = {i for i, query in enumerate(ids) if query in common[key[:3]]}
    span, depth = own[key][1:3]
    a, b = (proofs(arms[arm], anchors[key]) for arm in ("I2F", "A3F"))
    assert (a | b) <= keep
    differences[key] = np.array([len(span) - len(depth),
                                 len(span & keep) - len(depth & keep), len(a) - len(b)])
assert len(blocks) == len(own) == len(matched) == len(differences) == 12904
assert blocks.keys() == own.keys() == differences.keys()


def intervals(values):
    """Resample spatial blocks within each register, keeping original map shares."""
    groups = defaultdict(lambda: defaultdict(list))
    for key, row in values.items():
        groups[key[0]][blocks[key]].append(row)
    rng = np.random.default_rng(20261217)
    total = 0
    for city in sorted(groups):
        rows = [groups[city][block] for block in sorted(groups[city])]
        n = len(rows)
        size = np.array([len(row) for row in rows])
        sums = np.vstack([np.sum(row, axis=0) for row in rows])
        weights = rng.multinomial(n, np.ones(n) / n, size=10000)
        total = total + (weights @ sums) * (size.sum() / (weights @ size))[:, None]
    return np.percentile(total * 100 / len(values), [2.5, 97.5], axis=0).T


comparisons = reference("comparisons")
matches = reference("matched") + reference("matched_sensitivity")
panels = {"Main": {"Chesterfield", "ElPasoCounty", "Baytown"},
          "OtherMain": {"ElPasoCounty", "Baytown"}, "BF": {"BakersfieldCA"}}
checks = 0
for panel, registers in panels.items():
    keys = sorted(k for k in own if k[0] in registers)
    counts = {k: tuple(map(len, own[k])) for k in keys}
    effects = {k: np.array([d - a, d - b - c + a]) for k, (a, b, c, d) in counts.items()}
    paired = {}
    for k in keys:
        if k[-1] == "random":
            other = k[:3] + ("connected",)
            assert blocks[k] == blocks[other]
            paired[k] = differences[k] - differences[other]
    assert 4 * len(paired) == len(effects)
    if panel == "OtherMain":
        assert np.sum(list(counts.values()), axis=0).tolist() == [5458, 5476, 5457, 5532]
        assert [sum(v[1] for k, v in effects.items() if k[0] == city)
                for city in sorted(registers)] == [48, 9]
        assert "74-18-(-1)=57" in source and "48 of the 57" in source
    for values, names in ((effects, ("I3F-A2F", "span_by_depth_F")),
                          (paired, ("own", "rescore", "replan"))):
        bands = intervals(values)
        for i, name in enumerate(names):
            if values is effects:
                row, = [r for r in comparisons if r["shared"] == "1"
                        and r["panel"] == panel and r["comparison"] == name]
                n, net = int(row["maps"]), int(row["proofs"])
            else:
                row, = [r for r in matches if r["shared"] == "1" and r["panel"] == panel
                        and r["comparison"] == "I2F-A3F" and r["workload"] == name
                        and r["mask"] == "UminusC"]
                n, net = int(row["n"]), int(row["net"])
            assert len(values) == n and sum(v[i] for v in values.values()) == net
            rate = 100 * net / n
            lo, hi = bands[i]
            assert abs(rate - float(row["per100"])) < 1e-6
            assert max(abs(lo - float(row["lo"])), abs(hi - float(row["hi"]))) < 1e-6
            ci = f"[{lo:.2f},{hi:.2f}]"
            if panel == "OtherMain":
                if values is effects:
                    assert f"{rate:.2f} $" + ci + "$" in source
                else:
                    u = sum(differences[k][i] for k in paired)
                    c = sum(differences[k[:3] + ("connected",)][i] for k in paired)
                    line, = [s for s in source.splitlines() if s.startswith(name.title() + " ")]
                    assert [s.strip().strip("$") for s in line.rstrip()[:-2].split("&")] == [
                        name.title(), f"{u:+d}", f"{c:+d}", f"{rate:.2f}", ci]
            print(panel, name, n, net, f"{rate:.2f}", ci)
            checks += 1
def check_matched_prefixes():
    """Compare the same recorded six checks across planners, then across lists."""
    keys = set()
    changed_lists = changed_sequences = changed_sets = 0
    net = [0, 0, 0]
    with gzip.GzipFile(fileobj=archive.open("own/scores.gz")) as data:
        maps = json.load(data)
    for row in maps:
        key = tuple(row[k] for k in ("city", "cell", "draw", "mask"))
        assert key not in keys
        keys.add(key)
        pending = set(range(len(row["labels"])))
        matched = set(row["idx"])
        assert matched <= pending and pending - matched <= set(row["full"])
        changed_lists += matched != pending
        actions = row["codes"]
        traces = []
        for plan in ("O6", "C6"):
            prefix, = {tuple(actions[plan + arm][:6]) for arm in "HXT"}
            traces.append(tuple(code // 2 for code in prefix))
        own_trace, common_trace = traces
        assert own_trace[0] == common_trace[0]
        if pending == matched:
            assert own_trace == common_trace
        changed_sequences += own_trace != common_trace
        changed_sets += set(own_trace) != set(common_trace)
        outcomes = row["proofs"]
        for i, (plan, targets) in enumerate((("O6", pending), ("O6", matched), ("C6", matched))):
            net[i] += len(targets.intersection(outcomes[plan + "X"]))
            net[i] -= len(targets.intersection(outcomes[plan + "T"]))
    assert (len(keys), changed_lists, changed_sequences, changed_sets) == (7144, 6426, 6045, 5967)
    assert net == [1073, 311, 478]
    text = Path(__file__).with_name("span.tex").read_text(encoding="utf8")
    assert all(f"{v:,}" in text for v in (changed_sequences, changed_sets))
    print("PASS Section 5.5, 7144 maps, 6426 changed lists,", changed_sequences,
          "changed six-check sequences,", changed_sets, "changed sets, X-T", net)


check_matched_prefixes()
def check_table_four():
    """Recover each own-list cell from archived proof IDs, using one common first check."""
    text = Path(__file__).with_name("workloads.tex").read_text(encoding="utf8")
    grid = text.split("% BEGIN pattern gains\n")[1].split("% END pattern gains")[0]
    printed = {}
    for row in grid.splitlines():
        if "&" in row:
            name, *vals = row.removesuffix("\\\\").split("&")
            printed[name.strip()] = [int(s.strip().strip("$")) for s in vals]
    masks = {"Uniform": "random", "Connected": "connected", "Band": "band", "Mixed": "mix"}
    assert list(printed) == [*masks, "All"]
    saved = reference("by_mask")
    spatial = reference("spatial")
    wins = 0
    for offset, panel in ((0, "Main"), (4, "BF")):
        totals = np.zeros(4, dtype=int)
        for name, mask in masks.items():
            keys = sorted(k for k in own if k[0] in panels[panel] and k[-1] == mask)
            assert len(keys) == (1786 if panel == "Main" else 1440)
            counts = {k: tuple(map(len, own[k])) for k in keys}
            sums = np.sum(list(counts.values()), axis=0)
            for arm, value in zip(("A2F", "I2F", "A3F", "I3F"), sums):
                row, = [r for r in saved if r["panel"] == panel and r["mask"] == mask
                        and r["shared"] == "1" and r["arm"] == arm]
                assert (int(row["maps"]), int(row["proofs"])) == (len(keys), value)
            a, b, c, d = sums
            delta = [b-a, c-a, d-a, d-b-c+a]
            assert delta == printed[name][offset:offset+4]
            wins += int(d > max(b, c))
            totals += delta
            print("Table 4", panel, name, len(keys), "A2F,I2F,A3F,I3F", sums.tolist(),
                  "gains,interaction", [int(v) for v in delta])
            if mask in ("connected", "random"):
                control, col, idx = ("A3F", "C", 2) if mask == "connected" else ("I2F", "U", 1)
                net = d - sums[idx]
                row, = [r for r in spatial if r["panel"] == panel and r["shared"] == "1"
                        and r["comparison"] == "I3F-" + control]
                rate = net*100/len(keys)
                assert int(row[col]) == net
                lo, hi = intervals({k: np.array([v[3]-v[idx]]) for k, v in counts.items()})[0]
                actual = [rate, lo, hi]
                stored = [float(row[col+h]) for h in ("_per100", "_lo", "_hi")]
                print("I3F-" + control, panel, name, "per 100", [round(float(x), 6) for x in actual])
                assert np.allclose(actual, stored, atol=1e-6, rtol=0)
                assert f"[{lo:.2f},{hi:.2f}]" in source
        assert totals.tolist() == printed["All"][offset:offset+4]
    assert wins == 7 and "seven of the eight" in source
    print("PASS Table 4, all 8 groups, 32 proof totals, 8 interactions, 4 uniform/connected intervals.")


check_table_four()
archive.close()
assert checks == 15
print("PASS Section 5.4 regional interaction, proof totals, three list comparisons and 15 intervals.")
