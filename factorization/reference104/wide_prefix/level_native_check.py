"""Compare isolated/reordered ECM levels at both caps against a pristine curve-by-curve oracle."""
import argparse
from collections import Counter
import ctypes as c
import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from prelude_check import P, Z
from level_native_build import HERE, sha
sys.path.insert(0,str(HERE.parent/'wider_sign'))
from panel import Cert, PARI

COST_BOUNDS=(50,100,200,400,800,1600,3200,6400,12800)
COUNTS=(2,2,3,4,7,8,10,15,17)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--lib',type=Path,default=Path('/private/tmp/qs-wide-levels/levels.dylib'))
    ap.add_argument('--ref',type=Path,default=Path('/private/tmp/parallel-ref-01'))
    ap.add_argument('--pari',type=Path,default=PARI)
    ap.add_argument('--output',type=Path,default=HERE/'level_native-check.json')
    a=ap.parse_args()
    data=list(csv.DictReader((HERE/'stage_calls.tsv').open(),delimiter='\t'))
    cases=[]
    for b in (144,168,192):
        seen=[]
        for state in ('4','0'):
            pool=[r for r in data if int(r['bits'])==b and r['tifa']==state and r['workers']=='1']
            seen+=pool[:2 if state=='4' else 1]
        cases+=seen
    lib=c.CDLL(str(a.lib))
    u=c.c_uint
    up=c.POINTER(u)
    count=lib.level_count;count.argtypes=[P];count.restype=u
    info=lib.level_info;info.argtypes=[u,up,up,up]
    solve=lib.level_schedule;solve.argtypes=[P,P,P,u,up,u,up]
    single=lib.level_factor;single.argtypes=[P,P,P,u,u,up]
    for i in range(9):
        b=u(); first=u(); size=u()
        assert info(i,c.byref(b),c.byref(first),c.byref(size))==1
        assert (b.value,first.value,size.value)==(COST_BOUNDS[i],sum(COUNTS[:i]),COUNTS[i])
    assert not info(9,c.byref(b),c.byref(first),c.byref(size))
    gmp=c.CDLL('/opt/homebrew/opt/gmp/lib/libgmp.dylib')
    init,clear,parse,text=[getattr(gmp,'__gmpz_'+k) for k in ('init','clear','set_str','get_str')]
    text.argtypes=[c.c_void_p,c.c_int,P];text.restype=c.c_void_p
    def val(z):
        buffer=c.create_string_buffer(160); text(buffer,16,c.byref(z))
        return int(buffer.value,16)
    a4=c.CDLL('/private/tmp/pairproof-a4-01/liba4pair.dylib').a4pair_mpz
    a4.argtypes=[P];a4.restype=c.c_int
    n,x,y=Z(),Z(),Z()
    for z in (n,x,y): init(c.byref(z))
    np,px,py=c.byref(n),c.byref(x),c.byref(y)
    rec=[]; metrics=Counter()
    prover=Cert(a.pari)
    try:
        with tempfile.TemporaryDirectory() as tmp:
            oracle_path=Path(tmp)/'oracle.dylib'
            manifest=json.loads((a.ref/'build.json').read_text())
            cmd=next(c.copy() for c in manifest['commands'] if c[-1].endswith('/retained.dylib'))
            cmd[cmd.index('-Wl,-exported_symbol,_parallel_factor')]='-Wl,-exported_symbol,_curve_oracle'
            i=next(i for i,v in enumerate(cmd) if v.endswith('/parallel_ref.c'))
            cmd[i]=str(HERE/'level_native_oracle.c');cmd[-1]=str(oracle_path)
            subprocess.run(cmd,check=True)
            oracle=c.CDLL(str(oracle_path)).curve_oracle
            oracle.argtypes=[P,P,u,u]
            for row in cases:
                bits=int(row['bits']);p,q=(int(row[k],16) for k in ('p_hex','q_hex'))
                assert prover.prime(p) and prover.prime(q) and p*q==int(row['n_hex'],16)
                assert parse(np,row['n_hex'].encode(),16)==0
                size=count(np)
                assert size=={144:5,168:7,192:9}[bits]
                hits={}
                for i in range(size):
                    hits[i]=[]
                    for k in range(sum(COUNTS[:i]),sum(COUNTS[:i+1])):
                        r=oracle(px,np,i,k);metrics['independent_curve_calls']+=1
                        if r:
                            assert r==1 and val(x) in (p,q)
                            hits[i].append(k)
                natural=list(range(size))
                plans=[[],natural,natural[::-1],natural[::2]+natural[1::2],natural[::2][::-1]]
                for cap in (1,2):
                    for one in (True,False):
                        for plan in ([[i] for i in natural] if one else plans):
                            st=u(99)
                            if one:r=single(np,px,py,cap,plan[0],c.byref(st))
                            else:
                                v=(u*len(plan))(*plan) if plan else None
                                r=solve(np,px,py,cap,v,len(plan),c.byref(st))
                            expect=next((hits[i][0]+1 for i in plan if hits[i]),0)
                            assert r==int(bool(expect)) and st.value==expect,(bits,cap,plan,hits,r,st.value)
                            if r:
                                assert [val(x),val(y)]==[p,q] and a4(px) in (1,2) and a4(py) in (1,2)
                            else: assert val(x)==val(y)==0
                            metrics['production_schedules']+=1
                            metrics['production_hits']+=r
                            if not one and plan==natural: assert r==(row['tifa']=='4')
                for cap,plan in [(0,[]),(3,[0]),(1,[0,0]),(2,[size])]:
                    st=u(99);arr=(u*len(plan))(*plan) if plan else None
                    assert solve(np,px,py,cap,arr,len(plan),c.byref(st))==-1 and st.value==0
                    metrics['rejected_calls']+=1
                rec.append(dict(bits=bits,n=row['n_hex'],p=row['p_hex'],q=row['q_hex'],hits={k:v for k,v in hits.items() if v}))
    finally:
        for z in (n,x,y): clear(c.byref(z))
        prover.close()
    assert metrics['production_hits']>0 and metrics['production_schedules']>metrics['production_hits']
    a.output.write_text(json.dumps(dict(provider=sha(a.lib),metrics=metrics,fixtures=rec),indent=2)+'\n')
    print(dict(metrics))

if __name__=='__main__': main()
