"""Separately compare A4 work order, SQFT3, and 64-round MR on the certified factor pairs."""
import argparse
from collections import Counter, defaultdict
import csv
import ctypes as C
import gzip
from hashlib import sha256
import json
from pathlib import Path
import random
import shutil
from statistics import mean, median
import subprocess
import sys

HERE=Path(__file__).resolve().parent
PAIR=HERE.parent/'pairproof'
OUT=Path('/private/tmp/qs-norm-a4-order')
BASE=Path('/private/tmp/pairproof-a4-01')
PINS=json.loads((PAIR/'a4-build.json').read_text())
NAMES=('prime_first','default','sqft3','mr64')
EXT='.dylib' if sys.platform=='darwin' else '.so'
NATIVE=r'''
#define _DARWIN_C_SOURCE 1
#define _POSIX_C_SOURCE 200809L
#include <gmp.h>
#include <stdint.h>
#include <stdlib.h>
#include <time.h>
static uint64_t tick(void) {
#ifdef __APPLE__
    return clock_gettime_nsec_np(CLOCK_UPTIME_RAW);
#else
    struct timespec t;
    if(clock_gettime(CLOCK_MONOTONIC,&t)) abort();
    return (uint64_t)t.tv_sec*UINT64_C(1000000000)+(uint64_t)t.tv_nsec;
#endif
}
typedef int (*testfn)(mpz_srcptr);
int time_pair(const char *left,const char *right,testfn fn,int *pv,int *qv,uint64_t *elapsed) {
    mpz_t p,q;mpz_inits(p,q,NULL);
    int ok=mpz_set_str(p,left,16)==0 && mpz_set_str(q,right,16)==0;
    if(ok) {
        uint64_t start=tick();
        *pv=fn(p);*qv=fn(q);
        *elapsed=tick()-start;
    }
    mpz_clears(p,q,NULL);return ok;
}
'''


def sha(p): return sha256(Path(p).read_bytes()).hexdigest()


def prepare(a):
    rel=Path('speedup/anchor4/v2');src=a.base/rel/'a4v2.c';official=a.base/('liba4pair'+EXT)
    local=json.loads((a.base/'a4-build.json').read_text())
    for key in ('revision','input_hashes','embedded_sha256','bridge_sha256'):
        if local[key]!=PINS[key]: raise ValueError(('local A4 source disagrees with published hashes',key))
    assert sha(src)==PINS['embedded_sha256'] and sha(official)==local['library_sha256']
    assert sha(PAIR/'a4_bridge.c')==PINS['bridge_sha256']
    a.out.mkdir(exist_ok=True,parents=True);clone=a.out/'clone';destination=clone/rel/'a4v2.c'
    for path,expected in PINS['input_hashes'].items():
        f=a.base/path; target=clone/path;target.parent.mkdir(parents=True,exist_ok=True)
        if f!=src:
            assert sha(f)==expected;shutil.copyfile(f,target)
    body=src.read_text();before='static int a4_prime_first = 1;'
    assert body.count(before)==1 and body.count('static _Thread_local const char *a4_why')==1
    destination.write_text(body.replace(before,'static int a4_prime_first = 0;'))
    assert destination.read_text().replace('static int a4_prime_first = 0;',before)==body
    bridge=a.out/'challenger.c'
    wrapper=(PAIR/'a4_bridge.c').read_text();end=wrapper.index('static int tiny_verdict(')
    bridge.write_text(wrapper[:end].replace('int a4pair_mpz(', 'int default_a4pair_mpz('))
    variant=a.out/('liba4default'+EXT)
    # The build manifest beside the running DSO describes its toolchain. Replace
    # checkout-dependent paths structurally, regardless of the original working directory.
    cmd=list(local['command'])
    def find(pred):
        positions=[i for i,v in enumerate(cmd) if pred(v)]
        if len(positions)!=1: raise ValueError(('ambiguous A4 compiler argument',positions,cmd))
        return positions[0]
    v2_arg=find(lambda v:v.startswith('-I') and Path(v[2:]).parts[-3:]==rel.parts)
    gmp_inc=find(lambda v:v.startswith('-I') and Path(v[2:]).name=='include')
    gmp_lib=find(lambda v:v.startswith('-L'))
    bridge_arg=find(lambda v:Path(v).name=='a4_bridge.c')
    gmp=a.gmp or Path(cmd[gmp_lib][2:]).parent
    if not (gmp/'include/gmp.h').exists():
        if a.gmp: raise ValueError(('GMP header absent',a.gmp))
        gmp=Path(subprocess.check_output(['pkg-config','--variable=prefix','gmp'],text=True).strip())
    cmd[v2_arg]='-I'+str(clone/rel);cmd[gmp_inc]='-I'+str(gmp/'include');cmd[gmp_lib]='-L'+str(gmp/'lib');cmd[bridge_arg]=str(bridge)
    cmd=[v.replace('liba4pair'+EXT,'liba4default'+EXT) if v.startswith('-Wl,') else v for v in cmd]
    cmd[cmd.index('-o')+1]=str(variant);subprocess.run(cmd,check=True)
    timer=a.out/'timer.c';timer.write_text(NATIVE)
    lib=a.out/('timer'+EXT)
    clock_cmd=['clang','-std=c11','-O3','-dynamiclib' if sys.platform=='darwin' else '-shared','-fPIC',
               '-fno-vectorize','-fno-slp-vectorize','-I'+str(gmp/'include'),str(timer),'-L'+str(gmp/'lib'),'-lgmp','-o',str(lib)]
    subprocess.run(clock_cmd,check=True)
    pins={str(p):sha(p) for p in [src,official,bridge,destination,variant,lib,timer,Path(__file__),
          HERE/'inputs.tsv',HERE/'panel.py',PAIR/'a4_bridge.c',PAIR/'a4-build.json',a.base/'a4-build.json']}
    (a.out/'manifest.json').write_text(json.dumps(dict(pins=pins,commands=[cmd,clock_cmd],revision=PINS['revision'],
                                      release_hash_matches_archive=sha(official)==PINS['library_sha256']),indent=2)+'\n')


