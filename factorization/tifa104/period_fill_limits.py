"""Find the exact largest set and hit count of any repeatable ordinary-prime tile."""
import argparse
from collections import Counter
import csv
import math
import os
from pathlib import Path
import subprocess

import bench
from build_variant import compile_objects, link
from ext_study import payload
from fill_runs_study import verify_output
from joint_holdout import GRID_SHA
from tail_build import one

HERE = Path(__file__).resolve().parent
REPEATS = (1, 2, 4, 8)
TRACE = r"""
        fprintf(stderr, "HALF %d %u", sieve->next_chunkno_to_fill, sieve_length);
        for (uint32_t i=sieve->first_sieved;i<sieve->nprimes_no_buckets;++i) {
            bool active=true;
            for (uint32_t j=0;j<nprimes_in_a;++j) if (poly->idx_of_a[j]==i) active=false;
            if (!active) continue;
            uint32_t p=fbdata[i], a=poly->sol1->data[i], b=poly->sol2->data[i];
            if (p<3 || !(p&1) || a>=p || b>=p || !log_primes->data[i]
                || (a==b && (unsigned char)(2*log_primes->data[i])==0)) abort();
            if (sieve->next_chunkno_to_fill<0) { a=p-1-a; b=p-1-b; }
            uint32_t hits=(a>=sieve_length ? 0 : 1+(sieve_length-1-a)/p)
                         +(b>=sieve_length ? 0 : 1+(sieve_length-1-b)/p);
            fprintf(stderr," %u:%u",p,hits);
        }
        fputc('\n',stderr);
"""


def optimum(rows, width):
    """Enumerate distinct-prime subsets with period at most width once for all budgets."""
    limits = [width//r for r in REPEATS]
    best_hits = [0]*len(limits)
    max_count = [0]*len(limits)

    def visit(begin, period, count, hits):
        for i in range(begin, len(rows)):
            p, n = rows[i]
            new = period * p
            if new > width:
                break
            for slot, limit in enumerate(limits):
                if new <= limit:
                    max_count[slot] = max(max_count[slot], count+1)
                    best_hits[slot] = max(best_hits[slot], hits+n)
            if i+1 < len(rows) and new*rows[i+1][0] <= width:
                visit(i+1, new, count+1, hits+n)
    visit(0,1,0,0)
    return tuple(zip(max_count,best_hits))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ('stock','combined','expanded','driver','gmp','flint','mpfr','grid','out'):
        parser.add_argument(field,type=lambda v:Path(v).resolve())
    a = parser.parse_args()
    a.out.mkdir()
    assert bench.sha(a.grid)==GRID_SHA
    source=(a.expanded/'siqs_sieve.c').read_text()
    start='        if (sieve->next_chunkno_to_fill > 0) {\n            tifa_rust_fill_single'
    obj,=compile_objects(a.stock,a.out/'obj',{'siqs_sieve.c':one(source,start,TRACE+start)})
    marker='        int fallback = solve(n, words, &p, &q);'
    driver=a.out/'driver.c'
    driver.write_text(one(a.driver.read_text(),marker,'        fprintf(stderr,"CASE %s\\n",hex);\n'+marker))
    binary=a.out/'service'
    link(a.stock,binary,driver,[obj],a.flint,a.gmp,a.mpfr,archive=a.combined/'libtifa-root-product.a')
    env=dict(os.environ,OMP_NUM_THREADS='1',TIFA_TUNING_DIR=str(a.grid.parent))
    prime_set=set()
    results=[]
    for panel in ('a','b'):
        samples=bench.read_panel(HERE/f'period_fill-{panel}-inputs.tsv')
        run=subprocess.run([binary],input=payload(samples).encode(),env=env,capture_output=True,check=True)
        verify_output(samples,run)
        n=None
        groups={}
        for line in run.stderr.decode().splitlines():
            tag,*args=line.split()
            if tag=='CASE':
                n=int(args[0],16)
                continue
            assert tag=='HALF' and n is not None
            sign,width=map(int,args[:2])
            pairs=[tuple(map(int,s.split(':'))) for s in args[2:]]
            primes=[p for p,_ in pairs]
            assert primes==sorted(set(primes))
            prime_set.update(primes)
            counts=optimum(pairs,width)
            ordinary=sum(h for _,h in pairs)
            for repeats,(max_count,hits) in zip(REPEATS,counts,strict=True):
                group=groups.setdefault((n,sign,repeats),Counter())
                group['halves']+=1
                group['bytes']+=width
                group['hits']+=ordinary
                group['covered']+=hits
                group['two']+=max_count>=2
                group['three']+=max_count>=3
                group['max_count']=max(group['max_count'],max_count)
        assert {n for n,_,_ in groups}=={int(s['n_hex'],16) for s in samples}
        for (n,sign,repeats),row in sorted(groups.items()):
            results.append([panel,f'{n:x}',sign,repeats,*(row[k] for k in
                            ['halves','bytes','hits','covered','two','three','max_count'])])
    assert all(all(p%d for d in range(2, math.isqrt(p)+1)) for p in prime_set)
    bench.write_table(a.out/'period_fill-limits.tsv',
                      'panel n_hex sign repeats halves bytes hits covered two three max_count',results)


if __name__=='__main__':
    main()
