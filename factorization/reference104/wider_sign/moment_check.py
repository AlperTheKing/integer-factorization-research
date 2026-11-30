"""Recompute signed choices from Euler symbols, and replay actual native square congruences."""
import argparse
import csv
from math import gcd, isqrt, log, log1p
import os
from pathlib import Path
import subprocess
import tempfile

from providers import HERE, compile_objects, one
from providers_audit import selector
from moment_build import digest
from signed_native_balanced import OBJECTS
from build_variant import source_root


def primes300():
    primes=[]
    p=2
    while len(primes)<300:
        if all(p%q for q in primes if q<=isqrt(p)):
            primes.append(p)
        p+=1
    return primes[1:]


class NativeScoreCheck:
    def __init__(self):
        self.primes=primes300()
        self.candidates=[k for k in range(1,98,2) if all(k%(p*p) for p in (3,5,7))]
        # Euler's criterion is independent of the native reciprocity-multiplied QR tables.
        self.chi={k:[pow(k % p,(p-1)//2,p) for p in self.primes]
                  for k in [s*a for s in (1,-1) for a in self.candidates]}
        self.weights=[(4*log1p((p**.25-1)/p),4*log1p(2*(p**.25-1)/(p-p**.25))) for p in self.primes]
        t=2**.25
        self.two={1:4*log(.5+.5*t**3/(2-t)),5:4*log((1+t**2)/2),
                  3:4*log((1+t)/2),7:4*log((1+t)/2)}
        self.logweights=[(log(p)/(p-1),2*log(p)/(p-1)) for p in self.primes]
        self.logtwo={1:2*log(2),3:.5*log(2),5:log(2),7:.5*log(2)}

    def scores(self,n):
        chi=[pow(n % p,(p-1)//2,p) for p in self.primes]
        active=132<=n.bit_length()<=192
        weights,two=(self.weights,self.two) if active else (self.logweights,self.logtwo)
        winners=[]
        for sign in ((1,-1) if active else (1,)):
            best=None
            for magnitude in self.candidates:
                k=sign*magnitude
                score=two[k*n%8]-.5*log(magnitude)
                for a,c,(ramified,split) in zip(chi,self.chi[k],weights):
                    if c==0: score+=ramified
                    elif a==c: score+=split
                if best is None or score>best[1]:
                    best=k,score
            winners.append(best)
        if not active: return winners[0][0]
        return winners[1][0] if winners[1][1]-winners[0][1]>1.2080321333 else winners[0][0]


def witness_build(args, scratch):
    raw=(source_root(args.stock)/'lib/utils/src/lindep.c').read_text()
    start=raw.index('ecode_t find_factors_decomp')
    marker='            if (NOT_IN_ARRAY == index_in_mpz_array(gcd, factors)) {'
    trace='''            mpz_add(x,x,y);
            gmp_fprintf(stderr,"W %Zx %u %u %Zx %Zx %Zx\\n",n,idep,dependencies->data[idep]->length,x,y,gcd);
            mpz_sub(x,x,y);
'''
    archive=args.retained/'libtifa-root-product.a'
    control,=compile_objects(args.stock,scratch/'stock',{'lindep.c':raw})
    assert control.read_bytes()==subprocess.check_output(['ar','p',archive,control.name])
    updated,=compile_objects(args.stock,scratch,{'lindep.c':raw[:start]+one(raw[start:],marker,trace+marker)})
    import json
    info=json.loads((args.refs/'build.json').read_text())
    cmd=next(c for c in info['commands'] if c[-1].endswith('/retained.dylib')).copy()
    assert digest(archive)==info['input_archives'][1]
    index=next(i for i,x in enumerate(cmd) if x.endswith('/parallel_ref.c'))
    cmd[index:index+2]=[str(args.moment/'balanced_bridge.c'),*(str(args.moment/'qa/objects'/name)
                       for name in OBJECTS),str(updated),str(archive)]
    lib=scratch/'retained.dylib'
    cmd[-1]=str(lib)
    subprocess.run(cmd,check=True)
    exe=scratch/'call'
    subprocess.run(['clang','-O2','-std=c11','-I'+str(args.gmp/'include'),str(HERE/'providers_audit.c'),
                    '-L'+str(args.gmp/'lib'),'-lgmp','-o',str(exe)],check=True)
    return lib,exe


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('moment',type=lambda x:Path(x).resolve())
    ap.add_argument('panel',type=Path)
    ap.add_argument('scores',type=Path)
    ap.add_argument('witnesses',type=Path,nargs='?',help='when set, capture exact native dependency witnesses')
    ap.add_argument('--stock',type=Path,default=Path('/private/tmp/tifa104-release052-study/stock052'))
    ap.add_argument('--retained',type=Path,default=Path('/private/tmp/tifa104-root-product-052-power8-v1'))
    ap.add_argument('--refs',type=Path,default=Path('/private/tmp/parallel-ref-01'))
    ap.add_argument('--a4',type=Path,default=Path('/private/tmp/pairproof-a4-01/liba4pair.dylib'))
    ap.add_argument('--gmp',type=Path,default=Path('/opt/homebrew/Cellar/gmp/6.3.0'))
    args=ap.parse_args()
    native=selector(args.moment/'qa/balanced/retained.dylib')
    reference=NativeScoreCheck()
    fixtures={}
    with args.panel.open() as f, args.scores.open('w') as stream:
        out=csv.writer(stream,delimiter='\t',lineterminator='\n')
        out.writerow('bits group n_hex log_k independent_quarter_k native_quarter_k'.split())
        for r in csv.DictReader(f,delimiter='\t'):
            n=int(r['n_hex'],16)
            k=reference.scores(n)
            charge=native(r['n_hex'].encode())
            assert k==charge and ('moment_k' not in r or int(r['moment_k'])==k), (n,k,charge)
            out.writerow([r['bits'],r['group'],r['n_hex'],r['signed_k'],k,charge])
            if int(r['bits']) in (132,192) and r['group']=='unconditional':
                fixtures.setdefault((r['bits'],k<0),(r,k))
        for bits in (130,131,193,194):
            n=(1<<(bits-1))+1173071
            k=reference.scores(n)
            charge=native(f'{n:x}'.encode())
            assert k==charge and k>0
            out.writerow([bits,'outside',f'{n:x}','',k,charge])
    if args.witnesses is None:
        return
    assert {key[1] for key in fixtures}=={True,False}
    with tempfile.TemporaryDirectory() as temp, args.witnesses.open('w') as stream:
        lib,exe=witness_build(args,Path(temp))
        out=csv.writer(stream,delimiter='\t',lineterminator='\n')
        out.writerow('bits n_hex k dependency rows x_hex y_hex gcd_hex other_hex checked_polys checked_roots'.split())
        for r,k in fixtures.values():
            n=int(r['n_hex'],16)
            p,q=(int(r[key],16) for key in ('p_hex','q_hex'))
            run=subprocess.run([exe,lib,args.a4,'1',r['n_hex']],capture_output=True,text=True,
                               env=dict(os.environ,SIGNED_NATIVE_TRACE='1',OMP_NUM_THREADS='1'),
                               check=True,timeout=90)
            assert run.stdout.split()[:3]==[r['n_hex'],r['p_hex'],r['q_hex']]
            rows=[x.split() for x in run.stderr.splitlines()]
            poly=[l for l in rows if l[0]=='P']
            deps=[l for l in rows if l[0]=='W']
            assert poly and deps and all(int(l[1],16)==k*n for l in poly)
            for _,mod,idx,length,x,y,fac in deps:
                xx,yy,d=(int(z,16) for z in (x,y,fac))
                assert int(mod,16)==n and (xx*xx-yy*yy)%n==0 and gcd(n,xx-yy)==d and d in {p,q}
                out.writerow([r['bits'],r['n_hex'],k,idx,length,x,y,fac,f'{n//d:x}',
                              len(poly),sum(int(l[-1]) for l in poly)])


if __name__=='__main__':
    main()
