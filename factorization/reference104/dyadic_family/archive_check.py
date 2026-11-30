"""Verify archived calls, proof labels, A4 pins and published timing point estimates."""
import argparse
from collections import Counter, defaultdict
import csv
import ctypes
from hashlib import sha256
import io
import json
from pathlib import Path
from runpy import run_path
from statistics import mean, median

from measure import A4, ENGINE, HERE, read
from study_setup import Cert, PARI

WIDTHS = (72, 80, 96, 104, 120, 128)
FALLBACK = {'sieve', 'general_rescue'}
STAGES = dict(power='cross1', anchor='cross4', unique='negdedup', extend='negrefill',
              ordinary='negoriginal', positive='negpositive', negative='negnegative', choice='negchoice',
              kleinjung='smallkmpqs', yafu='smallauto')
STAGES.update({'prime-square': 'cross12', 'odd-anchor': 'negfixed'})


def check(ok, context):
    if not ok:
        raise ValueError(context)


def digest(data):
    return sha256(data).hexdigest()


def serialized(rows):
    stream = io.StringIO()
    writer = csv.DictWriter(stream, rows[0].keys(), delimiter='\t', lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode()


def read_labels():
    seen, primes, panels = set(), set(), {}
    for path in [HERE / 'inputs.tsv', *sorted(HERE.rglob('signed_inputs.tsv'))]:
        rows = read(path)
        for row in rows:
            n, p, q = (int(row[key], 16) for key in ('n_hex', 'p_hex', 'q_hex'))
            bits, shape = int(row['bits']), row['shape']
            small = bits // (2 if shape == 'balanced' else 3)
            check(shape in ('balanced', 'third') and 1 < p < q and p*q == n and n not in seen
                  and n.bit_length() == bits and p.bit_length() == small and q.bit_length() == bits-small,
                  (path, row))
            if 'group' in row:
                group, k, i = row['group'], int(row['signed_k']), int(row['id'])
                check(shape == 'balanced' and row['panel'] == 'holdout' and
                      ((group == 'negative' and i >= 96 and k < 0) or
                       (group == 'unconditional' and 0 <= i < 24 and k != 0)), (path, row))
            seen.add(n)
            primes.update((p, q))
        if 'group' in rows[0]:
            counts = Counter((int(r['bits']), r['group']) for r in rows)
            required = {(b, g): c for b in (80,96,120,128) for g,c in [('negative',12),('unconditional',24)]}
        else:
            counts = Counter((int(r['bits']), r['shape'], r['panel']) for r in rows)
            required = {(b,s,g): c for b in WIDTHS for s in ('balanced','third')
                        for g,c in [('warm',1),('train',8),('holdout',12)]}
        check(counts == required, ('incomplete manifest', path))
        panels[path] = rows
    return panels, primes


def plan(path, panels, pins):
    parts = path.name.removesuffix('.tsv.gz').split('-')
    tag, main = parts[0], panels[HERE/'inputs.tsv']
    workers = parts[-1]
    rounds = 6
    if tag in ('first', 'replica'):
        part = parts[-1]
        labels = panels[(HERE if tag == 'first' else HERE/'replication')/'signed_inputs.tsv']
        rows = [r for r in labels if r['group'] == part]
        source, arms = (part+'.tsv', serialized(rows)), 'balanced0 balanced3 sieve kleinjung yafu'.split()
    elif tag in ('sign', 'compare'):
        part = parts[1]
        if part == 'original':
            rows = [r for r in main if r['panel'] == 'holdout']
            source = ('inputs.tsv', (HERE/'inputs.tsv').read_bytes())
        else:
            rows = [r for r in panels[path.parent/'signed_inputs.tsv'] if r['group'] == part]
            source = (part+'.tsv', serialized(rows))
        if tag == 'sign':
            arms = [f'm{m}-{workers}' for m in range(4)]
        else:
            arms = 'balanced0 balanced3 general0 general3'.split()
            arms += ('stock1 sieve msiqs1 flint1 parifactor1' if workers == '1' else 'stock2 sieve2').split()
            for name in ('general', 'balanced'):
                if any(p.endswith(f'/{name}/m4/retained.dylib') for p in pins):
                    arms.append('fused_'+name)
    else:
        tag, part, suffix = parts
        check(suffix == 'calls' and part in ('train','holdout'), path)
        rounds = 4 if part == 'train' else 6
        rows = [r for r in main if r['panel'] == part and (tag != 'signed' or int(r['bits']) <= 96)]
        source = ('inputs.tsv', (HERE/'inputs.tsv').read_bytes())
        arms = ([f'e{e}-{tag[-1]}' for e in (0,2,3,4)] if tag in ('native1','native2') else
                {'family':'power anchor prime-square sieve', 'signed':'ordinary positive negative choice sieve',
                 'reference':'stock1 retained1 msiqs1 flint1 parifactor1 sieve',
                 'dedup':'power unique extend sieve', 'odd':'odd-anchor prime-square sieve'}[tag].split())
    return rows, set(arms), rounds, source


def check_pins(path, a4_hash, runner_hash):
    tag = path.name.split('.')[0]
    pinfile = path.with_name(tag+'-pins.json')
    if not pinfile.exists():
        pinfile = path.with_name(tag.removesuffix('-calls')+'-pins.json')
    pins = json.loads(pinfile.read_text())
    for name, expected in [('runner', runner_hash), ('liba4pair.dylib', a4_hash)]:
        check([h for p,h in pins.items() if Path(p).name == name] == [expected], (path,name))
    return pins


def check_calls(path, panels, a4_hash, runner_hash):
    pins = check_pins(path, a4_hash, runner_hash)
    rows, arms, rounds, (name, source) = plan(path, panels, pins)
    check([h for p,h in pins.items() if Path(p).name == name] == [digest(source)], (path,name))
    labels = {r['n_hex']:r for r in rows}
    seen, samples, hits = set(), defaultdict(list), {}
    for i,r in enumerate(read(path), 2):
        arm, n, winner, hit = (r[k] for k in ('arm','n_hex','winner','hit'))
        key = (int(r['repeat']), arm, n)
        where = (path, i, key)
        check(0 <= key[0] < rounds and arm in arms and n in labels and key not in seen, where)
        check(all(r[k] == labels[n][k] for k in ('p_hex','q_hex','bits','seed','shape')), where)
        seen.add(key)
        wall = int(r['wall_ns'])
        check(wall > 0 and int(r['cpu_ns']) > 0 and
              (r['busy_pct'] == '' or 0 <= float(r['busy_pct']) <= 100), where)
        if arm in STAGES:
            check((hit == '1' and winner == STAGES[arm]) or (hit == '0' and winner in FALLBACK), where)
        elif arm in ('sieve','sieve2'):
            check(hit == '0' and winner in FALLBACK, where)
        else:
            expected = arm
            if arm.startswith(('e','m')) and '-' in arm:
                expected = 'retained'+arm[-1]
            elif arm.startswith(('general','balanced','fused_')):
                workers = path.name.removesuffix('.tsv.gz').split('-')[-1]
                expected = 'retained'+(workers if workers in ('1','2') else '1')
            check(hit == '0' and winner == expected, where)
        samples[arm,n].append(wall/1000)
        check(hits.setdefault((arm,n),int(hit)) == int(hit), ('varying prefix hit', where))
    check(len(seen) == len(labels)*len(arms)*rounds, ('missing calls', path, len(seen)))
    return len(seen), labels, {key:median(vals) for key,vals in samples.items()}, hits


def check_summary(path, data):
    previous, covered = set(), set()
    for r in read(path):
        if 'series' in r:
            folder = HERE if r['series'] == 'first' else HERE/'replication'
            raw = folder / ('-'.join(r[k] for k in ('experiment','sample','workers'))+'.tsv.gz')
        else:
            raw = HERE / (r['section']+'-'+r['panel']+'-calls.tsv.gz')
        _, labels, vals, hits = data[raw]
        scope, arm, ref = (r[k] for k in ('scope','arm','reference'))
        key = raw, scope, arm, ref
        check(key not in previous, ('duplicate summary', key))
        previous.add(key)
        covered.add(raw)
        ids = [n for n,row in labels.items() if scope in ('all',row['bits'],row['shape'])]
        if arm == 'frozen':
            worker = r['section'][-1]
            mapping = json.loads((HERE/'policy.json').read_text())[worker]['choice']
            def name(n): return 'e'+str(mapping[labels[n]['bits']])+'-'+worker
        else:
            def name(n): return arm
        times = [vals[name(n),n] for n in ids]
        ratio = sum(vals[ref,n] for n in ids)/sum(times)
        check(len(ids) == int(r['inputs']) and f'{mean(times):.3f}' == r['wall_us'] and
              f'{ratio:.5f}' == r['ratio'] and float(r['lo95']) <= float(r['hi95']), key)
        if 'prefix_hits' in r:
            check(sum(hits[name(n),n] for n in ids) == int(r['prefix_hits']), key)
    return len(previous), covered


def check_cold(path, a4_hash, runner_hash):
    cold = run_path(str(HERE/'cold.py'))
    arms = cold['ARMS']
    labels = {r['n_hex']:r for r in cold['cases']()}
    seen, order = set(), set()
    rows = read(path)
    for r in rows:
        key = int(r['round']), r['n_hex'], r['arm']
        slot = (*key[:2],int(r['order']))
        label = labels[r['n_hex']]
        check(key not in seen and slot not in order and key[0] in range(5)
              and key[2] in arms and slot[-1] in range(3), (path,key))
        check(all(r[k] == label[k] for k in ('seed','bits','sign','signed_k','p_hex','q_hex'))
              and r['panel'] == label['study'] and r['case_id'] == label['id'], (path,key))
        seen.add(key)
        order.add(slot)
        check(int(r['process_wall_ns']) > int(r['request_wall_ns']) > 0
              and int(r['request_cpu_ns']) > 0 and int(r['process_cpu_ns']) > 0
              and int(r['peak_rss_bytes']) > 0, (path,key))
    check(len(rows) == 5*len(labels)*len(arms), ('incomplete cold series',path))
    check(serialized(cold['summary'](rows)) == path.with_name('cold.tsv').read_bytes(), ('cold summary',path))
    pins = (HERE/'cold.md').read_text()
    check(all(h in pins for h in [digest(path.read_bytes()),a4_hash,runner_hash]), 'cold publication hashes')
    return len(rows)


def check_complete(data):
    paired = run_path(str(HERE/'report.py'))['paired']
    refs = read(HERE/'complete_comparison.tsv')
    covered = set()
    for r in refs:
        series,group,w = r['series'],r['sample'],r['workers']
        folder = HERE if series == 'first' else HERE/'replication'
        path = (folder/f'compare-{group}-{w}.tsv.gz' if r['experiment']=='registered'
                else HERE/f'{series}-yafu-{group}.tsv.gz')
        check(path not in covered, ('duplicate comparison',path))
        covered.add(path)
        _, labels, vals, _ = data[path]
        ids = sorted(labels)
        arms = {arm for arm,n in vals} - {'general3','balanced3','fused_general','fused_balanced'}
        costs = {a:mean(vals[a,n] for n in ids) for a in arms | {'balanced3'}}
        best = min(arms,key=costs.get)
        strata = {n:(int(row['bits']),row['shape']) for n,row in labels.items()}
        ci = paired(ids,strata,vals,best,'balanced3')
        check(best == r['control'] and len(ids) == int(r['inputs']) and f'{costs[best]:.3f}' == r['control_us']
              and f"{costs['balanced3']:.3f}" == r['signed_us'] and [f'{x:.5f}' for x in ci] ==
              [r['speed_ratio'],r['lo95'],r['hi95']], ('complete comparison',path))
    check(len(covered) == 12, 'incomplete final comparison')
    return covered


def check_memory(a4_hash, runner_hash):
    count = 0
    for path in sorted(HERE.rglob('*memory*.tsv')):
        check_pins(path,a4_hash,runner_hash)
        if path.stem.startswith('signs_memory'):
            arms = {f'm{m}-{path.stem[-1]}' for m in range(4)}
        else:
            arms = {f'e{e}-{w}' for e in (0,2,3,4) for w in (1,2)}
            arms.update('power anchor prime-square odd-anchor signed sieve'.split())
        expected = {(i,b,a) for i in range(3) for b in WIDTHS for a in arms}
        for r in read(path):
            key = int(r['repeat']), int(r['bits']), r['arm']
            check(key in expected and int(r['peak_rss_bytes']) > 0, (path,key))
            expected.remove(key)
            count += 1
        check(not expected, ('missing memory samples',path))
    return count


def check_interception(a4_hash, runner_hash):
    from engine_check import BALANCED, MIXED
    record = json.loads((HERE/'a4-acceptance.json').read_text())
    check((record['a4_sha256'],record['runner_sha256']) == (a4_hash,runner_hash), 'interception pins')
    cases = record['cases']
    errors = {'composite_factor': [9,(1<<89)-1], 'square_outside_domain':[BALANCED[0]]*2,
              'native_search_error':[], 'invalid_returned_divisor':[], 'native_a4_error':[MIXED[0]]}
    modes = 'stock1 stock2 retained1 retained2 sieve sieve2 race switch flint1 parifactor1 msiqs1 cado'.split()
    expected = {m:list(MIXED) for m in modes}
    for name, pair in [('balanced',BALANCED),('mixed',MIXED)]:
        for mode in ('sequence','parallel','empty_sequence','single','probe'):
            expected[name+'_'+mode] = [] if mode == 'probe' else list(pair)
    check(cases.keys() == expected.keys() | errors.keys(), 'interception coverage')
    for name, numbers in (expected | errors).items():
        r = cases[name]
        check([int(n,16) for n,v in r['calls']] == numbers and
              (r['status'] != 0) == (name in errors) and (r['winner'] is None) == (name in errors),name)
        for n,v in r['calls']:
            good = (v == -1 if name == 'native_a4_error' else v == 0 if int(n,16) == 9 else v in (1,2))
            check(good,(name,n,v))
    return len(cases)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    for name, default in [('a4',A4),('pari',PARI),('runner',ENGINE)]:
        ap.add_argument('--'+name, type=Path, default=default)
    args = ap.parse_args()
    a4_hash, runner_hash = (digest(p.read_bytes()) for p in (args.a4,args.runner))
    panels, primes = read_labels()
    cert = Cert(args.pari)
    decide = ctypes.CDLL(str(args.a4.resolve())).a4pair_verdict
    decide.argtypes, decide.restype = [ctypes.c_uint64]*2, ctypes.c_int
    verdicts = Counter()
    try:
        for n in sorted(primes):
            v = decide(n >> 64, n & ((1<<64)-1))
            check(cert.prime(n) and v in (1,2), ('factor acceptance', n, v))
            verdicts[v] += 1
    finally:
        cert.close()
    files = sorted(HERE.rglob('*.tsv.gz'))
    cold = HERE/'cold-numerics.tsv.gz'
    data = {p:check_calls(p,panels,a4_hash,runner_hash) for p in files if p != cold}
    rows = sum(d[0] for d in data.values())
    print(f'{len(data)} timing archives, {rows} verified calls, {sum(map(len,panels.values()))} disjoint products; '
          f'{len(primes)} PARI-proven factors, A4 verdicts {dict(sorted(verdicts.items()))}.')
    print(f'{check_memory(a4_hash,runner_hash)} RSS samples; {check_interception(a4_hash,runner_hash)} '
          'A4 interception cases matched the runner and verifier hashes.')
    if cold in files:
        print(f'{check_cold(cold,a4_hash,runner_hash)} cold-process calls and their totals verified.')
    summary_rows, covered = 0,set()
    for file in ('summary.tsv','signed_summary.tsv'):
        count, archives = check_summary(HERE/file, data)
        summary_rows += count
        covered.update(archives)
    final = check_complete(data)
    check(covered | final == data.keys(), 'timing archive absent from summaries')
    print(f'{summary_rows} published point estimates reproduced; {len(final)} complete comparisons, '
          'including the fastest control and paired bootstrap intervals, matched.')

if __name__ == '__main__':
    main()
