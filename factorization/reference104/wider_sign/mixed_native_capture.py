"""Capture actual single-worker positive/negative SIQS admissions at native batch boundaries."""
import argparse
import csv
from functools import lru_cache
import gzip
import hashlib
import io
import json
from math import isqrt
import os
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'tifa104'))
from build_variant import compile_objects

PAINT = r'''
    if (ecode == SUCCESS) {
        /* This hook follows real filling, after both resume-without-fill returns. */
        const int index=sieve->next_chunkno_to_fill;
        const unsigned count=ABS(index)==sieve->nchunks ? sieve->endlast+1 : sieve->chunk_size;
        gmp_fprintf(stderr,"H %Zd %u %d %u %u %u %d %Zd %Zd %Zd\n",sieve->poly->n,
                    sieve->nchunks,index,count,sieve->poly->nfullpolyinit,sieve->poly->polyno,
                    (int)sieve->poly->q2,sieve->poly->a,sieve->poly->b,sieve->poly->c);
    }'''
ROWS = r'''
        for (uint32_t i=nrels; i<context->smooth_redgx->length; ++i) {
            const uint32_t ai=context->a_idx_for_smooth->data[i];
            gmp_fprintf(stderr,"R %Zd %Zd %Zd %Zd %Zd %u\n",context->n,context->kn,
                        context->u->data[i],context->smooth_redgx->data[i],context->a_values->data[ai],
                        context->factor_base->data[context->factor_base->length-1]);
        }'''


def insert(src, marker, text):
    if src.count(marker)!=1: raise ValueError(marker)
    return '#include <stdio.h>\n'+src.replace(marker,marker+text)


def build(args):
    release=json.loads((args.providers/'providers-build.json').read_text())
    src=args.providers/'objects/m1'
    code={s:(src/s).read_text() for s in ('funcs.c','siqs_poly.c','siqs_sieve.c','siqs.c')}
    code['siqs_sieve.c']=insert(code['siqs_sieve.c'],'    ecode = fill_sieve_chunk(sieve);',PAINT)
    code['siqs.c']=insert(code['siqs.c'],'        keep_relations_with_smooth_gx(context);',ROWS)
    for name,mode in [('positive',1),('negative',2)]:
        work=args.work/name
        objs=compile_objects(args.stock,work,code,[f'-DSIGN_MODE={mode}'])
        cmd=release['balanced/m1/retained.dylib']['command'].copy()
        for obj in objs:
            k=cmd.index(str(src/obj.name))
            cmd[k]=str(obj)
        cmd[-1]=str(work/'retained.dylib')
        subprocess.run(cmd,check=True)


@lru_cache(maxsize=None)
def primes(limit):
    return [p for p in range(2,limit+1) if all(p % d for d in range(2,isqrt(p)+1))]


def exponents(value,bound):
    if not value: raise ValueError('zero relation')
    factors=[(-1,1)] if value<0 else []
    residual=abs(value)
    for p in primes(bound):
        if p > residual: break
        e=0
        while residual%p==0:
            residual//=p
            e+=1
        if e: factors.append((p,e))
    if residual!=1: raise ValueError(('unsmooth row',value,bound,residual))
    return ','.join(f'{p}:{e}' for p,e in factors)


def save(path, fields, data):
    text=io.StringIO()
    writer=csv.DictWriter(text,fields,delimiter='\t',lineterminator='\n')
    writer.writeheader()
    writer.writerows(data)
    blob=text.getvalue().encode()
    path.write_bytes(gzip.compress(blob,mtime=0) if path.suffix=='.gz' else blob)


def collect(args):
    with args.panel.open() as f:
        panel=list(csv.DictReader(f,delimiter='\t'))
    selected=[]
    for bits in ('80','96'):
        available=sorted((r for r in panel if r['group']=='unconditional' and r['bits']==bits),
                         key=lambda r:int(r['id']))
        selected+=available[:8]
    if len(selected)!=16: raise ValueError('expected two groups of 8')
    rows,paints,streams=[],[],[]
    for label in selected:
        hn=label['n_hex']
        n=int(hn,16)
        for sign in ('positive','negative'):
            env={**os.environ,'OMP_NUM_THREADS':'1','PAIRPROOF_REFERENCES':str(args.work/sign),
                 'A4PAIR_LIB':str(args.a4),'TIFA_TUNING_DIR':str(args.grid)}
            run=subprocess.run([args.runner,'retained1'],input=hn+'\n',text=True,env=env,
                               capture_output=True,check=True,timeout=5)
            mode,mod,p,q,wall,cpu,winner,hit=run.stdout.split()
            if (mode,mod,p,q,winner,hit)!=('retained1',hn,label['p_hex'],label['q_hex'],'retained1','0'):
                raise ValueError(run.stdout)
            half=positions=seq=0
            widths=set()
            common=dict(bits=label['bits'],n_hex=hn,sign=sign)
            for line in run.stderr.splitlines():
                fields=line.split()
                if fields[0]=='H':
                    disc,chunks,chunk,count,full,poly,q2,a,b,c=map(int,fields[1:])
                    if chunks!=1 or abs(chunk)!=1 or b*b-a*c!=disc or disc%n:
                        raise ValueError(('half/poly',hn,fields))
                    k=disc//n
                    if (k>0)!=(sign=='positive'): raise ValueError((sign,k))
                    half+=1
                    positions+=count
                    widths.add(count)
                    paints.append(dict(**common,k=k,half=half,positions=positions,half_width=count,side=chunk,
                                       a_index=full,poly=poly,q2=q2,a=a,b=b,c=c))
                elif fields[0]=='R':
                    mod,disc,u,red,a,bound=map(int,fields[1:])
                    value=a*red
                    if mod!=n or disc%n or (u*u-value)%n or not half or (disc>0)!=(sign=='positive'):
                        raise ValueError(('invalid relation',hn,fields))
                    seq+=1
                    rows.append(dict(**common,k=disc//n,half=half,positions=positions,seq=seq,
                                     u_hex=f'{u%n:x}',value=value,factors=exponents(value,bound)))
                else:
                    raise ValueError(('unexpected trace',line))
            streams.append(dict(**common,half=half,positions=positions,half_width=next(iter(widths))
                                if len(widths)==1 else 'variable' if widths else 0,rows=seq))
    args.out.mkdir(exist_ok=True)
    for name,data in [('mixed_native_rows.tsv.gz',rows),('mixed_native_fills.tsv.gz',paints),
                      ('mixed_native_streams.tsv',streams)]:
        save(args.out/name,list(data[0]),data)
        print(name,len(data),hashlib.sha256((args.out/name).read_bytes()).hexdigest())


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    for name,default in [('work','/private/tmp/qs-widemix-capture'),('out',HERE),
        ('providers','/private/tmp/qs-widersign'),('stock','/private/tmp/tifa104-release052-study/stock052'),
        ('panel',HERE.parent/'dyadic_family/signed_inputs.tsv'),('a4','/private/tmp/pairproof-a4-01/liba4pair.dylib'),
        ('runner','/private/tmp/order-geometry-engine/runner'),('grid','/private/tmp/tifa104-tune-study/trained/grid')]:
        cli.add_argument('--'+name,type=Path,default=Path(default))
    cli.add_argument('--collect-only',action='store_true')
    args=cli.parse_args()
    if not args.collect_only: build(args)
    collect(args)

if __name__=='__main__':
    main()
