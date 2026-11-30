"""Freeze and run the small factor-endpoint comparison defined in verifier_protocol.md."""
import argparse
from collections import Counter, defaultdict
import csv
import gzip
import json
from pathlib import Path
import random
from statistics import median
import subprocess
import sys
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'sieve_norm'))
import a4_pair_compare as bridge

METHODS = bridge.NAMES
PANELS = {
    'family': ('panel_inputs.tsv', 'panel-check.json'),
    'root': ('root_panel_inputs.tsv', 'root_panel-check.json'),
}
PREFIX = HERE / 'verifier_'
ROTATIONS = 7
DRAWS = 5000
ARM = SimpleNamespace(base=bridge.BASE, out=bridge.OUT)


def output(name):
    return HERE / (PREFIX.name + name)


def read_pairs():
    cases, warm = [], []
    factors, products = set(), set()
    for panel, (inputs, receipt) in PANELS.items():
        info = json.loads((HERE / receipt).read_text())
        assert bridge.sha(HERE / inputs) == info['inputs']
        with (HERE / inputs).open() as f:
            counts = Counter()
            for row in csv.DictReader(f, delimiter='\t'):
                p, q, n = (int(row[k], 16) for k in ('p_hex', 'q_hex', 'n_hex'))
                w = int(row['bits'])
                assert w in (198, 202, 206) and 0 < p < q and p * q == n
                assert p.bit_length() == q.bit_length() == w // 2 and n.bit_length() == w
                assert n not in products and not {p,q}.intersection(factors)
                products.add(n)
                factors.update((p, q))
                counts[row['group'], w, row['seed']] += 1
                assert row['group'] in ('balanced', 'warm')
                (cases if row['group'] == 'balanced' else warm).append(dict(panel=panel, **row))
        assert len(counts) == 12
        assert all(c == (3 if key[0] == 'balanced' else 1) for key, c in counts.items())
    assert len(cases) == 36 and len(warm) == 12 and len(factors) == 96
    return cases, warm


def build_pins():
    manifest = json.loads((ARM.out / 'manifest.json').read_text())
    approved = json.loads((bridge.HERE / 'a4_pair_pins.json').read_text())
    assert manifest['revision'] == approved['revision']
    assert manifest['release_hash_matches_archive']
    names = [ARM.base / ('liba4pair' + bridge.EXT), ARM.out / ('liba4default' + bridge.EXT),
             ARM.out / ('timer' + bridge.EXT)]
    for path in names:
        actual = bridge.sha(path)
        assert actual == manifest['pins'][str(path)] == approved['pins'][str(path)]
    tool = 'otool' if sys.platform == 'darwin' else 'ldd'
    dumps = {p.name: subprocess.check_output([tool, *(['-L'] if tool == 'otool' else []), str(p)], text=True)
             for p in names}
    linked = [[w for w in value.split() if w.startswith('/') and '/libgmp.' in w] for value in dumps.values()]
    assert all(len(entry) == 1 for entry in linked) and len({entry[0] for entry in linked}) == 1
    gmp = Path(linked[0][0]).resolve(strict=True)
    return dict(revision=manifest['revision'], binaries={p.name: bridge.sha(p) for p in names},
                gmp=str(gmp), gmp_sha256=bridge.sha(gmp), linkage=dumps,
                builder_manifest_sha256=bridge.sha(ARM.out / 'manifest.json'))


def freeze():
    cases, warm = read_pairs()
    files = [Path(__file__), output('protocol.md')]
    files.extend(HERE / name for pair in PANELS.values() for name in pair)
    return dict(measured_pairs=len(cases), warm_pairs=len(warm), rotations=ROTATIONS,
                bootstrap_draws=DRAWS, files={f.name: bridge.sha(f) for f in files}, **build_pins())


def run():
    assert freeze() == json.loads(output('pins.json').read_text())
    cases, warm = read_pairs()
    call = bridge.open_methods(ARM)
    rows, control = [], []

    def record(kind, method, p, q, expected):
        pv, qv, elapsed = call(method, p, q)
        control.append(dict(kind=kind, method=method, p_hex=p, q_hex=q,
                            p_status=pv, q_status=qv, pair_ns=elapsed))
        if pv not in expected or qv not in expected:
            bridge.save(output('controls.tsv'), control)
            raise ValueError((kind, method, p, q, pv, qv))

    for method in METHODS:
        record('tiny_prime', method, '2', '61', {1})
        record('tiny_composite', method, '9', 'f', {0})
    for row in warm:
        for method in METHODS:
            record('warm_prime', method, row['p_hex'], row['q_hex'], {1, 2})
    for rotation in range(ROTATIONS):
        order = cases.copy()
        random.Random(f'family-yield/a4-verifier/{rotation}').shuffle(order)
        methods = METHODS if rotation % 2 == 0 else tuple(reversed(METHODS))
        for i, row in enumerate(order):
            start = (rotation + i) % 4
            for pos, method in enumerate(methods[start:] + methods[:start]):
                pv, qv, elapsed = call(method, row['p_hex'], row['q_hex'])
                rows.append(dict(**row, rotation=rotation, case_order=i, slot=pos, method=method,
                                 p_status=pv, q_status=qv, pair_ns=elapsed))
    bridge.save(output('calls.tsv.gz'), rows)
    assert all(r[k] in (1, 2) for r in rows for k in ('p_status', 'q_status'))
    for a, b in zip(cases[::2], cases[1::2]):
        for method in METHODS:
            record('panel_composite', method, a['n_hex'], b['n_hex'], {0})
    bridge.save(output('controls.tsv'), control)