def open_methods(a):
    release=C.CDLL(str(a.base/('liba4pair'+EXT)));variant=C.CDLL(str(a.out/('liba4default'+EXT)))
    t=C.CDLL(str(a.out/('timer'+EXT))).time_pair
    t.argtypes=[C.c_char_p,C.c_char_p,C.c_void_p,C.POINTER(C.c_int),C.POINTER(C.c_int),C.POINTER(C.c_uint64)]
    fn=dict(prime_first=release.a4pair_mpz,default=variant.default_a4pair_mpz,sqft3=release.sqftpair_mpz,mr64=release.mrpair_mpz)
    def check(method,p,q):
        v,w,c=C.c_int(),C.c_int(),C.c_uint64()
        assert t(p.encode(),q.encode(),fn[method],C.byref(v),C.byref(w),C.byref(c))==1 and c.value>0
        return v.value,w.value,c.value
    return check


def save(p,rows):
    with (gzip.open(p,'wt') if p.suffix=='.gz' else p.open('w')) as f:
        w=csv.DictWriter(f,list(rows[0]),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rows)


def read_panel():
    with (HERE/'inputs.tsv').open() as f: allrows=list(csv.DictReader(f,delimiter='\t'))
    cases=[r for r in allrows if r['group']=='balanced']; warm=[r for r in allrows if r['group']=='warm']
    primes=[r[k] for r in cases for k in ('p_hex','q_hex')]
    assert len(cases)==80 and len(set(primes))==len(primes)==160 and len(warm)==10
    assert not set(primes).intersection(r[k] for r in warm for k in ('p_hex','q_hex'))
    for r in cases:
        p,q,n=(int(r[k],16) for k in ('p_hex','q_hex','n_hex'));width=int(r['bits'])
        assert 64<p.bit_length()==q.bit_length()==width//2 and p<q and p*q==n
    return cases,warm


def run(a):
    manifest=json.loads((a.out/'manifest.json').read_text());assert all(sha(k)==v for k,v in manifest['pins'].items())
    cases,warm=read_panel();call=open_methods(a);small={}
    for method in NAMES:
        small[method]={}
        for p,q in [(2,97),(9,15)]:
            u,v,_=call(method,f'{p:x}',f'{q:x}');assert (u,v)==((1,1) if p==2 else (0,0))
            small[method][f'{p},{q}']=[u,v]
    reps=7;rows=[]
    for r in warm:
        for m in NAMES: assert min(call(m,r['p_hex'],r['q_hex'])[:2])>0
    for rep in range(reps):
        order=cases.copy();random.Random(f'sieve-norm-a4/{rep}').shuffle(order)
        for i,r in enumerate(order):
            seq=list(NAMES if (rep+i//4)%2==0 else reversed(NAMES));shift=(rep+i)%4;seq=seq[shift:]+seq[:shift]
            for pos,m in enumerate(seq):
                pv,qv,wall=call(m,r['p_hex'],r['q_hex']);assert {pv,qv}<={1,2}
                rows.append(dict(seed=r['seed'],bits=r['bits'],idx=r['index'],n_hex=r['n_hex'],p_hex=r['p_hex'],q_hex=r['q_hex'],
                                 repeat=rep,order=pos,method=m,p_status=pv,q_status=qv,pair_ns=wall))
    save(HERE/'a4_pair_calls.tsv.gz',rows)
    output=[]
    for bits in ('all','144','156','168','180','192'):
        sets={}
        for m in NAMES:
            selected=[r for r in rows if r['method']==m and bits in ('all',r['bits'])]
            by=defaultdict(list)
            for s in selected:by[s['n_hex']].append(s['pair_ns'])
            assert {len(v) for v in by.values()}=={reps}
            sets[m]=mean(median(v) for v in by.values())
        for m in NAMES:
            selected=[r for r in rows if r['method']==m and bits in ('all',r['bits'])]
            statuses=Counter(r[k] for r in selected for k in ('p_status','q_status'))
            output.append(dict(bits=bits,method=m,unique_primes=len(selected)*2//reps,pair_observations=len(selected),
                               mean_pair_median_ns=round(sets[m],2),ratio_to_prime_first=round(sets[m]/sets['prime_first'],5),
                               exact_verdicts=statuses[1],probable_verdicts=statuses[2]))
    save(HERE/'a4_pair_summary.tsv',output)
    (HERE/'a4_pair_pins.json').write_text(json.dumps(dict(**manifest,small_checks=small,repeats=reps),indent=2)+'\n')
    print('Complete',len(rows),'pair checks;',[(v['method'],v['mean_pair_median_ns']) for v in output[:4]])


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('action',choices=('prepare','run','describe'));ap.add_argument('--base',type=Path,default=BASE);ap.add_argument('--out',type=Path,default=OUT)
    ap.add_argument('--gmp',type=Path,help='override the GMP prefix recorded beside the release DSO')
    a=ap.parse_args();a.base=a.base.resolve();a.out=a.out.resolve()
    if a.action=='prepare':prepare(a)
    elif a.action=='run':run(a)
    else:
        cases,warm=read_panel();print(len(cases),'certified pairs;',len(warm),'disjoint warm-up pairs;',len(NAMES),'methods;',7,'rotations')

if __name__=='__main__':main()
