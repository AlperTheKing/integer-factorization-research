"""Count score survivors and relation prospects across the actual positive and negative SIQS halves."""
import argparse
import csv
from fractions import Fraction
import hashlib
import io
from pathlib import Path
import statistics
import subprocess
from build_variant import compile_objects, link

HERE = Path(__file__).resolve().parent
HASH = 'a19e5fa1bae71cfe4865d69d73f1984131683b0a1b4e40bc2e6d6000ebb2bee7'


def mean_square_difference(h, a, b, c, d):
    # Positive minus negative sum of Q^2 on x=0..h-1 and x=-1..-h.
    a, b = a*d*d, 2*b*d
    s1 = h*(h-1)//2
    return (-a*a*h**4 + 2*a*b*(2*s1*s1+h**3) - (b*b+2*a*c)*h*h
            + 2*b*c*(2*s1+h))


def analyze(rows):
    pairs = []
    shifts = []
    all_widths = []
    previous = None
    for row in rows:
        if len(row) == 1:
            previous = None
            continue
        sign, h, d, a, b, c = row[:6]
        counts = tuple(sum(row[6+k::3]) for k in range(3))
        shift = 1-Fraction(2*b,a*d)
        shifts.append(shift)
        all_widths.append(h)
        if sign == 1:
            previous = (row[1:6], counts, row[6:])
        else:
            assert previous and previous[0] == row[1:6]
            choose_negative = mean_square_difference(h,a,b,c,d)>0
            selected = counts if choose_negative else previous[1]
            bound = (abs(round(shift)) + 2*(shift.denominator!=1))
            pairs.append((h, previous[1], counts, selected, choose_negative, bound, previous[2], row[6:]))
            previous = None
    return pairs, shifts, all_widths


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('stock','out','gmp','flint','mpfr','manifest'): p.add_argument(k,type=Path)
    a=p.parse_args(); a.out.mkdir(parents=True,exist_ok=False)
    original=a.stock/'tifa_factor-0.5.1/lib/utils/src/siqs_sieve.c'
    assert hashlib.sha256(original.read_bytes()).hexdigest()==HASH
    code=original.read_text(); anchor='__attribute__((aligned(64))) ecode_t\nfill_sieve_chunk('
    assert code.count(anchor)==code.count('    STOP_EXTRA_TIMER(fill);')==1
    code=code.replace(anchor,f'#include "{HERE}/geometry.c"\n'+anchor).replace('    STOP_EXTRA_TIMER(fill);','    geometry_half(sieve, iend+1);\n    STOP_EXTRA_TIMER(fill);')
    bridge=(HERE.parent/'hasse104/tifa_driver.c').read_text(); anchor='        int fallback = solve('
    assert bridge.count(anchor)==1
    b=a.out/'geometry_driver.c';b.write_text(bridge.replace(anchor,'        fprintf(stderr,"N %s\\n",hex);\n'+anchor))
    obj=compile_objects(a.stock,a.out,{'siqs_sieve.c':code});link(a.stock,a.out/'service',b,obj,a.flint,a.gmp,a.mpfr)
    payload=a.manifest.read_text(); r=subprocess.run([str((a.out/'service').resolve())],input=payload,capture_output=True,text=True,check=True)
    src=list(csv.DictReader(io.StringIO(payload),delimiter='\t')); ans=list(csv.DictReader(io.StringIO(r.stdout),delimiter='\t'))
    assert len(src)==len(ans)==132
    for x,y in zip(src,ans): assert all(x[k]==y[k] for k in ('n_hex','p_hex','q_hex')) and y['fallback']=='0'
    (a.out/'observations.txt').write_text(r.stderr)
    rows=[tuple(map(int,l.split()[1:])) if l.startswith('H ') else (l.split()[1],) for l in r.stderr.splitlines()]
    pairs,shifts,widths=analyze(rows)
    print('quantity\tvalue')
    def emit(k,v): print(k,v,sep='\t')
    emit('filled_halves',len(widths));emit('filled_positions',sum(widths));emit('complete_pairs',len(pairs))
    emit('width_min',min(widths));emit('width_max',max(widths));emit('shift_abs_median',float(statistics.median(map(abs,shifts))));emit('shift_abs_max',float(max(map(abs,shifts))))
    emit('max_threshold_count_difference_bound',max(r[5] for r in pairs));emit('max_threshold_rate_difference_bound',max(r[5]/r[0] for r in pairs))
    emit('negative_half_preferred_by_size',sum(x[4] for x in pairs));emit('either_side_positions',sum(x[0] for x in pairs))
    for j in range(8):
        emit(f'positions_bin{j}',sum(2*(((j+1)*x[0]+7)//8-(j*x[0]+7)//8) for x in pairs))
    for k,name in enumerate(['candidates','full_smooth','small_residual']):
        for j,group in enumerate(['plus','minus','chosen'],1): emit(f'{name}_{group}',sum(x[j][k] for x in pairs))
        emit(f'{name}_oracle',sum(max(x[1][k],x[2][k]) for x in pairs))
        for j in range(8): emit(f'{name}_bin{j}',sum(x[6][3*j+k]+x[7][3*j+k] for x in pairs))


if __name__=='__main__':
    for h in (1,8,101):
        for a,b,c,d in [(3,-7,-140,1),(5,11,54,2),(23,0,-2,2)]:
            q=lambda x:(a*d*d*x*x+2*b*d*x+c)**2
            assert mean_square_difference(h,a,b,c,d)==sum(q(x)-q(-1-x) for x in range(h))
    main()
