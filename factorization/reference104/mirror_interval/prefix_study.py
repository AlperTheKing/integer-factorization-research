"""Measure native sieve setup and fills through the first unrestricted split half."""
import argparse
import csv
import io
import os
from pathlib import Path
import random
from statistics import mean, median
import subprocess

HERE = Path(__file__).resolve().parent
ARCHIVE = HERE.parents[1] / 'tifa104'


def rows(path):
    with path.open() as f:
        return list(csv.DictReader(f, delimiter='\t'))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('exe', 'a4', 'grid', 'empty', 'out'):
        p.add_argument(name, type=Path)
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    if (a.empty / 'siqs.tuning').exists():
        raise ValueError('wide measurements require built-in tuning')
    panel = [r for r in rows(ARCHIVE / 'joint_holdout-inputs.tsv') if r['bits'] in ('80', '120')]
    stop = {r['n_hex']:int(r['first_fill']) for r in rows(HERE / 'wide-rank.tsv')
            if r['policy'] == 'unrestricted'}
    halves = {(r['n_hex'], int(r['fill'])): tuple(r[col] for col in (
        'sign','valid_bytes','original_threshold','q2','a_hex','b_hex','c_hex'))
        for r in rows(ARCHIVE / 'square_tail-halves.tsv')}
    assert len(stop) == len(panel) == 16 and all(stop[r['n_hex']] > 0 for r in panel)
    headers = ['round', 'bits', 'n_hex', 'arm', 'target', 'setup_ns', 'fill_ns', 'a4_ns', 'full_wall_ns']
    results = []
    checked = set()
    for rotation in range(-1, 16):
        for bits in (80,120):
            group = [r for r in panel if int(r['bits']) == bits]
            random.Random(90101 + rotation + bits).shuffle(group)
            env = dict(os.environ, A4PAIR_LIB=str(a.a4.resolve()), OMP_NUM_THREADS='1',
                       TIFA_TUNING_DIR=str((a.grid if bits == 80 else a.empty).resolve()))
            env.pop('PREFIX_TRACE', None)
            if rotation == -1:
                env['PREFIX_TRACE'] = '1'
                arms = ('prefix',)
            else:
                arms = ('prefix','control') if rotation % 2 == 0 else ('control','prefix')
            for arm in arms:
                ordered = group if rotation < 0 else group[:1] + group
                targets = [stop[r['n_hex']] if arm == 'prefix' else 0 for r in ordered]
                lines = [' '.join([*(r[k] for k in ('seed','id','bits','n_hex','p_hex','q_hex')),str(t)])
                         for r,t in zip(ordered,targets,strict=True)]
                call = subprocess.run([a.exe.resolve()], input='header\n'+'\n'.join(lines)+'\n', env=env,
                                      text=True, capture_output=True, check=True)
                phases = []
                for line in call.stderr.splitlines():
                    tag,hn,*data = line.split()
                    if tag == 'T':
                        phases.append((hn,*map(int,data)))
                    else:
                        assert tag == 'H' and rotation == -1
                        key = (hn,int(data[0]))
                        assert key not in checked and tuple(data[1:]) == halves[key]
                        checked.add(key)
                answers = csv.DictReader(io.StringIO(call.stdout), delimiter='\t')
                for i,(r,t,s,v) in enumerate(zip(ordered,targets,phases,answers,strict=True)):
                    hn,target,setup,fill,a4 = s
                    assert (hn,target) == (r['n_hex'],t)
                    assert all(v[k] == r[k] for k in ('seed','id','bits','n_hex','p_hex','q_hex'))
                    assert v['fallback'] == '0' and min(a4, int(v['wall_ns'])-setup-fill-a4) > 0
                    assert (setup > 0) == (fill > 0) == (target > 0)
                    if i and rotation >= 0:
                        results.append([rotation,bits,hn,arm,target,setup,fill,a4,int(v['wall_ns'])])
    assert checked == {(hn,i) for hn,t in stop.items() for i in range(1,t+1)}
    with (a.out/'prefix_runs.tsv').open('w') as fp:
        w = csv.writer(fp,delimiter='\t',lineterminator='\n')
        w.writerow(headers)
        w.writerows(results)
    with (a.out/'prefix_summary.tsv').open('w') as fp:
        w = csv.writer(fp,delimiter='\t',lineterminator='\n')
        w.writerow(('bits','inputs','traced_halves','setup_us','fill_us','a4_us','setup_fill_us',
                    'setup_fill_a4_us','complete_control_us','control_over_prefix_a4','paired_lo95','paired_hi95'))
        for bits in (80,120):
            cases = []
            for hn in (r['n_hex'] for r in panel if r['bits'] == str(bits)):
                pr = [r for r in results if (r[2],r[3])==(hn,'prefix')]
                ctrl = [r for r in results if (r[2],r[3])==(hn,'control')]
                assert len(pr) == len(ctrl) == 16
                values = [median(r[i] for r in pr) for i in (5,6,7)]
                values += [median(r[5]+r[6] for r in pr), median(sum(r[5:8]) for r in pr),
                           median(r[8] for r in ctrl)]
                cases.append((stop[hn], *[x/1000 for x in values]))
            rng=random.Random(38381+bits)
            ratios=[]
            for _ in range(4999):
                sampled=rng.choices(cases,k=len(cases))
                ratios.append(sum(v[-1] for v in sampled)/sum(v[-2] for v in sampled))
            ratios.sort()
            avg = [mean(x) for x in list(zip(*cases))[1:]]
            w.writerow([bits,len(cases),sum(c[0] for c in cases),
                        *(f'{x:.3f}' for x in (*avg,avg[-1]/avg[-2],ratios[124],ratios[4874]))])


if __name__ == '__main__':
    main()
