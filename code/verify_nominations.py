"""Audit direct and two-gap nominations using existing own-list histories.
The archive alone suffices for matched IDs and shared supports.
Optional local check: reconstruct the votes on recorded I3F decisions using
the original map snapshots and cached weights. Never choose a new trajectory.
"""

import gzip
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from zipfile import ZipFile

if not __debug__ or len(sys.argv) not in (2, 3):
    raise SystemExit(
        "Run python -B -X utf8 verify_nominations.py /path/to/Evidence.zip [revision_directory] without -O"
    )


def records(archive, name):
    return json.loads(gzip.decompress(archive.read("joint19/" + name + ".gz")))


def unpack(record):
    actions, proofs, disjoint = record
    ids = {i for i, _ in proofs}
    assert len(ids) == len(proofs)
    assert len(actions) == len({i // 2 for i in actions}) == 12
    hits = sum(i % 2 for i in actions)
    assert all(ms and all(0 < m < (1 << hits) for m in ms) for i, ms in proofs)
    return actions, ids, disjoint, hits


evidence = Path(sys.argv[1])
with ZipFile(evidence) as archive:
    a = {tuple(k): v for k, v in records(archive, "additional_paths.json")}
    b = {tuple(k): v for k, v, *_ in records(archive, "independent_paths.json")}
    tally = {
        (r["city"], r["cell"], r["draw"], r["mask"]): r
        for r in records(archive, "end2end_main_bf")
    }

assert len(tally) == 12904 and a.keys() == b.keys() == tally.keys()
for prefix, field in [("1", "e2e"), ("6", "p6")]:
    for panel in sorted({row["panel"] for row in tally.values()}):
        counts = Counter()
        for k, row in tally.items():
            if row["panel"] != panel:
                continue
            best = a[k][prefix]["best_single"]
            full = (b if prefix == "1" else a)[k][prefix]["all_direct"]
            x, X, dx, hx = unpack(best)
            y, Y, dy, hy = unpack(full)
            assert x[: int(prefix)] == y[: int(prefix)]
            for arm, ids, d, h in [("best_single", X, dx, hx), ("all_direct", Y, dy, hy)]:
                n, multi, disjoint, hits = row[field][arm]
                assert (len(ids), d, h) == (n, disjoint, hits)
            counts.update(
                dict(
                    maps=1,
                    best=len(X),
                    full=len(Y),
                    different_trace=int(x != y),
                    different_set=int(X != Y),
                    full_only=len(Y - X),
                    best_only=len(X - Y),
                    win=int(len(Y) > len(X)),
                    loss=int(len(Y) < len(X)),
                    tie=int(len(Y) == len(X)),
                    both=len(Y & X),
                    diff_hits=int(hx != hy),
                )
            )
        assert counts["win"] + counts["loss"] + counts["tie"] == counts["maps"]
        assert counts["both"] + counts["best_only"] == counts["best"]
        assert counts["both"] + counts["full_only"] == counts["full"]
        print("Direct", prefix, panel, dict(counts))
        if prefix == "1":
            assert (counts["maps"], counts["full_only"], counts["best_only"]) == {
                "Main": (7144, 68, 68),
                "BF": (5760, 22, 21),
            }[panel]
del a, b, tally
z = ZipFile(evidence)


def gz(f):
    return json.loads(gzip.decompress(z.read(f)))


a = {tuple(k): v["1"]["I3_d0"][:2] for k, v, *_ in gz("joint19/independent_paths.json.gz")}
b = {tuple(k): [codes, items] for k, codes, items, *_ in gz("tfilter26/supports.json.gz")}
cost = {
    tuple(r[:4]): {i: needed for i, needed, _ in r[6]}
    for f in ("forecast/panel.gz", "prospective/panel_A.gz")
    for r in gz(f)
}
assert len(a) == len(b) == 12904 and a.keys() == b.keys() <= cost.keys()
stats = defaultdict(Counter)
audit = []
# Keep supports with exactly two necessary hits, both after check 1.
# Require two different requests unproved by the opposing policy on this map.
for k in sorted(a):
    x, y = a[k], b[k]
    assert x[0][0] == y[0][0]
    panel = "BF" if k[0] == "BakersfieldCA" else "Main"
    for name, (u, v), (g, h) in [("TF", y, x), ("I3F", x, y)]:
        hits = [i // 2 for i in u if i % 2]
        ref = set(dict(h))
        groups = defaultdict(set)
        for d, masks in v:
            if cost[k][d] != 2:
                continue
            for mask in masks:
                if mask.bit_count() != 2:
                    continue
                qr = tuple(i for j, i in enumerate(hits) if mask >> j & 1)
                if u[0] // 2 in qr:
                    continue
                groups[qr].add(d)
        ct = stats[panel, name]
        ct.update(
            maps=1,
            n=len(v),
            multi=sum(cost[k][i] >= 2 for i, s in v),
            exc=len(set(dict(v)) - ref),
            alt=sum(len(m) > 1 for i, m in v),
        )
        missed = set()
        for qr, D in groups.items():
            if len(D) < 2:
                continue
            ct.update(shared=1, sharedd=len(D), loss=len(D - ref))
            if len(D - ref) < 2:
                continue
            ct.update(
                pairs=1, d=len(D - ref), neither=int(set(qr).isdisjoint([i // 2 for i in g]))
            )
            missed.update(D - ref)
            if name == "TF":
                audit.append((k, qr, sorted(D - ref), x[0]))
        if missed:
            ct.update(affected=1, distinct=len(missed))
for k, ct in stats.items():
    print("Two shared hits", k, dict(ct))
    assert ct["d"] == ct["distinct"]
    assert (ct["n"], ct["multi"], ct["pairs"], ct["distinct"]) == {
        ("Main", "I3F"): (57744, 19279, 234, 857),
        ("Main", "TF"): (55731, 16345, 90, 285),
        ("BF", "I3F"): (24252, 13871, 92, 290),
        ("BF", "TF"): (21400, 10872, 45, 114),
    }[k]
assert len(audit) == 135
print("PASS 12,904 archived maps and both direct-control schedules.")
if len(sys.argv) == 2:
    z.close()
    raise SystemExit()
j = Path(sys.argv[2])
del a, b, cost

# Inspect only archived decisions. No new action or outcome is generated.
if len(sys.argv) == 3:
    import numpy as np


def local_cells():
    cells = {}
    for name, digest in json.loads(z.read("filter18/snapshots.json")).items():
        if not any(k in name for k in ("v12_span", "replication_", "external_test_")):
            continue
        raw = (j / name).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == digest
        for i, cell in enumerate(json.loads(gzip.decompress(raw))):
            cells[cell["city"], i] = cell
    return cells


def load_functions():
    # Load just the frozen input reconstruction and scoring functions.
    # Drop JIT annotations to allow use with NumPy alone.
    assert (
        hashlib.sha256(evidence.read_bytes()).hexdigest()
        == "d42a7fef84a6a6aec788c4e23ee365d041ece4efb2375c5446d5a8c22f244bf3"
    )
    import ast

    env = dict(np=np, hashlib=hashlib, defaultdict=defaultdict)
    import math

    env.update(fsum=math.fsum)
    for name, functions in [
        ("vb_replay/omissions.py", ("rngkey", "zone", "mixed", "draw")),
        ("vb_replay/scoring.py", ("adjacency", "visit", "route_sets")),
        ("vb_replay/net_input.py", ("choices",)),
        ("vb_replay/recal.py", ("_cal", "transform")),
        ("planners/wide.py", ("components", "dynamic", "witnesses")),
        ("planners/budget.py", ("assemble", "value", "ranking")),
        ("filter18/policy18.py", ("drained",)),
    ]:
        file = ast.parse(z.read(name))
        file.body = [
            s
            for s in file.body
            if (isinstance(s, ast.FunctionDef) and s.name in functions)
            or (
                isinstance(s, ast.Assign)
                and getattr(s.targets[0], "id", None) in ("PARAMS", "AX")
            )
        ]
        for s in file.body:
            if isinstance(s, ast.FunctionDef):
                s.decorator_list = []
        exec(compile(file, name, "exec"), env)
    from types import SimpleNamespace

    return SimpleNamespace(**env)


def inspect_group(k, pipes, ids, trace, cell, api):
    city, i, draw, mask = k
    is_bf = city == "BakersfieldCA"
    panel = "BF" if is_bf else "Main"
    if is_bf:
        weights_dir = j / "sstd2027_junction_rewrite_v12_span/study/private/weights"
        file_prefix, seed = "external", "ext-v1-draw"
    else:
        weights_dir = j / "sstd2027_before_check7_20261215/private/weights"
        file_prefix, seed = "repeat", "check7-v1-"
    cached = weights_dir / f"{file_prefix}_{city}_{i}_{draw}_{mask}.npy"
    w = api.transform(np.load(cached, allow_pickle=False))
    xy = np.asarray(cell["xy"], float)
    n = len(xy)
    hidden = set(api.draw(cell, mask, f"sstd-{seed}{draw}-20261215"))
    truth = {tuple(sorted(e)): e for e in hidden}
    graph = set(map(tuple, cell["arcs"])) - hidden
    outs = cell["outs"]
    proven = api.route_sets(n, graph, set(cell["ins"]), outs)
    tasks = [tuple(d) for d in cell["tasks"] if tuple(d) not in proven]
    u, v, dist = api.choices(xy, graph, "austin")
    menu = list(zip(u.tolist(), v.tolist()))
    assert len(menu) == len(w) and (w > 0).all()
    order = np.lexsort((v, u, dist, -w.sum(1))).tolist()
    assert order[0] == trace[0] // 2
    assert all((menu[a // 2] in truth) == bool(a % 2) for a in trace)
    real = {q: truth[menu[q]] for q in pipes}
    bottleneck = min(w[q, int(menu[q] != real[q])] for q in pipes)
    hit1 = trace[0] // 2
    if trace[0] % 2:
        graph.add(truth[menu[hit1]])

    def connects(extra):
        edges = graph.union(extra)
        return api.route_sets(n, edges, set(cell["ins"]), outs)

    target = {tasks[r] for r in ids}
    assert len(target) == len(ids) and target <= connects(real.values())
    for e in real.values():
        assert not target.intersection(connects([e]))
    used = {hit1}
    history = []
    # Inspect every pre-decision state while the two pipes are still unchecked
    # and there is enough budget to check both. Include the decision at which
    # the first of these pipes is checked. Use the recorded reply each time.
    for t in range(1, 11):
        if used.intersection(pipes):
            break
        live = [x for x in order if x not in used]
        cap = min(12 - t, 3)
        drained = api.drained(graph, outs)
        rows = api.witnesses(n, graph, [menu[x] for x in live], w[live], tasks, cap)
        restricted = [r for r in rows if tasks[r[0]][0] not in drained]
        voting = restricted or rows
        ranks, _ = api.ranking(voting, cap, 3, False)
        sel = trace[t] // 2
        index = max(ranks, key=lambda s: (ranks[s], -s)) if ranks else 0
        assert live[index] == sel, (k, t, sel, live[index])
        state = {}
        for r in ids:
            nom = [(v0, s) for d0, v0, s in rows if d0 == r]
            active = not restricted or tasks[r][0] not in drained
            chosen = False
            assert max((v0 for v0, s in nom if len(s) <= 2), default=0) >= bottleneck
            for val, s in nom:
                if len(s) == 2 and {live[e // 2] for e in s} == set(pipes):
                    assert all(
                        (menu[live[e // 2]] if e % 2 == 0 else menu[live[e // 2]][::-1])
                        == real[live[e // 2]]
                        for e in s
                    )
                    chosen = True
            direct = any(len(s) == 1 for val, s in nom)
            double = any(len(s) == 2 for val, s in nom)
            state[r] = (active, chosen, direct, double)
        pscore = [ranks.get(live.index(q), 0) for q in pipes]
        history.append((state, pscore, sel in pipes))
        used.add(sel)
        if trace[t] % 2:
            graph.add(truth[menu[sel]])
    assert history
    ct = Counter(groups=1, requests=len(ids), decisions=len(history))
    for r in ids:
        eligible = [s[r] for s, ps, ck in history if s[r][0]]
        voted = any(e[1] for e in eligible)
        first = history[0][0][r]
        ct.update(
            first_active=int(first[0]),
            first_yes=int(first[0] and first[1]),
            first_alt2=int(first[0] and not first[1] and first[3]),
            first_no2=int(first[0] and not first[1] and not first[3]),
            ever_active=int(bool(eligible)),
            ever_yes=int(voted),
            only_other2=int(bool(eligible) and not voted and any(e[3] for e in eligible)),
            never_two=int(bool(eligible) and not any(e[3] for e in eligible)),
        )
    ct.update(
        never_active_group=int(not ct["ever_active"]),
        no_vote_group=int(not ct["ever_yes"]),
        active_no_vote_group=int(ct["ever_active"] > 0 and not ct["ever_yes"]),
        first_neither=int(not any(history[0][1])),
        never_either=int(not any(any(ps) for _, ps, _ in history)),
        first_both=int(all(history[0][1])),
        ever_both=int(any(all(ps) for _, ps, _ in history)),
    )
    return panel, ct


def audit_shared_search(api, cells):
    """Count layer scans implied by the stored input lists; do not time or rerun any planner."""
    import csv
    import io

    records = {tuple(k): arms for k, arms in gz("filter18/timing.gz")}
    assert len(records) == 288
    timed = defaultdict(list)
    totals = Counter()
    seen = set()
    for cell_id, _, maps in gz("filter18/panels.gz"):
        for key, stored, fallback, counts, _ in maps:
            k = tuple(key)
            if k not in records:
                continue
            assert k not in seen and key[:2] == cell_id
            seen.add(k)
            city, index, draw, mask = k
            cell = cells[city, index]
            codes, _ = records[k]["I3F"]
            assert len(codes) == len({code // 2 for code in codes}) == 12
            assert codes == stored["I3F"][0] and len(fallback["I3F"]) == 6
            for name, (actions, ns) in records[k].items():
                assert len(ns) == 6 and min(ns) > 0 and actions[:6] == codes[:6]
                timed[name].extend(ns)
            n = len(cell["xy"])
            ins, outs = set(cell["ins"]), cell["outs"]
            hidden = set(api.draw(cell, mask, f"sstd-check7-v1-{draw}-20261215"))
            truth = {tuple(sorted(arc)): arc for arc in hidden}
            graph = set(map(tuple, cell["arcs"])) - hidden
            uv = api.choices(np.asarray(cell["xy"], float), graph, "austin")
            menu = list(zip(uv[0].tolist(), uv[1].tolist()))
            proven = api.route_sets(n, graph, ins, outs)
            tasks = [tuple(d) for d in cell["tasks"] if tuple(d) not in proven]
            for t, code in enumerate(codes):
                if t >= 6:
                    cap = min(3, 12 - t)
                    comp, _, _ = api.components(n, graph)
                    connected = api.drained(graph, outs)
                    active = [d for d in tasks if d[0] not in connected]
                    reached = api.route_sets(n, graph, ins, outs)
                    pending = [d for d in tasks if d not in reached]
                    if t == 6:
                        assert len(active) == counts[0][0] and len(pending) == sum(
                            row[0] for row in counts
                        )
                    # On fallback the implementation passes sc.tasks. Already proved
                    # requests have B0=1 and zero votes. Also count the pending-only form.
                    flag = fallback["I3F"][t - 6]
                    assert flag in (0, 1)
                    totals.update(decisions=1, fallback=flag)
                    for subset in [active] + ([tasks] if flag else []):
                        current = [d for d in subset if d not in reached]
                        num = len({int(comp[o]) for s, o in subset})
                        valid = len({int(comp[o]) for s, o in current})
                        totals.update(
                            calls=len(subset),
                            groups=num,
                            per_request=cap * len(subset),
                            by_outlet=cap * num,
                            pending_calls=cap * len(current),
                            pending_groups=cap * valid,
                            separate_outlets=cap * len({o for s, o in subset}),
                        )
                arc = truth.get(menu[code // 2])
                assert int(arc is not None) == code % 2
                if arc is not None:
                    graph.add(arc)
            done = api.route_sets(n, graph, ins, outs)
            assert {i for i, d in enumerate(tasks) if d in done} == {
                i for i, _ in stored["I3F"][1]
            }
    assert len(seen) == 288 and totals["decisions"] == 1728
    assert (totals["per_request"], totals["by_outlet"], totals["fallback"]) == (
        520859,
        47947,
        152,
    )
    assert (totals["pending_calls"], totals["pending_groups"]) == (520223, 47916)
    assert totals["by_outlet"] == totals["separate_outlets"]
    summary = csv.DictReader(io.StringIO(z.read("filter18/timing.csv").decode("utf-8-sig")))
    for row in summary:
        name = row["method"]
        assert len(timed[name]) == int(row["n"]) == totals["decisions"]
        q = np.percentile(np.asarray(timed[name]) / 1e6, [50, 95])
        assert np.allclose(q, [float(row["median_ms"]), float(row["p95_ms"])], rtol=0, atol=1e-8)
        print(name, "recorded decision ms (median, p95)", q.tolist())
    print("I3F layer scans, checks 7-12, including fallback", dict(totals))
    print("PASS 288 timed histories and 1728 decisions. Counts are layer passes, not speedups.")


def audit_gap_patterns(api, cells):
    """Partition recorded proofs by true residual paths at the common first reply."""
    from collections import deque

    def data():
        a = {
            tuple(k): v["1"]["I3_d0"][:2] for k, v, *_ in gz("joint19/independent_paths.json.gz")
        }
        assert len(a) == 12904
        for key, v in gz("joint19/full19.gz"):
            yield tuple(key), [v[x][:2] for x in ("A2F", "I2F", "A3F")] + [a.pop(tuple(key))]
        assert not a

    def classify(n, graph, unknown, tasks):
        # 0–1 distances to each outlet; maximal run of 3 hidden arcs
        # may be preceded and followed by any verified arcs.
        pred = [[] for _ in range(n)]
        for u, v in graph:
            pred[v].append((u, 0))
        for u, v in unknown:
            pred[v].append((u, 1))
        by_outlet = defaultdict(list)
        for i, (s, o) in enumerate(tasks):
            by_outlet[o].append((i, s))
        labels = [None] * len(tasks)
        for o, group in by_outlet.items():
            dist = [n + 1] * n
            dist[o] = 0
            todo = deque([o])
            while todo:
                v = todo.popleft()
                for u, w in pred[v]:
                    if dist[u] > dist[v] + w:
                        dist[u] = dist[v] + w
                        (todo.append if w else todo.appendleft)(u)
            frontier = {v for v, d in enumerate(dist) if d == 0}
            for _ in range(3):
                frontier = {u for v in frontier for u, w in pred[v] if w}
            adjacent = set(frontier)
            while frontier:
                v = frontier.pop()
                for u, w in pred[v]:
                    if not w and u not in adjacent:
                        adjacent.add(u)
                        frontier.add(u)
            for i, s in group:
                labels[i] = (
                    ("run3" if s in adjacent else "split3")
                    if dist[s] == 3
                    else (
                        "unavailable"
                        if dist[s] > 11 or dist[s] > n
                        else ("4-11" if dist[s] > 3 else str(dist[s]))
                    )
                )
        return labels

    def forward_check(graph, unknown, tasks, labels):
        # Independent forward reachability for all costs up to three, including
        # an explicit test of three consecutive gaps after any verified prefix.
        edges = defaultdict(set)
        gaps = defaultdict(set)
        for u, v in graph:
            edges[u].add(v)
        for u, v in unknown:
            gaps[u].add(v)

        def closure(front):
            done = set(front)
            stack = list(front)
            while stack:
                for v in edges[stack.pop()]:
                    if v not in done:
                        stack.append(v)
                        done.add(v)
            return done

        def advance(old):
            return {v for u in old for v in gaps[u]}

        cached = {}
        for (s, o), tag in zip(tasks, labels, strict=True):
            if s not in cached:
                layers = [closure({s})]
                adjacent = layers[0]
                for _ in range(3):
                    adjacent = advance(adjacent)
                    layers.append(closure(advance(layers[-1])))
                cached[s] = layers, closure(adjacent)
            layers, triple = cached[s]
            depth = next((d for d in range(4) if o in layers[d]), 4)
            if depth == 4:
                assert tag in ("4-11", "unavailable")
            else:
                assert tag == (
                    str(depth) if depth <= 2 else ("run3" if o in triple else "split3")
                )

    keys = Counter()
    events = defaultdict(Counter)
    for k, arms in data():
        city, index, draw, mask = k
        cell = cells[city, index]
        bf = city == "BakersfieldCA"
        panel = "BF" if bf else "Main"
        seed = "ext-v1-draw" if bf else "check7-v1-"
        n = len(cell["xy"])
        hidden = set(api.draw(cell, mask, f"sstd-{seed}{draw}-20261215"))
        truth = {tuple(sorted(e)): e for e in hidden}
        graph = set(map(tuple, cell["arcs"])) - hidden
        ins, outs = set(cell["ins"]), cell["outs"]
        initial = api.route_sets(n, graph, ins, outs)
        tasks = [tuple(d) for d in cell["tasks"] if tuple(d) not in initial]
        uv = api.choices(np.asarray(cell["xy"], float), graph, "austin")
        menu = list(zip(uv[0].tolist(), uv[1].tolist()))
        first = arms[0][0][0]
        assert all(tr[0] == first for tr, _ in arms)
        if first % 2:
            graph.add(truth[menu[first // 2]])
        available = {truth[q] for q in truth.keys() & set(menu)} - graph
        labels = classify(n, graph, available, tasks)
        assert labels.count(None) == 0
        forward_check(graph, available, tasks, labels)
        keys[panel] += 1
        for tag, cnt in Counter(labels).items():
            events[panel, tag]["requests"] += cnt
        for arm, (trace, proofs) in zip(("A2F", "I2F", "A3F", "I3F"), arms):
            assert len(trace) == len({q // 2 for q in trace}) == 12
            assert all((menu[q // 2] in truth) == bool(q % 2) for q in trace)
            last = graph | {truth[menu[q // 2]] for q in trace if q % 2}
            reached = api.route_sets(n, last, ins, outs)
            assert {i for i, _ in proofs} == {i for i, d in enumerate(tasks) if d in reached}
            for i, masks in proofs:
                assert labels[i] != "unavailable"
                events[panel, labels[i]][arm] += 1
                if labels[i] == "split3":
                    events[city, "triple"][arm] += 1
    assert keys == {"Main": 7144, "BF": 5760}
    for pair, ct in sorted(events.items()):
        a, i, b, x = [ct[arm] for arm in ("A2F", "I2F", "A3F", "I3F")]
        print(pair, ct["requests"], a, i, b, x, "interaction", x - i - b + a)

    expected = {
        "Main": ([56948, 57297, 57148, 57744], [-79, 24, 39, 101, 162]),
        "BF": ([23263, 23542, 23596, 24252], [-33, -10, 112, 47, 261]),
    }
    for site, (totals, expected_terms) in expected.items():
        names = ["0", "1", "2", "run3", "split3", "4-11", "unavailable"]
        cells_by_group = [events[site, tag] for tag in names]
        assert [
            sum(ct[arm] for ct in cells_by_group) for arm in ("A2F", "I2F", "A3F", "I3F")
        ] == totals
        terms = [ct["I3F"] - ct["I2F"] - ct["A3F"] + ct["A2F"] for ct in cells_by_group]
        assert terms == [0, *expected_terms, 0]
        print(
            site,
            "factorial interaction by residual class (0, 1, 2, run3, split3, 4-11, unavailable)",
            terms,
            "total",
            sum(terms),
        )
    print(
        "PASS two independent geometry checks on 12904 common first replies, including 51616 final proof sets."
    )


api = load_functions()
cells = local_cells()
audit_shared_search(api, cells)
audit_gap_patterns(api, cells)
result = defaultdict(Counter)
for k, pipes, ids, trace in audit:
    panel, ct = inspect_group(k, pipes, ids, trace, cells[tuple(k[:2])], api)
    result[panel].update(ct)

for panel, ct in result.items():
    print("I3F votes for TF-only groups", panel, dict(ct))
    assert (
        ct["requests"],
        ct["ever_active"],
        ct["ever_yes"],
        ct["only_other2"],
        ct["never_two"],
    ) == {"Main": (285, 284, 209, 56, 19), "BF": (114, 114, 56, 39, 19)}[panel]
    assert ct["ever_active"] == ct["ever_yes"] + ct["only_other2"] + ct["never_two"]
    assert ct["never_either"] == {"Main": 0, "BF": 2}[panel]
z.close()
print(
    "PASS snapshots, fixed weights, true directions, and recorded I3F choices while both gaps are available."
)
