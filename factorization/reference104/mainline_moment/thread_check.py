"""Audit actual OS threads and polynomial work in official and strict-cap msiqs, without timing comparisons."""
import argparse
import csv
import json
import os
from pathlib import Path
import subprocess

from thread_pool import apply, replace_once

HERE=Path(__file__).resolve().parent
FIELDS='attempted created joined peak_total peak_sieving caller_polys child_polys positive_polys negative_polys child_live active'.split()
EXTERN='''
#include <pthread.h>
extern int thread_probe_create(pthread_t *,const pthread_attr_t *,void *(*)(void *),void *);
extern int thread_probe_join(pthread_t,void **);
extern void thread_probe_poly(int);
extern void thread_probe_poly_done(void);
'''


def build(source,dest,refs,mode):
    dest.mkdir(exist_ok=True,parents=True)
    for f in source.iterdir():
        if f.is_file() and f.suffix in ('.c','.h'):
            (dest/f.name).write_bytes(f.read_bytes())
    if mode!='official':
        apply(dest)
    info=json.loads((refs/'build.json').read_text())
    cmd=next(c for c in info['commands'] if c[-1].endswith('/msiqs.dylib')).copy()
    for file in ('siqs.c','lanczos.c','tinyecm64.c','pr32_iter.c'):
        idx=next(i for i,c in enumerate(cmd) if c.endswith('/'+file))
        cmd[idx]=str(dest/file)
    for file in ('psiqs_inc.c','planczos_inc.c'):
        p=dest/file
        text=p.read_text().replace('pthread_create(', 'thread_probe_create(').replace('pthread_join(', 'thread_probe_join(')
        p.write_text(EXTERN+'\n'+text)
    p=dest/'siqs.c'
    body=p.read_text()
    start=body.index('static void siqs_sieve_polynomial(siqs_ctx_t *ctx, siqs_poly_t *poly) {')
    end=body.index('\n}',start)
    poly=body[start:end]
    if '\n  return' in poly: raise ValueError('unexpected early exit in instrumented sieve')
    brace=poly.index('{')+1
    poly=poly[:brace]+'\n  thread_probe_poly(mpz_sgn(ctx->kn));'+poly[brace:]+'\n  thread_probe_poly_done();'
    p.write_text(EXTERN+'\n'+body[:start]+poly+body[end:])
    bridge=dest/'bridge.c'
    bsrc=(HERE.parent/'parallel_ref.c').read_text()
    marker='    uint32_t count = 0;'
    bsrc=replace_once(bsrc,marker,'    thread_probe_start();\n'+marker)
    marker='    gmp_siqs_free(f, count);'
    bsrc=replace_once(bsrc,marker,marker+'\n    thread_probe_report();')
    bridge.write_text('extern void thread_probe_start(void);\nextern void thread_probe_report(void);\n'+bsrc)
    idx=next(i for i,c in enumerate(cmd) if c.endswith('/parallel_ref.c'))
    cmd[idx:idx+1]=[str(bridge),str(HERE/'thread_probe.c')]
    cmd[1:1]=['-I'+str(dest),'-DNATIVE_MODEL=3' if mode=='quarter' else '-DNATIVE_MODEL=0']
    cmd[-1]=str(dest/'retained.dylib')
    subprocess.run(cmd,check=True)


def run(a,mode,row,cap,fail):
    hn=row['n_hex']
    env={**os.environ,'PAIRPROOF_REFERENCES':str(a.work/mode),'OMP_NUM_THREADS':'1'}
    if fail: env['MSIQS_CHECK_CREATE_FAILURE']='1'
    req='retained'+str(cap)
    done=subprocess.run([a.runner,req],input=hn+'\n',text=True,capture_output=True,env=env,timeout=45)
    if done.returncode: raise ValueError((mode,cap,hn,done.stderr[-1200:]))
    m,n,p,q,wall,cpu,ap,aq=done.stdout.split()
    if [m,n,p,q]!=[req,hn,row['p_hex'],row['q_hex']] or ap not in ('1','2') or aq not in ('1','2'):
        raise ValueError(done.stdout)
    trace,=[line.split()[1:] for line in done.stderr.splitlines() if line.startswith('THREAD ')]
    r=dict(zip(FIELDS,map(int,trace),strict=True))
    if (r['created']!=r['joined'] or r['active'] or r['child_live'] or
        r['caller_polys']+r['child_polys']!=r['positive_polys']+r['negative_polys'] or
        r['peak_sieving']>r['peak_total']): raise ValueError(r)
    if fail:
        valid=r['attempted']>0 and r['created']==0 and r['peak_total']==1 and r['caller_polys']>0
    elif cap==1:
        valid=r['peak_total']==1 and r['caller_polys']>0
    elif mode=='official':
        valid=r['peak_total']==3 and r['child_polys']>0 and r['peak_sieving']==2
    else:
        valid=r['peak_total']==2 and r['peak_sieving']==2 and r['caller_polys']>0 and r['child_polys']>0
    if not valid: raise ValueError((mode,hn,cap,fail,r))
    return dict(mode=mode,bits=row['bits'],n_hex=hn,cap_argument=cap,create_failure=int(fail),**r)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for name,default in [('src','/private/tmp/asal-reference104-msiqs'),('work','/private/tmp/msiqs-callworker-check'),
                         ('signed','/private/tmp/qs-mainline-moment/quarter/src'),('ref','/private/tmp/parallel-ref-01'),
                         ('runner','/private/tmp/qs-widersign-runner/runner'),('inputs',HERE.parent/'wider_sign/inputs.tsv'),
                         ('out',HERE/'thread_evidence.tsv')]:
        ap.add_argument('--'+name,type=Path,default=Path(default))
    ap.add_argument('--signed-cases',nargs='+',help='signed cutoff QA moduli from the supplied manifest')
    ap.add_argument('--mode',choices=('all','basic','signed'),default='all')
    a=ap.parse_args()
    with a.inputs.open() as f:
        rows=list(csv.DictReader(f,delimiter='\t'))
    selected=[]
    for width in (132,160,192):
        selected.append(next(r for r in rows if int(r['bits'])==width and r['group']=='unconditional'))
    result=[]
    if a.mode!='signed':
        for mode in ('official','strict'):
            build(a.src,a.work/mode,a.ref,mode)
            for r in selected:
                for cap in (1,2):
                    result.append(run(a,mode,r,cap,False))
            if mode=='strict':
                result.append(run(a,mode,selected[0],2,True))
    if a.mode!='basic':
        build(a.signed,a.work/'quarter',a.ref,'quarter')
        ids=a.signed_cases or ['b0218117947c7477494d529d9ddd1085f',
                               '800fb2adf74f63295f567a978b80456fb64700ff',
                               '8fc18d3cc42521c5ba207bd347f37193a1ace21bdf26c4af']
        for n in ids:
            r=next(r for r in rows if r['n_hex']==n)
            result.append(run(a,'quarter',r,2,False))
        if not any(r['negative_polys']>0 and r['mode']=='quarter' for r in result):
            raise ValueError('supply a naturally negative release input using --signed-cases')
    with a.out.open('w') as f:
        w=csv.DictWriter(f,result[0],delimiter='\t',lineterminator='\n')
        w.writeheader();w.writerows(result)
    print(len(result),'scope and factor checks passed',a.out)

if __name__=='__main__':
    main()
