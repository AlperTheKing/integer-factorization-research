"""Verify a shared Montgomery scale against every old extraction gcd, without timings."""
import argparse
import csv
import hashlib
import io
import os
from pathlib import Path
import subprocess

from build_variant import compile_objects, link, source_root
from tail_build import one

HERE = Path(__file__).resolve().parent
PANEL = HERE/'root_product-inputs.tsv'
MONT_OBSERVER = '''
            uint64_t test_x[2]={xm[0],xm[1]}, test_y[2]={ym[0],ym[1]};
            if (kx>ky) mont2_unscale(test_x,kx-ky,&mod);
            if (ky>kx) mont2_unscale(test_y,ky-kx,&mod);
            mpz_t check_x,check_y,check_gcd;
            mpz_inits(check_x,check_y,check_gcd,NULL);
            mpz_set_mont2(check_x,test_x);
            mpz_set_mont2(check_y,test_y);
            mpz_sub(check_x,check_x,check_y);
            mpz_gcd(check_gcd,check_x,n);
            gmp_fprintf(stderr,"A %Zx %u %u %Zx\\n",n,kx,ky,check_gcd);
            mpz_clears(check_x,check_y,check_gcd,NULL);
'''


def require(test, msg):
    if not test:
        raise ValueError(msg)


def sha(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def build(a):
    src = source_root(a.stock)
    base = src/'lib/utils/src/lindep.c'
    package = a.package/'libtifa-root-product.a'
    require(src.name=='tifa_factor-0.5.2' and
            sha(base)=='b8c95761a59866be64a516c43c4998801b4df2c56d6513cf1b08401aa01128e4',
            'expected release 0.5.2 extraction kernel')
    require(sha(a.package/'siqs.c')=='8f30a9670ecad1eb18534308769ed7cba9081f78e7d08d5acb4d205b5c266b8d',
            'expected combined root-only + weighted 0.5.2 SIQS package')
    require(subprocess.check_output(['ar','p',package,'siqs.c.o'])==(a.package/'siqs.c.o').read_bytes(),
            'inconsistent combined-package object')
    stock_archive = a.stock/'build/lib/libtifa.a'
    require(subprocess.check_output(['ar','p',package,'lindep.c.o'])==
            subprocess.check_output(['ar','p',stock_archive,'lindep.c.o']),
            'original archive member differs from stock')
    src = base.read_text()
    anchor = '            mont2_unscale(xm, kx, &mod);'
    src = one(src,anchor,MONT_OBSERVER+anchor)
    idx = src.index('ecode_t find_factors_decomp(')
    anchor = '        mpz_gcd(gcd, x, n);'
    src = src[:idx]+one(src[idx:],anchor,anchor+'\n        gmp_fprintf(stderr,"G %Zx\\n",gcd);')
    a.out.mkdir()
    objects=compile_objects(a.stock,a.out,{'lindep.c':src})
    driver=(HERE.parent/'hasse104/tifa_driver.c').read_text()
    driver=one(driver,'TIFA_FACTOR_RANDOM','TIFA_FACTOR_BALANCED')
    bridge=a.out/'driver.c'
    bridge.write_text(driver)
    link(a.stock,a.out/'audit',bridge,objects,a.flint,a.gmp,a.mpfr,archive=package)
    grid=HERE/'tune-grid.tuning'
    require(sha(grid)=='1343631adb817a7999b7786723111bb188d3c6eeb0cbc17d6300ccb7ef852013','grid changed')
    (a.out/'siqs.tuning').write_bytes(grid.read_bytes())


def unscale_calls(k):
    # One squaring per binary digit, one multiply per set bit, and one final multiply.
    return 1+k.bit_length()+k.bit_count()


def write_table(path, data):
    with path.open('w') as f:
        w=csv.DictWriter(f,fieldnames=list(data[0]),delimiter='\t',lineterminator='\n')
        w.writeheader()
        w.writerows(data)


def observe(work):
    require(sha(PANEL)=='45a9c35019d1e4388aba96bde8bd4c288aa2a32042fbc39df7d339ea98ceb48c',
            'input manifest hash changed')
    manifest=PANEL.read_text()
    targets=list(csv.DictReader(io.StringIO(manifest),delimiter='\t'))
    run=subprocess.run([work/'audit'],cwd=work,
                       env=dict(os.environ,TIFA_TUNING_DIR=str(work),OMP_NUM_THREADS='1'),
                       input=manifest,text=True,capture_output=True,check=True)
    for result,target in zip(csv.DictReader(io.StringIO(run.stdout),delimiter='\t'),targets,strict=True):
        require(all(result[k]==v for k,v in target.items()) and result['fallback']=='0',
                'native complete factorization differs from certified labels')
    groups={r['n_hex']:[] for r in targets}
    stream=iter(run.stderr.splitlines())
    for line in stream:
        a,n,x,y,test=line.split()
        b,old=next(stream).split()
        require((a,b)==('A','G') and test==old and n in groups,'gcd or event mismatch')
        kx,ky=int(x),int(y)
        delta=abs(kx-ky)
        original=unscale_calls(kx)+unscale_calls(ky)
        proposed=unscale_calls(delta) if delta else 0
        rows=groups[n]
        outcome='one' if old=='1' else 'modulus' if old==n else 'proper'
        rows.append(dict(n_hex=n,trial=len(rows)+1,kx=kx,ky=ky,old_unscale_muls=original,
                         new_unscale_muls=proposed,old_all_muls=kx+ky+original,
                         new_all_muls=kx+ky+proposed,old_gcd_hex=old,aligned_gcd_hex=test,outcome=outcome))
    per_input=[]
    events=[]
    for target in targets:
        n=target['n_hex']
        rows=groups[n]
        require(rows and rows[-1]['old_gcd_hex'] in (target['p_hex'],target['q_hex']) and
                sum(r['outcome']=='proper' for r in rows)==1,'invalid native success trajectory')
        events.extend(rows)
        costs={k:sum(r[k] for r in rows) for k in ('old_unscale_muls','new_unscale_muls',
                                                    'old_all_muls','new_all_muls')}
        per_input.append(dict(n_hex=n,bits=target['bits'],trials=len(rows),**costs))
    write_table(work/'shared_scale_events.tsv',events)
    write_table(work/'shared_scale_inputs.tsv',per_input)
    print(len(targets),'inputs;',len(events),'matching dependency gcds')
    print({k:sum(r[k] for r in per_input) for k in costs})
    print({v:sum(r['outcome']==v for r in events) for v in ('one','modulus','proper')})


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('stock','package','gmp','flint','mpfr','out'):
        parser.add_argument(name,type=Path)
    args=parser.parse_args()
    args.out=args.out.resolve()
    build(args)
    observe(args.out)
