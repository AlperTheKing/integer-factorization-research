"""Validate worker ownership, exact call multiplicities, and error handling against real A4."""
from collections import Counter
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
from a4_parallel_build import HERE,BUILD,A4_DIR,GMP


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def prepare():
    source=HERE/'a4_parallel_trace.c'
    trace=BUILD/'liba4_parallel_trace.dylib'
    shared=['clang','-std=c11','-O2','-dynamiclib','-I'+str(GMP/'include'),'-L'+str(GMP/'lib')]
    subprocess.run([*shared,str(source),'-lgmp','-lpthread','-o',str(trace)],check=True)
    forged_source=BUILD/'a4_parallel_counterfeit.c'
    forged_source.write_text('''#include <gmp.h>
void *sa_ref_new(unsigned x){return (void*)1;}
void sa_ref_free(void *x){}
int sa_ref_extract(void *a,mpz_srcptr n,unsigned *e,mpz_ptr r,unsigned w){return 0;}
int sa_ref_full(void *ctx,mpz_srcptr n,int(*visit)(void*,mpz_srcptr,unsigned long),void*user){
  return visit(user,n,1);
}
''')
    fake=BUILD/'liba4_falsefactor.dylib'
    subprocess.run([*shared,str(forged_source),'-lgmp','-o',str(fake)],check=True)
    return trace,fake


def run(trace,policy,cap,mode,method,cases,ref=None,fault=None):
    env=dict(os.environ,SA_REAL_A4=str(A4_DIR/'liba4pair.dylib'),SA_A4_LEDGER='1',SA_A4_POLICY=policy)
    if fault is not None: env['SA_FAULT_AT']=str(fault)
    else: env.pop('SA_FAULT_AT',None)
    cmd=[BUILD/'driver_a4_parallel',BUILD/'libsa_kernel.dylib',ref or BUILD/'libsa_ref.dylib',
         trace,mode,str(method),str(cap)]
    text=''.join(f'{n:x}\n' for n,_ in cases)
    return subprocess.run(cmd,env=env,input=text,text=True,capture_output=True,timeout=20)


def check_run(trace,policy,cap,mode,method,cases):
    result=run(trace,policy,cap,mode,method,cases)
    assert result.returncode==0,result.stderr[-2000:]
    lines=result.stdout.splitlines()
    assert lines[0].startswith('setup\t') and lines[-1].startswith('rss\t') and len(lines)==len(cases)+2
    batches=[]; calls=[]
    for row in result.stderr.splitlines():
        parts=row.split()
        if parts[0]=='A4_CALL':
            _,thread,n,v,forged=parts
            assert forged=='0'
            calls.append((thread,int(n,16),int(v)))
        else:
            assert parts[0]=='A4_SHARDS'
            batches.append((calls,parts[1:]))
            calls=[]
    assert len(batches)==len(cases) and not calls
    splits=0; total=0
    for row,(n,factors),(actual,ledger) in zip(lines[1:-1],cases,batches):
        fields=row.split('\t')
        wall,cpu,extract,a4,fallback,ncalls,rejects=map(int,fields[:7])
        assert wall>=extract+a4+fallback and cpu and a4
        delivered=dict((int(p,16),int(e)) for p,e in (part.split('^') for part in fields[7].split(',') if part))
        assert delivered==factors
        small=sorted(p for p in factors if p<=997); large={p for p in factors if p>997}
        composite_tail=math.prod(p**factors[p] for p in large)
        extra=(mode!='f' and composite_tail>1 and composite_tail not in large)
        expected=Counter(factors.keys())
        if extra: expected[composite_tail]+=1
        assert Counter(p for _,p,_ in actual)==expected
        assert all((v==0)==(extra and p==composite_tail) for _,p,v in actual)
        assert all(v in (0,1,2) for _,_,v in actual)
        assert int(ledger[0],16)==n
        split,caller,helper,overall,bad=map(int,ledger[1:])
        assert split==int(cap==2 and policy!='serial' and len(small)>=(2 if policy=='always' else 40))
        expect_helper=set(small[1::2]) if split else set()
        assert {p for side,p,_ in actual if side=='H'}==expect_helper
        assert len(actual)==overall==ncalls and bool(extra)==rejects==bad
        assert caller+helper==len(small) and helper==len(expect_helper)
        splits+=split; total+=ncalls
    return splits,total


def main():
    trace,fake=prepare()
    primes=[p for p in range(2,998) if all(p%q for q in range(2,math.isqrt(p)+1))]
    vectors=[{}, {2:1}, {997:180}, {2:73,997:103}, {1009:1}, {1009:2},
             {q:2 for q in primes[:39]}, {q:1 for q in primes[:40]},
             {q:3 for q in primes[:41]}, dict.fromkeys(primes,1),
             {**dict.fromkeys(primes[::3],1),1009:1,1013:2},
             {**dict.fromkeys(primes[::2],1),2**61-1:1},
             {**dict.fromkeys(primes[1::2],1),2**127-1:1}]
    cases=[(math.prod(p**e for p,e in v.items()),v) for v in vectors]
    count=total=split=0
    for cap in (1,2):
        for mode,method in [('f',5),('r',3),('r',11),('k',3)]:
            for policy in ('serial','guard40','always'):
                s,t=check_run(trace,policy,cap,mode,method,cases)
                count+=len(cases); split+=s; total+=t
    faults=[]
    rejection=cases[9:10]
    for prime,owner in [(2,'C'),(3,'H')]:
        res=run(trace,'guard40',2,'r',3,rejection,fault=prime)
        assert res.returncode==4 and f'A4_CALL {owner} {prime:x} 0 1' in res.stderr
        assert len(res.stdout.splitlines())==1
        faults.append(dict(prime_argument=prime,real_A4_input=9,worker=owner,exit=res.returncode))
    n=1009*1013
    forged=run(trace,'guard40',2,'f',5,[(n,{})],ref=fake)
    assert forged.returncode==4 and f'A4_CALL C {n:x} 0 0' in forged.stderr and len(forged.stdout.splitlines())==1
    record=dict(executable=digest(BUILD/'driver_a4_parallel'),a4=digest(A4_DIR/'liba4pair.dylib'),
                driver_modes=['f5','r3','r11','k3'],policies=['serial','guard40','always'],
                worker_caps=[1,2],inputs=len(cases),successful_requests=count,
                paired_small_verifier_jobs=split,verified_A4_calls=total,
                synthetic_rejections=faults,forged_composite_factor=n,forged_exit=forged.returncode)
    (HERE/'a4_parallel_check.json').write_text(json.dumps(record,indent=2)+'\n')
    print(record)


if __name__=='__main__': main()
