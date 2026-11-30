"""Check the new schedule against exact labels, genuine A4 decisions, and an instrumented rendezvous."""
from collections import Counter
import json
import math
import os
from pathlib import Path
import subprocess
from a4_parallel_build import HERE,BUILD,A4_DIR,GMP,sha,replace


def traces():
    parent=(HERE/'a4_parallel_trace.c').read_text()
    marker='int a4pair_mpz(mpz_srcptr n)'
    rendezvous='''static pthread_mutex_t gate_lock=PTHREAD_MUTEX_INITIALIZER;
static pthread_cond_t gate_cond=PTHREAD_COND_INITIALIZER;
static unsigned gate_mask=0;
static void rendezvous(mpz_srcptr n) {
    if (!getenv("SA_TEST_RENDEZVOUS")) return;
    int main=pthread_main_np();
    if (!((main && mpz_cmp_ui(n,997)>0) || (!main && mpz_cmp_ui(n,997)<=0))) abort();
    pthread_mutex_lock(&gate_lock);
    gate_mask|=main ? 1U : 2U;
    pthread_cond_broadcast(&gate_cond);
    while (gate_mask!=3) pthread_cond_wait(&gate_cond,&gate_lock);
    pthread_mutex_unlock(&gate_lock);
}
'''
    src=BUILD/'a4_overlap_trace.c'
    src.write_text(replace(replace(parent,marker,rendezvous+marker),
                           '    pthread_once(&once,init);','    pthread_once(&once,init);\n    rendezvous(n);'))
    dso=BUILD/'liba4_overlap_trace.dylib'
    common=['clang','-std=c11','-O2','-dynamiclib','-I'+str(GMP/'include'),'-L'+str(GMP/'lib')]
    subprocess.run([*common,str(src),'-lgmp','-lpthread','-o',str(dso)],check=True)
    # The fake extractor is exact. Its full-factor fallback hands the same
    # composite back as a prime, ensuring reconstruction alone would pass.
    fake=BUILD/'a4_overlap_counterfeit.c'
    fake.write_text('''#include <gmp.h>
#include <string.h>
void *sa_ref_new(unsigned m){return (void*)1;}
void sa_ref_free(void *x){}
int sa_ref_extract(void *ctx,mpz_srcptr n,unsigned *e,mpz_ptr r,unsigned workers){
  mpz_set(r,n); memset(e,0,168*sizeof(*e)); unsigned i=0;
  for(unsigned p=2;p<=997;p++){unsigned d=2;while(d*d<=p && p%d)d++;
    if(d*d<=p)continue;
    while(mpz_divisible_ui_p(r,p)){e[i]++;mpz_divexact_ui(r,r,p);} i++;}
  return i==168;
}
int sa_ref_full(void *ctx,mpz_srcptr n,int(*visit)(void*,mpz_srcptr,unsigned long),void*user){
  return visit(user,n,1);
}
''')
    fraud=BUILD/'liba4_overlap_counterfeit.dylib'
    subprocess.run([*common,str(fake),'-lgmp','-o',str(fraud)],check=True)
    return dso,fraud


def run(trace,mode,method,cap,policy,cases,ref=None,fault=None,barrier=False):
    env=dict(os.environ,SA_A4_POLICY=policy,SA_A4_LEDGER='1',SA_A4_SPANS='1',
             SA_REAL_A4=str(A4_DIR/'liba4pair.dylib'))
    for key,value in [('SA_FAULT_AT',str(fault) if fault else None),('SA_TEST_RENDEZVOUS','1' if barrier else None)]:
        if value is None: env.pop(key,None)
        else: env[key]=value
    cmd=[BUILD/'driver_a4_overlap',BUILD/'libsa_kernel.dylib',ref or BUILD/'libsa_ref.dylib',
         trace,mode,str(method),str(cap)]
    return subprocess.run(cmd,env=env,input=''.join(f'{n:x}\n' for n,_ in cases),
                          text=True,capture_output=True,timeout=10)


