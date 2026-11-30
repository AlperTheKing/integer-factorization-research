"""Build a generic Rust runner and optionally check its full-width factor/acceptance API."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
DEFAULT = Path('/private/tmp/qs-widersign-runner')
REF = Path('/private/tmp/parallel-ref-01')
A4 = Path('/private/tmp/pairproof-a4-01/liba4pair.dylib')
FIXTURE = r'''
#include <dlfcn.h>
#include <stdio.h>
#include <gmp.h>
#include <stdlib.h>
#include <string.h>
int parallel_factor(mpz_srcptr n, mpz_ptr p, mpz_ptr q, unsigned cap) {
    if (cap != (unsigned)atoi(getenv("EXPECTED_API"))) return -1;
    const char *how = getenv("INJECT");
    if (!strcmp(how,"error")) return -1;
    if (mpz_set_str(p,getenv("DIVISOR"),10)) return -1;
    mpz_fdiv_q(q,n,p);
    if (!strcmp(how,"wrong_product")) mpz_add_ui(q,q,2);
    if (!strcmp(how,"reversed")) mpz_swap(p,q);
    return 1;
}
int a4pair_mpz(mpz_srcptr x) {
    static int (*real)(mpz_srcptr);
    if (!real) {
        void *lib = dlopen(getenv("REAL_A4_LIB"),RTLD_NOW|RTLD_LOCAL);
        if (!lib || !(real = (int (*)(mpz_srcptr))dlsym(lib,"a4pair_mpz"))) abort();
    }
    int result = real(x);
    if (!strcmp(getenv("INJECT"),"a4_error")) result = -1;
    FILE *file = fopen(getenv("CALL_LOG"),"a");
    if (!file) abort();
    gmp_fprintf(file,"%Zx %d\n",x,result);
    fclose(file);
    return result;
}
'''


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def smoke(runner, args):
    factor = 2**160 - 2**31 - 1
    samples = [(31,2**127-1), (4294967291,factor)]
    result = {}
    def call(mode, pairs, env, expect):
        inp = ''.join(f'{p*q:x}\n' for p,q in pairs)
        proc = subprocess.run([runner,mode],env=env,input=inp,text=True,capture_output=True,timeout=90)
        if not expect:
            if proc.returncode == 0 or proc.stdout: raise ValueError((mode,proc))
            return
        if proc.returncode: raise ValueError((mode,proc.stderr))
        for row,(p,q) in zip(proc.stdout.splitlines(),pairs,strict=True):
            m,n,hp,hq,wall,cpu,pv,qv = row.split()
            if not (m==mode and [int(v,16) for v in (n,hp,hq)]==[p*q,p,q] and int(wall)>0 and
                    int(cpu)>0 and pv in ('1','2') and qv in ('1','2')):
                raise ValueError((mode,row))
    real = {**os.environ,'PAIRPROOF_REFERENCES':str(args.references),'A4PAIR_LIB':str(args.a4),
            'OMP_NUM_THREADS':'1'}
    for mode in ('stock1','stock2','retained1','retained2','msiqs1','msiqs2','flint1','flint2',
                 'qsieve1','qsieve2','parifactor1'):
        call(mode,samples,real,True)
        result[mode] = '132 and 192 bits; sorted checked factors'
    with tempfile.TemporaryDirectory() as temp:
        work=Path(temp)
        source,verify,log = work/'mock.c',work/'mock.dylib',work/'calls'
        source.write_text(FIXTURE)
        subprocess.run(['clang','-std=c11','-dynamiclib',str(source),'-I'+str(args.gmp/'include'),
                        '-L'+str(args.gmp/'lib'),'-lgmp','-o',str(verify)],check=True)
        for lib in ('retained','msiqs'): (work/(lib+'.dylib')).symlink_to(verify)
        for label,mode,p,q,cap,accepted,count in [
            ('reversed','retained2',61,factor,2,True,2),
            ('msiqs_cap','msiqs2',61,factor,1,True,2),
            ('composite','retained1',9,factor,1,False,2),
            ('same','retained1',2**83-1,2**83-1,1,False,0),
            ('wrong_product','retained1',61,factor,1,False,0),
            ('error','retained1',61,factor,1,False,0),
            ('a4_error','retained1',61,factor,1,False,2)]:
            env={**real,'PAIRPROOF_REFERENCES':str(work),'A4PAIR_LIB':str(verify),
                 'REAL_A4_LIB':str(args.a4),'EXPECTED_API':str(cap),'DIVISOR':str(p),
                 'INJECT':label,'CALL_LOG':str(log)}
            log.write_text('')
            call(mode,[(p,q)],env,accepted)
            rows=[(int(n,16),int(v)) for n,v in (row.split() for row in log.read_text().splitlines())]
            if len(rows)!=count or (rows and [n for n,_ in rows] != [p,q]):
                raise ValueError((label,rows))
            if label=='composite' and (rows[0][1]!=0 or rows[1][1] not in (1,2)): raise ValueError(rows)
            if label=='a4_error' and [v for _,v in rows]!=[-1,-1]: raise ValueError(rows)
            result['inject_'+label]={'accepted':accepted,'A4_calls':rows}
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name,default in [('flint','/private/tmp/asal-flint-dev/prefix'),
        ('pari','/private/tmp/tifa104-pari-paired-lib'),('gmp','/opt/homebrew/opt/gmp'),
        ('mpfr','/opt/homebrew/opt/mpfr'),('out',DEFAULT),('references',REF),('a4',A4)]:
        parser.add_argument('--'+name,type=Path,default=Path(default))
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    for name in ('gmp','mpfr','flint','pari','a4','references'): setattr(args,name,getattr(args,name).resolve())
    cc=['clang','-std=c11','-O3','-Wall','-Wextra','-Werror','-fno-vectorize','-fno-slp-vectorize']
    cc += ['-I'+str(p/'include') for p in (args.flint,args.pari,args.gmp,args.mpfr)]
    objs,commands=[],[]
    for src in ('verify','reference_pari'):
        obj=args.out/(src+'.o')
        commands.append([*cc,'-c',str(HERE/(src+'.c')),'-o',str(obj)])
        objs.append(obj)
    pari=args.pari/'lib/libpari.a'
    expected=json.loads((HERE.parent/'race_extra-build.json').read_text())['sha256']['libpari.a']
    if sha(pari)!=expected: raise ValueError('single-engine PARI archive differs from the pinned control')
    exe=args.out/'runner'
    rust=['rustc','--edition=2021','-C','opt-level=3','-C','target-cpu=generic','-C','panic=abort',
          '-C','no-vectorize-loops','-C','no-vectorize-slp',str(HERE/'runner.rs')]
    rust += ['-Clink-arg='+str(obj) for obj in [*objs,pari]]
    for lib in (args.flint/'lib',args.gmp/'lib'):
        rust += ['-L','native='+str(lib),'-Clink-arg=-Wl,-rpath,'+str(lib)]
    commands.append([*rust,'-l','dylib=flint','-l','dylib=gmp','-o',str(exe)])
    for cmd in commands: subprocess.run(cmd,check=True)
    paths=[exe,HERE/'runner.rs',HERE/'runner_build.py',HERE/'verify.c',HERE/'reference_pari.c',pari,
           args.a4,args.gmp/'lib/libgmp.dylib',args.flint/'lib/libflint.dylib']
    paths += [args.references/(name+'.dylib') for name in ('stock','retained','msiqs')]
    manifest={'sha256':{str(p):sha(p) for p in paths},'commands':commands}
    (args.out/'runner-build.json').write_text(json.dumps(manifest,indent=2)+'\n')
    if args.check:
        result=smoke(exe,args)
        (args.out/'runner-check.json').write_text(json.dumps(result,indent=2)+'\n')
        print('Validation checks passed:',len(result))
    print(exe,sha(exe))

if __name__=='__main__':
    main()
