"""Recount Table 9 and the post hoc I3F vs. T breakdown in Section 5.7.

Usage: python -B -X utf8 code/verify_austin.py data/Evidence.zip
Requires Python 3.12 and NumPy. No GIS files or prediction model needed.
"""
from pathlib import Path
import argparse
import gzip
import hashlib
import json
import random
import zipfile

import numpy as np


DIGEST = 'd42a7fef84a6a6aec788c4e23ee365d041ece4efb2375c5446d5a8c22f244bf3'
ARMS = ('H', 'X', 'T', 'A3', 'I3', 'I3F')
# Column order: I3F minus T on requests requiring 1, 2, or >=3 further
# hits after the common prefix in the given setting.
EXPECTED = {'R1': (-25, -1, 46), 'F1': (-25, 0, 54),
            'F6': (-24, 1, 12), 'R6': (-36, -8, 10)}


def get_inputs(path):
    assert hashlib.sha256(path.read_bytes()).hexdigest() == DIGEST
    with zipfile.ZipFile(path) as z:
        def load(name):
            return json.loads(gzip.decompress(z.read(name)))
        return (load('austin14/controls.gz'), load('austin14/planners.gz'),
                load('austin16/adj.gz'), load('filter18/austin.gz'))


def main(path):
    ctl, planners, adjacent, filtered = get_inputs(path)
    assert len(ctl) == len(planners) == len(adjacent) == len(filtered) == 587
    assert sum(c['tasks'] for c in ctl) == 53433
    initial = [span for c in ctl for _, k, span in c['initial'] if k == 2]
    assert (len(initial), sum(x > 0 for x in initial)) == (396, 6)
    print('Initially two hits:', len(initial), 'separated:', sum(x > 0 for x in initial))

    # Block IDs, resampling order and denominator follow austin16/recount16.py.
    blocks = np.array([c['block'] for c in ctl])
    sizes = np.bincount(blocks)
    assert len(sizes) == 209 and min(sizes) > 0
    rng = random.Random(20261214)
    samples = np.array([np.bincount(rng.choices(range(209), k=209), minlength=209)
                        for _ in range(10000)], dtype=np.int64)
    denom = samples @ sizes
    rows = (Path(__file__).resolve().parents[1] / 'results' / 'tables' / 'rows_dates.tex')
    rows = rows.read_text(encoding='utf-8').splitlines()
    print('Table 9 W/T/L: I3F vs I3. Exploratory breakdown: I3F minus T.')
    print('587 cells, 209 blocks, 10,000 paired draws, seed 20261214. Pointwise 95% CIs.')
    for mode, printed in zip(EXPECTED, rows, strict=True):
        n = int(mode[-1])
        changes = [0, 0]
        counts = []
        margins = np.zeros(3, dtype=int)
        # The archive producers store all four streams in the same ordered cells.
        # The first filtered field contains inlet counts, not identifiers.
        for c, p, a, (_, f) in zip(ctl, planners, adjacent, filtered, strict=True):
            arms = {**c[mode], **p[mode], **a[mode], 'I3F': f[mode]}
            prefix = arms['H'][0][:n]
            cost = {j: k for j, k, _ in arms['gaps']}
            already = {j for j, k in cost.items() if k == 0}
            seen, ids = {}, {}
            for arm in ARMS:
                codes, supports, _ = arms[arm]
                assert codes[:n] == prefix
                assert len(codes) == len({v // 2 for v in codes}) == 12
                for v in codes:
                    assert 0 <= v // 2 < c['menu'] and seen.setdefault(v // 2, v) == v
                ids[arm] = set(dict(supports))
                assert len(ids[arm]) == len(supports)
                assert already <= ids[arm] <= cost.keys()
                before = sum(v % 2 for v in prefix)
                total = sum(v % 2 for v in codes)
                for j, witnesses in supports:
                    assert 0 <= j < c['tasks'] and witnesses
                    assert all(0 < w < 1 << total and (w >> before).bit_count() >= cost[j]
                               for w in witnesses)
                    assert (min(witnesses) < 1 << before) == (j in already)
            counts.append([len(ids[arm]) for arm in ARMS])
            changes[0] += arms['I3'][0] != arms['A3'][0]
            changes[1] += ids['I3'] != ids['A3']
            # Common proofs cancel. Count exclusive proof IDs within this cell only.
            for own, other, sign in [('I3F', 'T', 1), ('T', 'I3F', -1)]:
                for j in ids[own] - ids[other]:
                    assert cost[j] > 0
                    margins[min(cost[j], 3) - 1] += sign
        x = np.array(counts)
        win = x[:, -1] - x[:, -2]  # Table 9 compares I3F to I3 here.
        wtl = '/'.join(str(np.count_nonzero(v)) for v in (win > 0, win == 0, win < 0))
        fields = [s.strip() for s in printed.rstrip(' \\').split('&')]
        label = 'Refresh' if mode[0] == 'R' else 'Fixed'
        assert fields == [label, str(n), *map(str, x.sum(axis=0)), wtl]
        if mode == 'R1':
            assert changes == [154, 5]
            print('I3 vs A3 changed check sequences and proof sets:', changes)
        d = x[:, -1] - x[:, 2]  # Separate exploratory contrast: I3F vs T.
        assert tuple(margins) == EXPECTED[mode] and d.sum() == margins.sum()
        rates = 100 * (samples @ np.bincount(blocks, weights=d)) / denom
        lo, hi = np.percentile(rates, [2.5, 97.5])
        assert lo <= 0 <= hi
        print(f'{label} {n} shared | W/T/L {wtl} | 1/2/3+ {margins.tolist()}'
              f' | 1-2 {margins[:2].sum():+d} | 3+ {margins[2]:+d} | I3F-T {d.sum():+d}'
              f' | per 100 cells {100*d.mean():.6f} [{lo:.6f}, {hi:.6f}]')
    print('PASS Table 9, all four paired contrasts and remaining-hit groups.')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Run without -O to keep all checks enabled.')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('evidence', type=Path)
    main(parser.parse_args().evidence)
