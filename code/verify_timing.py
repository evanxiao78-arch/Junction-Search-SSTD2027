"""Audit Sec. 5.2 from stored I3F timings. No selector or model is executed.

python -B -X utf8 verify_timing.py /path/to/Evidence.zip /path/to/I3F_controls.zip
Each observation is one pre-decision state on a fixed map and paid check.
The rows of timing.json.gz contain shared times FIRST, separate times SECOND.
"""
import argparse
import gzip
import hashlib
import json
from collections import Counter
from pathlib import Path
from statistics import median, quantiles
from typing import NamedTuple
from zipfile import ZipFile

TRACES = "filter18/timing.gz"
TIMES = "timing.json.gz"
DIGESTS = {
    TRACES: "6b07a7045f0f0fa274f87655592df9cabe6f48244cc8ab3431df962ec662ad32",
    TIMES: "8a46b74489e4c4e1dbdd240379596839f0179af5f509c1bfaf2917a120890afb",
}


class State(NamedTuple):
    city: str
    depth: int
    separate: float  # median of four measurements, ns
    shared: float
    separate_scans: int
    shared_scans: int
    fallback: int


def load(path, member):
    with ZipFile(path) as z:
        raw = z.read(member)
    digest = hashlib.sha256(raw).hexdigest()
    if digest != DIGESTS[member]:
        raise ValueError(f"Unexpected input {member} sha256={digest}")
    print(f"{member} sha256={digest}")
    return json.loads(gzip.decompress(raw))


def read_states(evidence, controls):
    # Use the first archive only for map keys and I3F choices, never its times.
    source = load(evidence, TRACES)
    traces = {tuple(key): arms["I3F"][0] for key, arms in source}
    assert len(source) == len(traces) == 288
    cells = Counter(city for city, cell in {key[:2] for key in traces})
    assert cells == {"Baytown": 12, "Chesterfield": 12, "ElPasoCounty": 12}
    assert Counter(k[0] for k in traces) == {city: 96 for city in cells}
    expected = {(key, step) for key in traces for step in range(7, 13)}
    states = []
    for key, step, chosen, counts, samples in load(controls, TIMES):
        key = tuple(key)
        expected.remove((key, step))  # Detect unexpected or duplicate states.
        assert traces[key][step - 1] // 2 == chosen
        shared, separate, fallback = counts
        depth = min(3, 13 - step)
        assert 0 < shared <= separate and fallback in (0, 1)
        assert shared % depth == separate % depth == 0
        assert len(samples) == 2 and all(len(a) == 4 and min(a) > 0 for a in samples)
        states.append(State(key[0], depth, median(samples[1]), median(samples[0]),
                            separate, shared, fallback))
    assert not expected and len(states) == 1728
    return states


def p95(values):
    # Linear interpolation at zero-based rank 0.95 * (n-1).
    return quantiles(values, n=100, method="inclusive")[94]


def report(label, states):
    u = [s.separate for s in states]
    v = [s.shared for s in states]
    ratios = [a / b for a, b in zip(u, v)]
    before = sum(s.separate_scans for s in states)
    after = sum(s.shared_scans for s in states)
    wins = sum(a > b for a, b in zip(u, v))
    ties = sum(a == b for a, b in zip(u, v))
    print(f"{label} n={len(states)} fallback={sum(s.fallback for s in states)} "
          f"faster/tied/slower={wins}/{ties}/{len(states)-wins-ties}")
    print(f"  scans {before} -> {after} (-{1-after/before:.4%})")
    print(f"  median ms {median(u)/1e6:.6f} -> {median(v)/1e6:.6f}  "
          f"P95 ms {p95(u)/1e6:.6f} -> {p95(v)/1e6:.6f} (-{1-p95(v)/p95(u):.3%})")
    print(f"  sum ms {sum(u)/1e6:.6f} -> {sum(v)/1e6:.6f}  "
          f"median ratio={median(ratios):.5f}  ratio of sums={sum(u)/sum(v):.5f}")
    return wins, median(ratios), sum(u)/sum(v), sum(u)-sum(v)


def main():
    if not __debug__:
        raise RuntimeError("Run without -O to enable consistency checks.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("controls", type=Path)
    args = parser.parse_args()
    rows = read_states(args.evidence, args.controls)
    print("All measurements below are separate -> shared. One median per state and arm.")
    wins, paired, aggregate, saved = report("All", rows)
    assert (sum(s.separate_scans for s in rows), sum(s.shared_scans for s in rows),
            sum(s.fallback for s in rows)) == (520859, 47947, 152)
    assert (wins, round(paired, 5), round(aggregate, 5)) == (1701, 1.39195, 2.10738)
    for field, expected in (("separate", (655600, 7614865)), ("shared", (448150, 2572435))):
        times = [getattr(s, field) for s in rows]
        assert (median(times), round(p95(times))) == expected

    # Descriptive, retrospective grouping on separate scan count, never latency.
    low, mid, high = quantiles([s.separate_scans for s in rows], method="inclusive")
    print(f"Scan cut points (Q1, median, Q3) = {low}, {mid}, {high}")
    bins = [[], [], [], []]
    for state in rows:
        n = state.separate_scans
        group = 0 if n <= low else 1 if n <= mid else 2 if n < high else 3
        bins[group].append(state)
    labels = ("scans <= Q1", "Q1 < scans <= median", "median < scans < Q3", "scans >= Q3")
    results = [report(name, part) for name, part in zip(labels, bins)]
    assert (low, mid, high) == (96, 180, 405)
    assert [len(part) for part in bins] == [447, 425, 420, 436]
    assert [round(r[1], 2) for r in results] == [1.11, 1.26, 1.59, 2.09]
    assert sum(r[3] for r in results) == saved and results[-1][0] == len(bins[-1])
    share = results[-1][3] / saved
    print(f"Upper group share of net time saved = {share:.2%}")
    print("Upper group by register", dict(sorted(Counter(s.city for s in bins[-1]).items())))
    assert round(100 * share, 1) == 81.9
    for city in sorted({s.city for s in rows}):
        report(city, [s for s in rows if s.city == city])
    for h in (3, 2, 1):
        report(f"depth={h}", [s for s in rows if s.depth == h])
    print("PASS Section 5.2 timing sample, recorded choices, counts, latency and workload groups.")


if __name__ == "__main__":
    main()
