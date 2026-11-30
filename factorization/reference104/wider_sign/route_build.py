"""Build a release-only signed selector and the fixed Rust factor-provider route."""
import argparse
import ctypes
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile

HERE=Path(__file__).resolve().parent

SCORE=r'''
int wide_route_sign(mpz_srcptr n) {
    if (mpz_sgn(n)<=0 || mpz_even_p(n) || mpz_sizeinbase(n,2)!=192) return 0;
    tifa_tuning_set_dir("");
    siqs_params_t settings;
    set_siqs_params_to_default(n,&settings);
    uint32_t magnitude,known,res[KS_NPRIMES];
    int8_t legendre[KS_NPRIMES];
    int s=signed_native_pick(n,settings.nprimes_in_base,&magnitude,res,legendre,&known);
    return s*(int)magnitude;
}
'''
MOCK=r'''
#include <stdio.h>
#include <gmp.h>
#include <stdlib.h>
static void emit(const char *tag,mpz_srcptr n,unsigned cap) {
    FILE *log=fopen(getenv("ROUTE_CALLS"),"a"); if(!log) abort();
    gmp_fprintf(log,"%s %Zx %u\n",tag,n,cap); fclose(log);
}
int wide_route_sign(mpz_srcptr n) { emit("score",n,0); return atoi(getenv("ROUTE_SIGN")); }
int parallel_factor(mpz_srcptr n, mpz_ptr p, mpz_ptr q, unsigned cap) {
    emit(TAG,n,cap);
    if(getenv("ROUTE_FAIL")) return 0;
    mpz_set_str(p,getenv("ROUTE_DIVISOR"),10); mpz_fdiv_q(q,n,p); return 1;
}
'''


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def build(a):
    info=json.loads((a.native/'providers-build.json').read_text())
    base=info['balanced/m3/retained.dylib']['command']
    inputs=a.native/'objects/m3'
    # Use exactly the widened release score helper used by native balanced m3.
    siqs=(inputs/'siqs.c').read_text()
    first=siqs.index('static int signed_native_pick(')
    end=siqs.index('\nsiqs_sieve_t* signed_alloc_siqs_sieve',first)
    src=a.out/'score.c'
    src.write_text('#include <gmp.h>\n#include "funcs.h"\n#include "tuning.h"\n#include "siqs.h"\n'
                   +siqs[first:end]+SCORE)
    selector=a.out/'selector.dylib'
    cmd=base.copy()
    cmd[cmd.index('-Wl,-exported_symbol,_parallel_factor')]='-Wl,-exported_symbol,_wide_route_sign'
    cmd[cmd.index(str(a.native/'balanced_bridge.c'))]=str(src)
    cmd[1:1]=['-DSIGN_MODE=3','-Wl,-dead_strip']
    cmd[-1]=str(selector)
    subprocess.run(cmd,check=True)
    route=a.out/'retained.dylib'
    m3=a.native/'balanced/m3/retained.dylib'
    if sha(m3)!=info['balanced/m3/retained.dylib']['sha256']: raise ValueError('m3 differs from release manifest')
    defaults=dict(WIDE_ROUTE_DEFAULT_M3=str(m3),WIDE_ROUTE_DEFAULT_MSIQS=str(a.msiqs),WIDE_ROUTE_DEFAULT_SELECTOR=str(selector))
    rust=['rustc','--edition=2021','--crate-type=cdylib','-C','opt-level=3','-C','target-cpu=generic',
          '-C','panic=abort','-C','no-vectorize-loops','-C','no-vectorize-slp',str(HERE/'route.rs'),
          '-L','native='+str(a.gmp/'lib'),'-l','dylib=gmp','-Clink-arg=-Wl,-rpath,'+str(a.gmp/'lib'),'-o',str(route)]
    subprocess.run(rust,env={**os.environ,**defaults},check=True)
    pins=[HERE/'route.rs',HERE/'route_build.py',src,route,m3,selector,a.msiqs,a.gmp/'lib/libgmp.dylib']
    pins += [Path(k) for k in cmd if k.endswith(('.o','.a'))]
    return {'commands':[cmd,rust],'defaults':defaults,'sha256':{str(p):sha(p) for p in pins}}


