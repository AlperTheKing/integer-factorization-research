"""Untimed first-hit and standalone Lucas coverage on the fresh population panel."""
import argparse
from collections import Counter
import csv
import ctypes as c
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from prelude_check import P, Z
from prelude_build import HERE

sys.path.insert(0,str(HERE.parent/'wider_sign'))
from panel import Cert, PARI

def sha(p): return sha256(p.read_bytes()).hexdigest()

def save(path,rows):
    with path.open('w') as f:
        out=csv.DictWriter(f,list(rows[0]),delimiter='\t',lineterminator='\n')
        out.writeheader();out.writerows(rows)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--prefix',type=Path,default=Path('/private/tmp/qs-wide-prefix/prelude.dylib'))
    ap.add_argument('--cado',type=Path,default=Path('/private/tmp/qs-wide-cado'))
    ap.add_argument('--cadobuild',type=Path,default=Path('/private/tmp/cofactor-facul-01/build'))
    ap.add_argument('--pari',type=Path,default=PARI)
    ap.add_argument('--a4',type=Path,default=Path('/private/tmp/pairproof-a4-01/liba4pair.dylib'))
    a=ap.parse_args()
    panel=list(csv.DictReader((HERE/'inputs.tsv').open(),delimiter='\t'))
    rows=[r for r in panel if r['group']!='warm']
    assert len(rows)==144 and len({r['n_hex'] for r in rows})==144
    def factor(path):
        lib=c.CDLL(str(path));f=lib.prelude_factor
        f.argtypes=[P,P,P,c.c_uint,c.c_uint,c.POINTER(c.c_uint)];f.restype=c.c_int
        return f
    prefix,cado=factor(a.prefix),factor(a.cado/'prelude.dylib')
    meta=json.loads((a.cado/'build.json').read_text())
    assert meta['source']==sha(HERE/'cado.cpp') and meta['library']==sha(a.cado/'prelude.dylib')
    G=c.CDLL('/opt/homebrew/opt/gmp/lib/libgmp.dylib')
    zinit,zclear,zparse,ztext=[getattr(G,'__gmpz_'+s) for s in ('init','clear','set_str','get_str')]
    ztext.argtypes=[c.c_void_p,c.c_int,P];ztext.restype=c.c_void_p
    a4=c.CDLL(str(a.a4)).a4pair_mpz;a4.argtypes=[P];a4.restype=c.c_int
    inp,x,y=Z(),Z(),Z()
    for z in (inp,x,y): zinit(c.byref(z))
    def unpack(z):
        buf=c.create_string_buffer(160)
        ztext(buf,16,c.byref(z))
        return int(buf.value,16)
    def parts(p,q):
        pair=sorted((unpack(x),unpack(y)))
        assert pair==[p,q] and all(a4(c.byref(z)) in (1,2) for z in (x,y))
        return ','.join(f'{v:x}' for v in pair)
    rich=[];primer=Cert(a.pari)
    full=2**32-1
    try:
        with tempfile.TemporaryDirectory() as tmp:
            work=Path(tmp)
            obj=str(work/'probe.o');dll=str(work/'probe.dylib')
            cmd=meta['compile'].copy();cmd[cmd.index('-o')+1]=obj;cmd[cmd.index('-c')+1]=str(HERE/'stage_probe.cpp')
            entry=next(r for r in json.loads((a.cadobuild/'compile_commands.json').read_text()) if r['file'].endswith('/sieve/ecm/testbench.cpp'))
            subprocess.run(cmd,cwd=entry['directory'],check=True)
            cmd=meta['link'].copy();cmd[cmd.index('-o')+1]=dll
            cmd[cmd.index(str(a.cado/'prelude.o'))]=obj
            subprocess.run(cmd,cwd=a.cadobuild/'sieve/ecm',check=True)
            luc=c.CDLL(dll).stage_lucas;luc.argtypes=[P,P,P,c.c_uint];luc.restype=c.c_int
            for r in rows:
                n,p,q=(int(r[k],16) for k in ('n_hex','p_hex','q_hex'))
                assert n==p*q and 1<p<q and primer.prime(p) and primer.prime(q)
                assert zparse(c.byref(inp),r['n_hex'].encode(),16)==0
                # For odd n coprime to 3, (-3/n)=1 iff n=1 mod 3
                # and (-1/n)=-1 iff n=3 mod 4.
                eligible=n%12==7
                base={k:r[k] for k in ('seed','bits','group','n_hex','p_hex','q_hex')}
                base.update(n_mod12=n%12,eligible=int(eligible))
                standalone={}
                for name,idx in [('lucas27',5),('lucas65',6)]:
                    hit=luc(c.byref(inp),c.byref(x),c.byref(y),idx) if eligible else None
                    assert hit in (0,1,None)
                    standalone[name]='' if hit is None else hit
                    standalone[name+'_pair']=parts(p,q) if hit else ''
                for cap in (1,2):
                    row=dict(base,workers=cap,**standalone)
                    for name,f,budget in [('tifa',prefix,full),('fixed',cado,0),('directed',cado,full)]:
                        stage=c.c_uint(19)
                        hit=f(c.byref(inp),c.byref(x),c.byref(y),cap,budget,c.byref(stage))
                        assert hit in (0,1) and bool(hit)==bool(stage.value)
                        row[name]=stage.value
                        row[name+'_pair']=parts(p,q) if hit else 'NA'
                    if not eligible: assert (row['fixed'],row['fixed_pair'])==(row['directed'],row['directed_pair'])
                    rich.append(row)
    finally:
        for z in (inp,x,y): zclear(c.byref(z))
        primer.close()
    save(HERE/'stage_calls.tsv',rich)
    compact=[]
    for bits in ('all','144','168','192'):
        for grp in ('all','balanced','third','quarter'):
            for cap in (1,2):
                s=[r for r in rich if bits in ('all',r['bits']) and grp in ('all',r['group']) and r['workers']==cap]
                if not s: continue
                v=dict(bits=bits,group=grp,workers=cap,cases=len(s),eligible=sum(r['eligible'] for r in s))
                for arm in ('tifa','fixed','directed'):
                    v[arm+'_hit']=sum(bool(r[arm]) for r in s)
                    for st in (1,2,3,4,5,6,7,8,9,10):
                        v[arm+'_'+str(st)]=sum(r[arm]==st for r in s)
                for stem,select in [('lucas',lambda r:r['eligible']),('after_pm1',lambda r:r['eligible'] and r['fixed'] not in (1,3))]:
                    eligible=[r for r in s if select(r)]
                    v[stem+'_tested']=len(eligible)
                    v[stem+'_27']=sum(r['lucas27'] for r in eligible);v[stem+'_65']=sum(r['lucas65'] for r in eligible)
                    v[stem+'_gain']=sum(r['lucas65'] and not r['lucas27'] for r in eligible)
                    v[stem+'_loss']=sum(r['lucas27'] and not r['lucas65'] for r in eligible)
                v['full_gain']=sum(bool(r['directed']) and not r['fixed'] for r in s)
                v['full_loss']=sum(bool(r['fixed']) and not r['directed'] for r in s)
                compact.append(v)
    save(HERE/'stage_summary.tsv',compact)
    for arm in ('fixed','directed','tifa'):
        a1={r['n_hex']:(r[arm],r[arm+'_pair']) for r in rich if r['workers']==1}
        a2={r['n_hex']:(r[arm],r[arm+'_pair']) for r in rich if r['workers']==2}
        assert a1==a2
    overall=compact[0]
    print({k:overall[k] for k in ('cases','eligible','tifa_hit','fixed_hit','directed_hit','lucas_27',
                                 'lucas_65','lucas_gain','lucas_loss','after_pm1_gain','after_pm1_loss','full_gain','full_loss')})
    print([(r['bits'],r['group'],r['tifa_hit'],r['fixed_hit'],r['directed_hit']) for r in compact if r['workers']==1])
    print([(r['n_hex'],r['fixed'],r['directed'],r['lucas27'],r['lucas65']) for r in rich if r['workers']==1 and r['eligible'] and r['lucas27']!=r['lucas65']])
if __name__=='__main__':main()
