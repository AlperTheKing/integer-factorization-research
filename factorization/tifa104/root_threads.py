"""Compare one and six requested TIFA workers on the same bounded-width balanced panel."""
import argparse
import collections
import csv
import gzip
import hashlib
import io
import itertools
import json
import os
from pathlib import Path
import random
import statistics
import subprocess
import tempfile

import bench
from build_variant import compile_objects, link, source_root
from ext_study import payload
from joint_holdout import GRID_SHA
from tune_study import measure

PANEL_SHA = '45a9c35019d1e4388aba96bde8bd4c288aa2a32042fbc39df7d339ea98ceb48c'
NAMES = ('stock-1','stock-6','candidate-1','candidate-6')
PAIRS = (('stock-1','stock-6'),('candidate-1','candidate-6'),
         ('stock-1','candidate-1'),('stock-6','candidate-6'))
HEADER = 'policy round slot arm seed id bits fallback wall_ns caller_cpu_ns'


def replace_once(source, old, new):
    assert source.count(old) == 1, old
    return source.replace(old,new)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('action',choices=('build','measure','trace','summary'))
    for key in ('stock','candidate','driver','gmp','flint','mpfr','panel','grid','build','prefix'):
        ap.add_argument(key,type=Path)
    a=ap.parse_args()
    assert bench.sha(a.panel)==PANEL_SHA and a.grid.name=='siqs.tuning' and bench.sha(a.grid)==GRID_SHA
    rows=bench.read_panel(a.panel)
    stock=a.stock/'build/lib/libtifa.a'
    candidate=a.candidate/'libtifa-root-product.a'
    args=(a.flint,a.gmp,a.mpfr)
    def out(suffix):
        return Path(str(a.prefix)+'-'+suffix)
    if a.action=='build':
        a.build.mkdir()
        original=a.driver.read_text()
        assert original.count('TIFA_FACTOR_BALANCED') == 1
        for name in NAMES:
            label,workers=name.split('-')
            src=a.build/(name+'.c')
            src.write_text(replace_once(original,'.threads = 1,',f'.threads = {workers},'))
            link(a.stock,a.build/name,src,[],*args,archive=stock if label=='stock' else candidate)
        return
    pins={'panel':PANEL_SHA,'grid':GRID_SHA,'stock_archive':bench.sha(stock),'candidate_archive':bench.sha(candidate),
          'binaries':{name:bench.sha(a.build/name) for name in NAMES},
          'driver':bench.sha(a.driver),'script':bench.sha(Path(__file__)),'passes':8}
    if a.action=='measure':
        with out('freeze.json').open('x') as f:
            json.dump(pins,f,indent=2)
            f.write('\n')
        cases,runs=measure(rows,{name:((a.build/name).resolve(),a.grid) for name in NAMES},'balanced')
        assert len(cases)==4224 and len(runs)==32 and all(r[-2]==0 for r in runs)
        assert all(bench.sha(a.build/n)==h for n,h in pins['binaries'].items())
        with gzip.open(out('cases.tsv.gz'),'xt') as f:
            w=csv.writer(f,delimiter='\t',lineterminator='\n')
            w.writerow(HEADER.split())
            w.writerows(cases)
        bench.write_table(out('runs.tsv'),'policy round slot arm verified fallbacks process_ns',runs)
        return
    assert json.loads(out('freeze.json').read_text())==pins
    if a.action=='trace':
        diagnostics=[]
        for label,archive,cfile in (
            ('stock',stock,source_root(a.stock)/'lib/algo/src/siqs.c'),
            ('candidate',candidate,a.candidate/'siqs.c')):
            source=cfile.read_text()
            choose='    const uint32_t nthreads = siqs_nthreads(context);'
            source=replace_once(source,choose,choose+'\n    fprintf(stderr,"CAP %u %u\\n",context->params->nprimes_in_base,nthreads);')
            mark='    collect_in_worker(&workers[0]);'
            source=replace_once(source,mark,'''
    unsigned actual = 1;
    for (uint32_t t = 1; t < context->nworkers; t++) actual += workers[t].running;
    fprintf(stderr, "LAUNCH %u\\n", actual);
'''+mark)
            trace_dir=a.build/('diag-'+label)
            objects=compile_objects(a.stock,trace_dir,{'siqs.c':source})
            driver=(a.build/(label+'-6.c')).read_text()
            at='        uint64_t cpu = nanos(CLOCK_THREAD_CPUTIME_ID);'
            driver=replace_once(driver,at,'        fprintf(stderr,"N %s\\n",hex);\n'+at)
            (trace_dir/'bridge.c').write_text(driver)
            exe=trace_dir/'service'
            link(a.stock,exe,trace_dir/'bridge.c',objects,*args,archive=archive)
            with tempfile.TemporaryDirectory() as work:
                run=subprocess.run([exe.resolve()],input=payload(rows),text=True,capture_output=True,check=True,
                    cwd=work,env=dict(os.environ,TIFA_TUNING_DIR=str(a.grid.resolve().parent),OMP_NUM_THREADS='1'))
            got=list(csv.DictReader(io.StringIO(run.stdout),delimiter='\t'))
            for actual,expected in zip(got,rows,strict=True):
                assert all(actual[k]==expected[k] for k in bench.FIELDS) and actual['fallback']=='0'
            stream={}
            for line in run.stderr.splitlines():
                tag,*fields=line.split()
                if tag=='N':
                    n,=fields
                    assert n not in stream
                    stream[n]=[]
                elif tag=='CAP':
                    fb,cap=map(int,fields)
                    assert cap==min(6,fb//100,64)
                    stream[n].append([fb,cap,1 if cap<=1 else 0])
                elif tag=='LAUNCH':
                    launched,=map(int,fields)
                    assert stream[n][-1][1]==launched and stream[n][-1][-1]==0
                    stream[n][-1][-1]=launched
                else:
                    raise ValueError(line)
            assert set(stream)=={r['n_hex'] for r in rows}
            for r in rows:
                caps=stream[r['n_hex']]
                if caps:
                    assert all(v[2]>0 for v in caps)
                    diagnostics.extend([[label,r['bits'],r['n_hex'],idx, *v] for idx,v in enumerate(caps,1)])
                else:
                    diagnostics.append([label,r['bits'],r['n_hex'],0,0,0,0])
        bench.write_table(out('caps.tsv'),'arm bits n_hex relation_pass base_primes raw_cap actual_workers',diagnostics)
        return
    with gzip.open(out('cases.tsv.gz'),'rt') as f:
        raw=list(csv.DictReader(f,delimiter='\t'))
    per=collections.defaultdict(list)
    for r in raw:
        per[(int(r['bits']),r['seed'],r['id']),r['arm']].append(int(r['wall_ns']))
    assert all(len(v)==8 for v in per.values())
    keys=sorted({k for k,name in per})
    results=[]
    for limits in ((72,104),(72,99),(100,104)):
        for ref,other in PAIRS:
            strata=[[(statistics.median(per[k,ref])/1000,statistics.median(per[k,other])/1000)
                for k in keys if k[0]==b] for b in range(limits[0],limits[1]+1)]
            assert all(len(s)==4 for s in strata)
            values=list(itertools.chain.from_iterable(strata))
            first,second=map(statistics.mean,zip(*values))
            rng=random.Random(7319)
            boot=[]
            for _ in range(4000):
                x,y=map(sum,zip(*(rng.choice(s) for s in strata for _ in s)))
                boot.append(x/y)
            boot.sort()
            results.append([*limits,ref,other,len(values),f'{first:.3f}',f'{second:.3f}',f'{first/second:.5f}',
                 f'{boot[99]:.5f}',f'{boot[3899]:.5f}',sum(x>y for x,y in values)])
    bench.write_table(out('summary.tsv'),'min_bits max_bits reference candidate inputs reference_us candidate_us ratio ci_low ci_high candidate_wins',results)


if __name__=='__main__':
    main()