def check(a):
    base={**os.environ,'PAIRPROOF_REFERENCES':str(a.out),'OMP_NUM_THREADS':'1'}
    q=2**160-2**31-1
    pairs=[(31,2**127-1),(4294967291,q)]
    def request(pair,cap,env,success):
        p,q=pair
        data=f'{p*q:x}\n'
        res=subprocess.run([a.runner,'retained'+str(cap)],input=data,env=env,
                           capture_output=True,text=True,timeout=30)
        if bool(res.returncode)==success: raise ValueError((pair,res))
        if success:
            mode,n,hp,hq,wall,cpu,pv,qv=res.stdout.split()
            if [n,hp,hq]!=[f'{v:x}' for v in (p*q,p,q)] or pv not in ('1','2') or qv not in ('1','2'):
                raise ValueError(res)
        elif res.stdout: raise ValueError(res)
    for pair in pairs:
        for cap in (1,2): request(pair,cap,base,True)
    checks=[]
    with tempfile.TemporaryDirectory() as name:
        root=Path(name)
        c=root/'mock.c';c.write_text(MOCK)
        for tag in ('m3','msiqs','score'):
            subprocess.run(['clang','-std=c11','-dynamiclib','-DTAG="'+tag+'"','-I'+str(a.gmp/'include'),
                            str(c),'-L'+str(a.gmp/'lib'),'-lgmp','-o',str(root/(tag+'.dylib'))],check=True)
        log=root/'log'
        env={**base,'ROUTE_CALLS':str(log),'WIDE_ROUTE_M3':str(root/'m3.dylib'),
             'WIDE_ROUTE_MSIQS':str(root/'msiqs.dylib'),'WIDE_ROUTE_SELECTOR':str(root/'score.dylib')}
        for pair,cap,k,fail,want in [
            (pairs[0],1,1,False,['m3']), (pairs[0],2,1,False,['m3']),
            (pairs[1],1,1,False,['score','msiqs']), (pairs[1],1,-1,False,['score','m3']),
            (pairs[1],2,1,False,['m3']), (pairs[1],1,0,False,['score']),
            (pairs[1],1,1,True,['score','msiqs']), (pairs[1],1,-1,True,['score','m3'])]:
            log.write_text('')
            inp={**env,'ROUTE_SIGN':str(k),'ROUTE_DIVISOR':str(pair[0])}
            if fail: inp['ROUTE_FAIL']='1'
            request(pair,cap,inp,not fail and k!=0)
            lines=[row.split() for row in log.read_text().splitlines()]
            if [v[0] for v in lines]!=want or any(int(h,16)!=pair[0]*pair[1] or
                       int(t)!=(0 if who=='score' else cap) for who,h,t in lines):
                raise ValueError(lines)
            checks.append((int(pair[0]*pair[1]).bit_length(),cap,k,fail,want))
    return checks


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name,path in [('out','/private/tmp/qs-widersign-route'),('native','/private/tmp/qs-widersign'),
                      ('msiqs','/private/tmp/parallel-ref-01/msiqs.dylib'),('gmp','/opt/homebrew/opt/gmp'),
                      ('runner','/private/tmp/qs-widersign-runner/runner')]:
        parser.add_argument('--'+name,type=Path,default=Path(path))
    parser.add_argument('--check',action='store_true')
    a=parser.parse_args()
    for key,val in vars(a).items():
        if isinstance(val,Path): setattr(a,key,val.resolve())
    a.out.mkdir(parents=True,exist_ok=True)
    pins=build(a)
    (a.out/'route-build.json').write_text(json.dumps(pins,indent=2)+'\n')
    if a.check:
        (a.out/'route-check.json').write_text(json.dumps(check(a),indent=2)+'\n')
    print('Mounted',a.out/'retained.dylib',sha(a.out/'retained.dylib'))

if __name__=='__main__':
    main()
