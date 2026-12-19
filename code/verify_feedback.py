"""Recount the I3F feedback comparisons in Section 5.5 using archived records only.

Usage: python -B verify_feedback.py /path/to/Evidence.zip /path/to/I3F_controls.zip
No planner, model, map reconstruction, bootstrap or network connection is used.
The six-shared-check subset is retrospective, defined by Adaptive's proofs.
Request identifiers are local to one (register, cell, draw, pattern) key.
"""
import argparse
import gzip
import hashlib
import json
from collections import Counter
from pathlib import Path
from zipfile import ZipFile

ARMS = ("once", "blind", "adaptive")
MAIN = {"Chesterfield", "ElPasoCounty", "Baytown"}
PANELS = ("Main", "Bakersfield")
TRACES = "feedback.json.gz"
SUPPORTS = "joint19/independent_paths.json.gz"
DIGESTS = {
    TRACES: "74998f10a3b67e777f9a135692171c41630b9059fb9ce811b7fb283e6d689555",
    SUPPORTS: "acf8dedae4567ac1a5b01633413b3be6c2414375190c177918864dc724ff3f49",
}


def records(archive, member):
    with ZipFile(archive) as z:
        raw = z.read(member)
    digest = hashlib.sha256(raw).hexdigest()
    if digest != DIGESTS[member]:
        raise ValueError(f"Unexpected input {member} sha256={digest}")
    print(f"{member} sha256={digest}")
    return json.loads(gzip.decompress(raw))


def paired_requests(trace, items, prefix_count):
    """Require both checks 7 and 8 on EVERY support available by check 8.

    Support bits index hits in chronological order, not paid check numbers.
    Each support is an inclusion-minimal set of hits sufficient for one proof.
    A proof using checks 1..8 and omitting either pipe would contain a minimal
    support omitting it. Later alternative paths cannot change eligibility.
    """
    hits = [step for step, code in enumerate(trace, 1) if code % 2]
    paired = set()
    proved_by_six = 0
    for request, masks in items:
        assert masks and all(0 < mask < (1 << len(hits)) for mask in masks)
        supports = [
            {step for i, step in enumerate(hits) if mask & (1 << i)}
            for mask in masks
        ]
        proved_by_six += any(max(s) <= 6 for s in supports)
        available = [s for s in supports if max(s) <= 8]
        if available and all({7, 8} <= s for s in available):
            # Check 8 is necessary, so no proof existed by check 7.
            paired.add(request)
    assert proved_by_six == prefix_count
    return paired