def check(run_result,cases,mode,cap,policy):
    assert run_result.returncode==0,run_result.stderr[-3000:]
    rows=run_result.stdout.splitlines()
    assert len(rows)==len(cases)+2 and rows[0].startswith('setup\t') and rows[-1].startswith('rss\t')
    ledger=[]; current=[]; spans=None
    for line in run_result.stderr.splitlines():
        fields=line.split()
        if fields[0]=='A4_CALL':
            _,side,n,result,override=fields; assert override=='0'
            current.append((side,int(n,16),int(result)))
        elif fields[0]=='A4_SPANS':
            assert spans is None; spans=fields[1:]
        else:
            assert fields[0]=='A4_SHARDS' and spans is not None
            ledger.append((current,spans,fields[1:])); current=[];spans=None
    assert len(ledger)==len(cases) and not current and spans is None
    totals=Counter(); intersections=[]
    for row,(n,factors),(observed,span,counts) in zip(rows[1:-1],cases,ledger):
        nums=row.split('\t')
        wall,cpu,extract,verify,fallback,events,fail=map(int,nums[:7])
        assert wall>=extract+verify+fallback and cpu>0 and verify>0
        written={int(p,16):int(e) for p,e in (item.split('^') for item in nums[7].split(',') if item)}
        assert written==factors
        small=sorted(p for p in factors if p<=997)
        tail=math.prod(p**e for p,e in factors.items() if p>997)
        rejected=mode!='f' and tail>1 and tail not in factors
        expected=Counter(factors.keys())
        if rejected: expected[tail]+=1
        assert Counter(p for _,p,_ in observed)==expected
        assert all(v in (0,1,2) and ((v==0)==(rejected and p==tail)) for _,p,v in observed)
        assert int(counts[0],16)==int(span[0],16)==n
        split,caller,helper,calls,rejects=map(int,counts[1:])
        expected_split=2 if cap==2 and tail>1 and policy=='overlap24' and len(small)>=24 else (
            1 if cap==2 and policy!='serial' and len(small)>=40 else 0)
        assert split==expected_split
        expected_help=set(small) if split==2 else set(small[1::2]) if split==1 else set()
        assert {p for side,p,_ in observed if side=='H'}==expected_help
        assert helper==len(expected_help) and helper+caller==len(small)
        assert events==calls==len(observed) and bool(rejected)==rejects==fail
        h,t,x,xf=map(int,span[1:])
        if split==2:
            assert h>0 and t>0 and 0<=xf<=x<=min(h,t) and xf<=fallback
            intersections.append((h,t,x,xf))
        else: assert (h,t,x,xf)==(0,0,0,0)
        totals.update(requests=1,calls=calls,whole_helper=int(split==2),guarded_split=int(split==1),
                      observed_overlap=int(x>0),observed_fallback_overlap=int(xf>0))
    return totals,intersections


def main():
    trace,fake=traces()
    primes=[p for p in range(2,998) if all(p%q for q in range(2,math.isqrt(p)+1))]
    small={k:{p:2 for p in primes[:k]} for k in [0,2,23,24,25,39,40,41,168]}
    tails=[{}, {1009:1},{1009:2,1013:1},{2**127-1:1}]
    vectors=[a|t for a in small.values() for t in tails]
    cases=[(math.prod(p**e for p,e in v.items()),v) for v in vectors]
    sums=Counter()
    for mode,method in [('f',5),('r',3),('r',11),('k',3)]:
        for cap in (1,2):
            for policy in ('overlap24','guard40','serial'):
                result=run(trace,mode,method,cap,policy,cases)
                totals,_=check(result,cases,mode,cap,policy); sums.update(totals)
    rendezvous=[]
    prime_tail=[cases[-1]]
    for mode,method in [('f',5),('r',3),('k',3)]:
        result=run(trace,mode,method,2,'overlap24',prime_tail,barrier=True)
        _,spans=check(result,prime_tail,mode,2,'overlap24')
        h,t,x,xf=spans[0];assert x>0
        rendezvous.append(dict(mode=mode+str(method),helper_ns=h,tail_ns=t,intersection_ns=x))
    fault=run(trace,'r',3,2,'overlap24',prime_tail,fault=3)
    assert fault.returncode==4 and 'A4_CALL H 3 0 1' in fault.stderr and len(fault.stdout.splitlines())==1
    bogus_case=[cases[-2]]
    bogus=run(trace,'r',3,2,'overlap24',bogus_case,ref=fake)
    forged=1009**2*1013
    assert bogus.returncode==4 and bogus.stderr.count(f'A4_CALL C {forged:x} 0 0')==2
    assert bogus.stderr.count('A4_CALL H ')==168 and len(bogus.stdout.splitlines())==1
    record=dict(driver=sha(BUILD/'driver_a4_overlap'),a4=sha(A4_DIR/'liba4pair.dylib'),cases=len(cases),
                methods=['f5','r3','r11','k3'],caps=[1,2],policies=['overlap24','guard40','serial'],
                totals=dict(sums),forced_rendezvous=rendezvous,helper_reject_status=fault.returncode,
                forged_residual=forged,forged_reject_status=bogus.returncode,
                forged_helper_calls_before_aborting=168)
    (HERE/'a4_overlap_check.json').write_text(json.dumps(record,indent=2)+'\n')
    print(record)


if __name__=='__main__': main()