def analyze():
    cases, warm = read_pairs()
    expected = {r['n_hex']:r for r in cases}
    with gzip.open(output('calls.tsv.gz'), 'rt') as f:
        raw = list(csv.DictReader(f, delimiter='\t'))
    with output('controls.tsv').open() as f:
        controls = list(csv.DictReader(f, delimiter='\t'))
    for method in METHODS:
        by_kind = defaultdict(list)
        for r in controls:
            if r['method'] == method:
                by_kind[r['kind']].extend((r['p_hex'], r['q_hex']))
                allowed = {'tiny_prime': {'1'}, 'tiny_composite': {'0'}, 'warm_prime': {'1','2'},
                           'panel_composite': {'0'}}[r['kind']]
                assert r['p_status'] in allowed and r['q_status'] in allowed
        assert sorted(by_kind['panel_composite']) == sorted(expected)
        assert sorted(by_kind['warm_prime']) == sorted(r[k] for r in warm for k in ('p_hex','q_hex'))
        assert by_kind['tiny_prime'] == ['2','61'] and by_kind['tiny_composite'] == ['9','f']
    assert len(raw) == len(cases) * len(METHODS) * ROTATIONS
    groups = defaultdict(dict)
    slots = Counter()
    for r in raw:
        case = expected[r['n_hex']]
        assert all(r[k] == v for k, v in case.items())
        assert r['p_status'] in ('1','2') and r['q_status'] in ('1','2') and int(r['pair_ns']) > 0
        by_round = groups[r['n_hex'], r['method']]
        i = int(r['rotation'])
        assert 0 <= i < ROTATIONS and i not in by_round
        by_round[i] = int(r['pair_ns'])
        slots[i,r['method'],r['slot']] += 1
    assert len(slots) == ROTATIONS * 16 and set(slots.values()) == {9}
    assert len(groups) == len(cases) * len(METHODS) and all(len(v) == ROTATIONS for v in groups.values())
    tests = [('all','all'), ('family','all'), ('root','all')]
    tests.extend(('all', str(w)) for w in (198,202,206))
    result = []
    for panel, width in tests:
        strata = defaultdict(list)
        cohort = set()
        for case in cases:
            if panel not in ('all',case['panel']) or width not in ('all',case['bits']):
                continue
            key = case['n_hex']
            cohort.add(key)
            strata[case['panel'],case['seed'],case['bits']].append(
                [median(groups[key,m].values()) for m in METHODS])
        assert set(map(len,strata.values())) == {3}
        totals = [sum(c[i] for st in strata.values() for c in st) for i in range(4)]
        rand = random.Random(f'family-yield/verifier-ci/{panel}/{width}')
        samples = [[] for _ in METHODS]
        for _ in range(DRAWS):
            draw = [rand.choice(st) for st in strata.values() for _ in st]
            sums = list(map(sum,zip(*draw)))
            for i in range(4):
                samples[i].append(sums[i] / sums[0])
        for i, method in enumerate(METHODS):
            scores = sorted(samples[i])
            counted = Counter(r[k] for r in raw if r['n_hex'] in cohort and r['method'] == method
                              for k in ('p_status','q_status'))
            result.append(dict(panel=panel, bits=width, method=method, pairs=len(cohort),
                               ns_mean_pair_median=round(totals[i]/len(cohort),3),
                               ratio_to_prime_first=round(totals[i]/totals[0],6),
                               paired_lo=round(scores[DRAWS//40-1],6), paired_hi=round(scores[-(DRAWS//40)],6),
                               exact=counted['1'], probable=counted['2']))
    bridge.save(output('summary.tsv'), result)
    for row in result[:4]:
        print(row)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('freeze','run','analyze'))
    a = parser.parse_args()
    if a.action == 'freeze':
        text = json.dumps(freeze(), indent=2)+'\n'
        path = output('pins.json')
        if path.exists() and path.read_text() != text:
            raise ValueError('A different freeze receipt is already present')
        path.write_text(text)
    elif a.action == 'run':
        run()
    else:
        analyze()
