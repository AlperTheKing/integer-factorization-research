"""Build scalar Rust controls or reproduce the native cube pilot on the frozen panel."""
import argparse
from collections import Counter, defaultdict
import csv
import gzip
import hashlib
import io
import math
import os
from pathlib import Path
import statistics
import subprocess
import sys

HERE = Path(__file__).resolve().parent
TIFA = HERE.parent / 'tifa104'
PANEL = TIFA / 'root_product-inputs.tsv'
RUST = ['rustc','--edition=2021','-O','-C','target-cpu=generic','-C','no-vectorize-loops','-C','no-vectorize-slp']
sys.path.insert(0,str(TIFA))
from build_variant import link, source_root
from tail_build import one


def require(v, description):
    if not v:
        raise ValueError(description)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build(a):
    require(source_root(a.stock).name == 'tifa_factor-0.5.2','expected released 0.5.2')
    arch = a.package / 'libtifa-root-product.a'
    required = {'negative.o','tail.o','fill.o','scan.o','root_product_pack.o','root_product.o'}
    require(required <= set(subprocess.check_output(['ar','t',arch],text=True).splitlines()),'wrong archive')
    require(digest(a.package/'siqs.c') == '8f30a9670ecad1eb18534308769ed7cba9081f78e7d08d5acb4d205b5c266b8d',
            'expected root-product and weighted smoothness')
    require(subprocess.check_output(['ar','p',arch,'siqs.c.o']) == (a.package/'siqs.c.o').read_bytes(),
            'inconsistent SIQS package')
    a.out.mkdir()
    grid = TIFA/'tune-grid.tuning'
    require(digest(grid)=='1343631adb817a7999b7786723111bb188d3c6eeb0cbc17d6300ccb7ef852013','grid hash')
    (a.out/'siqs.tuning').write_bytes(grid.read_bytes())
    src=HERE/'cubic_native.rs'
    subprocess.run([*RUST,src,'-o',a.out/'count'],check=True)
    rust=a.out/'cubic.a'
    subprocess.run([*RUST,'--crate-type=staticlib','-A','dead_code','-C','panic=abort',src,'-o',rust],check=True)
    body=(HERE.parent/'hasse104/tifa_driver.c').read_text()
    body=one(body,'TIFA_FACTOR_RANDOM','TIFA_FACTOR_BALANCED')
    body=one(body,'int main(void)','''extern void cubic_prepare(void);
extern uint64_t cubic_factor(uint64_t hi, uint64_t lo);
int main(int argc, char **argv)''')
    body=one(body,'    flint_set_num_threads(1);','''    if (argc != 2 || (argv[1][0]!='0' && argv[1][0]!='1') || argv[1][1]) return 2;
    const int with_cube=argv[1][0]=='1';
    if (with_cube) cubic_prepare();
    flint_set_num_threads(1);''')
    body=one(body,'        int fallback = solve(n, words, &p, &q);','''        uint64_t f=with_cube ? cubic_factor((uint64_t)(words>>64),(uint64_t)words) : 0;
        int fallback;
        if (f) {
            if (words%f || words/f > ULONG_MAX) abort();
            p=f; q=(unsigned long)(words/f);
            if (!valid_pair(words,p,q) || p>q) abort();
            fallback=0;
        } else {
            fallback=solve(n,words,&p,&q);
        }''')
    body=one(body,r'%s\ttifa\t%lx',r'%s\t%s\t%lx')
    body=one(body,'bits, hex, p, q, fallback, wall, cpu','bits, hex, f?"cube":"tifa", p, q, fallback, wall, cpu')
    driver=a.out/'driver.c'
    driver.write_text(body)
    link(a.stock,a.out/'paired',driver,[rust],a.flint,a.gmp,a.mpfr,archive=arch)
    print('combined archive',digest(arch),'paired binary',digest(a.out/'paired'))


def inputs():
    require(digest(PANEL)=='45a9c35019d1e4388aba96bde8bd4c288aa2a32042fbc39df7d339ea98ceb48c','frozen input panel')
    with PANEL.open() as f:
        rows=list(csv.DictReader(f,delimiter='\t'))
    require(len(rows)==132,'number of inputs')
    return rows


