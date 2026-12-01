"""Generate independently checked smooth and 1LP labels from a fixed sieve capture."""
import argparse
import csv
import gzip
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
from collections import Counter, defaultdict

HERE = Path(__file__).resolve().parent


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def run(capture, output, stores):
    output.mkdir(parents=True, exist_ok=True)
    base = capture / 'bases.tsv'
    polys = capture / 'polys.tsv.gz'
    with tempfile.TemporaryDirectory() as temp:
        tmp = Path(temp)
        binary = tmp / 'grid'
        eligible = tmp / 'eligible.tsv'
        per_poly = output / 'per_poly.tsv'
        subprocess.run(['rustc','--edition=2021','-D','warnings','-C','opt-level=3','-C','overflow-checks=yes',
                        '-C','no-vectorize-loops','-C','no-vectorize-slp',str(HERE/'grid.rs'),'-o',str(binary)],check=True)
        start = time.perf_counter()
        with subprocess.Popen(['gzip','-dc',str(polys)],stdout=subprocess.PIPE) as unpack:
            with subprocess.Popen([str(binary),str(base),str(eligible),str(per_poly),'crosscheck-first'],stdin=unpack.stdout) as proc:
                _,status,usage = os.wait4(proc.pid,0)
                proc.returncode=os.waitstatus_to_exitcode(status)
                if proc.returncode: raise RuntimeError(f'truth oracle exited {proc.returncode}')
            if unpack.wait(): raise RuntimeError('corrupt compressed trace')
        elapsed=time.perf_counter()-start
        with (output/'eligible.tsv.gz').open('wb') as dest, eligible.open('rb') as src:
            with gzip.GzipFile(fileobj=dest,filename='',mode='wb',mtime=0) as target:
                shutil.copyfileobj(src,target)
        # Reconstruct the signed integer relation at arbitrary precision, independently
        # of the grid implementation. Match explicit outside primes to stored records.
        meta={}
        with gzip.open(polys,'rt') as f:
            for row in csv.DictReader(f,delimiter='\t'):
                key=int(row['idx']),int(row['ordinal'])
                meta[key]={k:int(row[k]) for k in ('n','a','b','c','k','m')}
        pool={}
        with gzip.open(stores,'rt') as f:
            for r in csv.DictReader(f,delimiter='\t'):
                key=int(r['idx']),int(r['ordinal']),int(r['pos'])
                if key[:2] in meta:
                    assert key not in pool
                    pool[key]=(int(r['lp1']),int(r['lp2']))
        observed={}
        with eligible.open() as f:
            for r in csv.DictReader(f,delimiter='\t'):
                key=int(r['idx']),int(r['ordinal']),int(r['pos'])
                m=meta[key[:2]]
                x=key[2]-m['m']
                t=2*m['a']*x+m['b']
                q=2*m['a']*x*x+2*m['b']*x+m['c']
                outside=int(r['outside'])
                product=outside
                for term in r['exponents'].split(','):
                    prime, exponent=map(int,term.split('^'))
                    product *= prime**exponent
                assert q!=0 and (q<0)==bool(int(r['negative']))
                assert int(r['x_side'])==t
                assert t*t-m['k']*m['n']==2*m['a']*q
                assert product==abs(2*m['a']*q)
                if int(r['status'])&28:
                    assert key not in observed
                    observed[key]=(outside,1)
        assert observed==pool
    totals = defaultdict(Counter)
    with (output/'per_poly.tsv').open() as f:
        table=csv.DictReader(f,delimiter='\t')
        metrics=table.fieldnames[3:]
        for r in table:
            vals={k:int(r[k]) for k in metrics}
            for group in (r['idx'],'all'):
                totals[group,r['class']].update(vals)
    with (output/'summary.tsv').open('w') as f:
        writer=csv.writer(f,delimiter='\t',lineterminator='\n')
        writer.writerow(['idx','class',*metrics])
        for (idx,label),counts in sorted(totals.items()):
            writer.writerow([idx,label,*(counts[k] for k in metrics)])
    receipt={'polynomial_stream_sha256':sha(polys),'bases_sha256':sha(base),'eligible_sha256':sha(output/'eligible.tsv.gz'),
             'polynomials':len(meta),'source_stored_relations_verified':len(pool),
             'rust_process_user_seconds':usage.ru_utime,'rust_process_system_seconds':usage.ru_stime,
             'decompression_and_rust_wall_seconds':elapsed,
             'peak_rust_process_bytes':usage.ru_maxrss*(1 if sys.platform=='darwin' else 1024),
             'platform':sys.platform,'compiler':subprocess.check_output(['rustc','-V'],text=True).strip()}
    (output/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps(receipt))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('capture',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--stores',type=Path,required=True)
    args=parser.parse_args()
    run(args.capture,args.output,args.stores)