def collect(row, shared, reference, total):
    """Pair all choices within a map. Code = 2 * candidate index + hit bit."""
    panel_row = row[str(shared)]
    trace, items = reference[:2]
    assert panel_row["adaptive"] == [trace, sorted(i for i, _ in items)], row["key"]
    proofs = {}
    choices = {}
    outcomes = {}
    total["maps"] += 1
    for arm in ARMS:
        codes, ids = panel_row[arm]
        choices[arm] = [code // 2 for code in codes]
        assert len(codes) == len(set(choices[arm])) == 12
        assert codes[:shared + 1] == trace[:shared + 1]
        for code in codes:
            assert outcomes.setdefault(code // 2, code % 2) == code % 2
        proofs[arm] = set(ids)
        assert ids == sorted(proofs[arm]) and all(0 <= i < row["pending"] for i in ids)
        total[arm] += len(ids)
        total[arm + "_hits"] += sum(code % 2 for code in codes)
    if shared != 6:
        return

    hit = bool(trace[6] % 2)
    changed = choices["adaptive"][7] != choices["blind"][7]
    total["hit7" if hit else "miss7"] += 1
    total["changed_hit" if hit else "changed_miss"] += changed
    paired = paired_requests(trace, items, panel_row["prefix"])
    assert paired <= proofs["adaptive"]
    if paired:
        assert hit and trace[7] % 2
        total["paired_maps"] += 1
    for arm in ARMS:
        # Recovery is by final request ID, irrespective of route or order.
        total[arm + "_paired"] += len(proofs[arm] & paired)
        total[arm + "_other"] += len(proofs[arm] - paired)
        # Separate map-level check of whether the same pipe was selected.
        if paired and choices["adaptive"][7] in choices[arm][7:]:
            assert paired <= proofs[arm]
            total[arm + "_same_pipe"] += 1
    if row["key"] == ["Baytown", 41, 2, "random"]:
        assert len(paired) == 6 and not paired & (proofs["once"] | proofs["blind"])
        assert [len(proofs[a]) for a in ARMS] == [26, 26, 30]


def report(panel, shared, s):
    print(f"{panel}, shared={shared}, maps={s['maps']}")
    for arm in ARMS:
        print(f"  {arm}: proofs={s[arm]}, hits={s[arm + '_hits']}")
    print(f"  Adaptive - Once={s['adaptive'] - s['once']}, "
          f"Adaptive - Blind={s['adaptive'] - s['blind']}")
    if shared != 6:
        return
    assert s["hit7"] + s["miss7"] == s["maps"]
    print(f"  Different eighth choice (Adaptive vs Blind): "
          f"miss7 {s['changed_miss']}/{s['miss7']}, "
          f"hit7 {s['changed_hit']}/{s['hit7']} ({s['changed_hit']/s['hit7']:.2%})")
    print(f"  Both checks required by check 8: {s['adaptive_paired']} requests "
          f"on {s['paired_maps']} maps")
    for arm in ARMS:
        assert s[arm] == s[arm + "_paired"] + s[arm + "_other"]
        print(f"  {arm}: proved by 12 in subset={s[arm + '_paired']}, "
              f"outside subset={s[arm + '_other']}, "
              f"maps checking Adaptive's eighth pair by 12={s[arm + '_same_pipe']}")
    gap = s["once"] - s["blind"]
    inside = s["once_paired"] - s["blind_paired"]
    outside = s["once_other"] - s["blind_other"]
    assert inside + outside == gap
    print(f"  Once - Blind: {inside} in subset + {outside} elsewhere = {gap} overall")


def main():
    if not __debug__:
        raise RuntimeError("Run without -O to enable consistency checks.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("controls", type=Path)
    args = parser.parse_args()
    controls = records(args.controls, TRACES)
    by_key = {tuple(row["key"]): row for row in controls}
    assert len(by_key) == len(controls) == 12904
    stats = {(p, n): Counter() for p in PANELS for n in (1, 6)}
    for key, plans in records(args.evidence, SUPPORTS):
        row = by_key.pop(tuple(key))  # Require a one-to-one join.
        assert key[0] in MAIN | {"BakersfieldCA"}
        panel = "Main" if key[0] in MAIN else "Bakersfield"
        for n in (1, 6):
            collect(row, n, plans[str(n)]["I3_d0"], stats[panel, n])
    assert not by_key

    # Manuscript comparison targets, separate from counting and selection.
    for (panel, n), counts in stats.items():
        report(panel, n, counts)
    columns = ("maps", "miss7", "changed_miss", "hit7", "changed_hit",
               "paired_maps", "adaptive_paired", "once_paired", "blind_paired")
    assert tuple(stats["Main", 6][k] for k in columns) == (
        7144, 3869, 0, 3275, 1280, 774, 1473, 1004, 70)
    assert tuple(stats["Bakersfield", 6][k] for k in columns) == (
        5760, 3497, 0, 2263, 1306, 566, 883, 770, 88)
    assert [tuple(s[a] for a in ARMS) for s in stats.values()] == [
        (49707, 42492, 57744), (53474, 51813, 57414),
        (17942, 12187, 24252), (21106, 19634, 23858)]
    print("PASS Section 5.5 I3F totals, shared choices, feedback and paired requests.")


if __name__ == "__main__":
    main()