def count(out):
    panel=inputs()
    n_only=''.join(r['n_hex']+'\n' for r in panel)
    res=subprocess.run([out/'count'],input=n_only,text=True,capture_output=True,check=True)
    rows=list(csv.DictReader(io.StringIO(res.stdout),delimiter='\t'))
    require(len(rows)==2*len(panel),'two outputs per input')
    stats=defaultdict(Counter)
    assembled=[]
    for j,r in enumerate(rows):
        target=panel[j//2]
        p,q=(int(target[k],16) for k in ('p_hex','q_hex'))
        n=p*q
        d=int(r['degree'])
        f=int(r['factor_hex'],16)
        require(r['n_hex']==target['n_hex'] and d==2+j%2 and f in (0,p,q),'output agreement')
        eligible=(p-1)%3==0 or (q-1)%3==0
        require(not (d==3 and f and not eligible),'cubic impossibility')
        require(int(r['nullity'])==int(r['rows'])-int(r['rank']),'rank-nullity')
        require(int(r['nullity'])==sum(int(r[k]) for k in ('identity','nonidentity_both','basis_splits')),
                'CRT partition')
        assembled.append(dict(bits=target['bits'],**r))
        s=stats[d]
        for k in ('candidates','smooth','rows','rank','nullity','identity','nonidentity_both','basis_splits','combined_splits'):
            s[k]+=int(r[k])
        s['cases_with_rows']+=int(r['rows'])>0
        s['cases_with_deps']+=int(r['nullity'])>0
        s['cases_split']+=bool(f)
        s['eligible']+=d==2 or eligible
    with (HERE/'cubic_cases.tsv').open('w') as f:
        w=csv.DictWriter(f,fieldnames=list(assembled[0]),delimiter='\t',lineterminator='\n')
        w.writeheader();w.writerows(assembled)
    for d,s in stats.items():
        print(d,dict(s))


def single():
    """Certify all integer t,s with t^3-s^3=kN using the gap-cube bound."""
    cases=[]
    for row in inputs():
        n,p,q=(int(row[k],16) for k in ('n_hex','p_hex','q_hex'))
        verified=0
        small_gaps=0
        identities=[]
        for k in (1,2,3,5,7,11,13,17):
            require(p**3>4*k*n,'small-gap premise')
            verified+=1
            # Every possible gap divides k. Here k=1 or a prime.
            for g in sorted({1,k}):
                small_gaps+=1
                h=4*k*n//g-g*g
                if h<0 or h%3:
                    continue
                z=math.isqrt(h//3)
                if 3*z*z!=h or (g+z)%2:
                    continue
                for total in sorted({z,-z}):
                    t,s=(g+total)//2,(total-g)//2
                    require(t**3-s**3==k*n and math.gcd(t-s,n)==1,'single-row gap reconstruction')
                    identities.append(f'{k},{t},{s}')
        cases.append((row['n_hex'],verified,small_gaps,len(identities),'|'.join(identities) or '-'))
    with (HERE/'cubic_single.tsv').open('w') as f:
        w=csv.writer(f,delimiter='\t',lineterminator='\n')
        w.writerow('n_hex certified_multipliers tested_divisor_gaps solutions k_t_s'.split())
        w.writerows(cases)
    print('global kN',sum(r[1] for r in cases),'gaps',sum(r[2] for r in cases),
          'solutions',sum(r[3] for r in cases))


def time_study(out):
    panel=inputs()
    costs=defaultdict(list)
    methods=Counter()
    rows=[]
    source=PANEL.read_text()
    env=dict(os.environ,TIFA_TUNING_DIR=str(out.resolve()),OMP_NUM_THREADS='1')
    for iteration in range(8):
        for position,arm in enumerate((0,1) if iteration%2==0 else (1,0)):
            run=subprocess.run([out/'paired',str(arm)],cwd=out,env=env,input=source,text=True,
                               capture_output=True,check=True)
            for r,target in zip(csv.DictReader(io.StringIO(run.stdout),delimiter='\t'),panel,strict=True):
                require(all(r[k]==target[k] for k in target) and r['fallback']=='0','verified native complete factoring')
                rows.append([iteration,position,arm,r['n_hex'],r['method'],r['wall_ns'],r['cpu_ns']])
                methods[arm,r['method']]+=1
                costs[arm,r['n_hex']].append(int(r['wall_ns']))
    with (HERE/'cubic_timing.tsv.gz').open('wb') as raw, gzip.GzipFile(filename='',fileobj=raw,mode='wb',mtime=0) as binary:
        text=io.TextIOWrapper(binary,encoding='ascii',newline='')
        writer=csv.writer(text,delimiter='\t',lineterminator='\n')
        writer.writerow('pass position with_cube n_hex method wall_ns cpu_ns'.split())
        writer.writerows(rows)
        text.flush();text.detach()
    mean=[statistics.mean(statistics.median(costs[arm,r['n_hex']]) for r in panel) for arm in (0,1)]
    print('direct_ns',mean[0],'cube_plus_fallback_ns',mean[1],'slowdown',mean[1]/mean[0],'methods',dict(methods))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='mode',required=True)
    b=sub.add_parser('build')
    for k in ('stock','package','gmp','flint','mpfr','out'):b.add_argument(k,type=Path)
    for mode in ['count','time']:sub.add_parser(mode).add_argument('out',type=Path)
    sub.add_parser('single')
    a=p.parse_args()
    if a.mode=='build':build(a)
    elif a.mode=='single':single()
    elif a.mode=='count':count(a.out.resolve())
    else:time_study(a.out.resolve())
