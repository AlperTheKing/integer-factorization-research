"""Run complete factor searches on the archived moduli, rotating scalar controls."""
import argparse
from collections import defaultdict
import csv
from pathlib import Path
import os
import random
import statistics
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'tifa104'))
import square_tail

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ('runner','a4','references','grid','empty','output'):
        ap.add_argument(name,type=Path)
    ap.add_argument('--panel',type=Path,help='optional certified TSV with n_hex, p_hex and q_hex')
    ap.add_argument('--parallel',action='store_true',help='compare general one- and two-worker services')
    a=ap.parse_args()
    if a.panel:
        with a.panel.open() as source:
            labels={int(r['n_hex'],16):(int(r['p_hex'],16),int(r['q_hex'],16))
                    for r in csv.DictReader(source,delimiter='\t')}
        cases=labels
    else:
        cases,labels,_=square_tail.load()
    widths=sorted({n.bit_length() for n in cases})
    arms=(('retained1','retained2','stock1','stock2') if a.parallel
          else ('stock1','retained1','msiqs1','flint1','parifactor1'))
    groups=defaultdict(list)
    names=('round','bits','engine','n_hex','p_hex','q_hex','wall_ns','cpu_ns')
    a.output.mkdir(parents=True,exist_ok=True)
    with (a.output/'controls.tsv').open('w') as raw:
        w=csv.writer(raw,delimiter='\t',lineterminator='\n')
        w.writerow(names)
        for rotation in range(10):
            for bits in widths:
                panel=[n for n in cases if n.bit_length()==bits]
                random.Random(83717 + rotation + bits).shuffle(panel)
                warm = panel[:1]
                payload=''.join(f'{n:x}\n' for n in warm+panel)
                env={**os.environ,'A4PAIR_LIB':str(a.a4.resolve()),'PAIRPROOF_REFERENCES':str(a.references.resolve()),
                     'TIFA_TUNING_DIR':str((a.grid if bits<=104 else a.empty).resolve()),'OMP_NUM_THREADS':'1'}
                for arm in arms[rotation%len(arms):]+arms[:rotation%len(arms)]:
                    run=subprocess.run([a.runner.resolve(),arm],input=payload,text=True,env=env,check=True,capture_output=True)
                    for index,(n,line) in enumerate(zip(warm+panel,run.stdout.splitlines(),strict=True)):
                        mode,hn,p,q,wall,cpu,winner,hit=line.split()
                        assert mode==winner==arm and hit=='0' and int(hn,16)==n
                        pair=sorted((int(p,16),int(q,16)))
                        assert pair==sorted(labels[n]) and pair[0]*pair[1]==n
                        if index:
                            groups[bits,arm,n].append((int(wall),int(cpu)))
                            w.writerow([rotation,bits,arm,hn,p,q,wall,cpu])
    with (a.output/'controls_summary.tsv').open('w') as out:
        w=csv.writer(out,delimiter='\t',lineterminator='\n')
        w.writerow(['bits','engine','inputs','mean_median_wall_us','mean_median_cpu_us'])
        for bits in widths:
            for arm in arms:
                sets=[s for (b,mode,_),s in groups.items() if (b,mode)==(bits,arm)]
                assert len(sets)==8 and all(len(s)==10 for s in sets)
                w.writerow([bits,arm,len(sets),*(f'{statistics.mean(statistics.median(pair[i] for pair in s) for s in sets)/1000:.3f}' for i in (0,1))])
if __name__=='__main__':
    main()
