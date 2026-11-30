"""Exercise native hit/miss behavior, the cutoff and partial-level curve budgets."""
import argparse
import csv
import ctypes as c
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from prelude_build import HERE
sys.path.insert(0,str(HERE.parent/'wider_sign'))
from panel import Cert, PARI

class Z(c.Structure):
    _fields_=[('alloc',c.c_int),('size',c.c_int),('data',c.c_void_p)]
P=c.POINTER(Z)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out',type=Path,default=Path('/private/tmp/qs-wide-prefix'))
    ap.add_argument('--stock',type=Path,default=Path('/private/tmp/tifa104-release052-study/stock052'))
    ap.add_argument('--panel',type=Path,default=HERE.parent/'mainline_moment/inputs.tsv')
    ap.add_argument('--pari',type=Path,default=PARI)
    ap.add_argument('--evidence',type=Path,default=HERE/'prelude-check.json')
    args=ap.parse_args()
    g=c.CDLL('/opt/homebrew/opt/gmp/lib/libgmp.dylib')
    init=getattr(g,'__gmpz_init');clear=getattr(g,'__gmpz_clear');parse=getattr(g,'__gmpz_set_str')
    text=getattr(g,'__gmpz_get_str');text.argtypes=[c.c_void_p,c.c_int,P];text.restype=c.c_void_p
    inp,fp,fq=Z(),Z(),Z()
    for z in (inp,fp,fq):init(c.byref(z))
    def number(z):
        buf=c.create_string_buffer(160)
        text(buf,16,c.byref(z))
        return int(buf.value,16)
    def set_n(n):
        assert parse(c.byref(inp),f'{n:x}'.encode(),16)==0
    def api(path):
        dll=c.CDLL(str(path)); f=dll.prelude_factor
        f.argtypes=[P,P,P,c.c_uint,c.c_uint,c.POINTER(c.c_uint)];f.restype=c.c_int
        return dll,f
    dll,f=api(args.out/'prelude.dylib')
    lim=dll.prelude_native_curves;lim.argtypes=[P];lim.restype=c.c_uint
    a4=c.CDLL('/private/tmp/pairproof-a4-01/liba4pair.dylib').a4pair_mpz;a4.argtypes=[P]
    pari=Cert(args.pari)
    rows=list(csv.DictReader(args.panel.open(),delimiter='\t'))
    synthetic=[]
    for bits,small in [(144,17),(144,1009),(192,1009)]:
        qq=(1<<(bits-1))//small+1
        if qq%2==0:qq+=1
        while not pari.prime(qq):qq+=2
        synthetic.append((bits,small,qq))
    # Report the native perfect-power branch separately from two-distinct-prime cases.
    square_prime=int(rows[0]['q_hex'],16)
    synthetic.append(((square_prime*square_prime).bit_length(),square_prime,square_prime))
    seeds=[(int(r['bits']),int(r['p_hex'],16),int(r['q_hex'],16)) for r in rows if r['group']=='third']
    # One full-width miss and one general ECM hit per width on the older synthetic panel.
    records=[];witnesses={};maxima={}
    upper=2**32-1
    def run(func,cap,budget,p,q):
        stage=c.c_uint()
        result=func(c.byref(inp),c.byref(fp),c.byref(fq),cap,budget,c.byref(stage))
        if result==1:
            assert [number(fp),number(fq)]==[p,q] and a4(c.byref(fp)) in (1,2) and a4(c.byref(fq)) in (1,2)
        else:
            assert result==0 and stage.value==0 and number(fp)==number(fq)==0,(result,stage.value)
        return result,stage.value
    try:
        for bits,p,q in seeds:
            set_n(p*q)
            maximum=lim(c.byref(inp));maxima[bits]=maximum
            r,stage=run(f,1,upper,p,q)
            if stage in (0,4): witnesses.setdefault((bits,stage),(p,q))
            if len(witnesses)==6: break
        for bits in (144,168,192):
            if (bits,0) not in witnesses:
                row=next(r for r in rows if int(r['bits'])==bits and r['group']=='unconditional')
                p,q=int(row['p_hex'],16),int(row['q_hex'],16)
                set_n(p*q);assert run(f,1,upper,p,q)==(0,0)
                witnesses[bits,0]=p,q
        cases=synthetic+[(bits,p,q) for (bits,stage),(p,q) in witnesses.items()]
        # Compare against the untouched upstream ECM schedule, linked with only
        # the patched dispatcher cutoff. Its hidden library has independent TLS.
        info=json.loads((args.out/'prelude-build.json').read_text())
        with tempfile.TemporaryDirectory() as tmp:
            oracle=Path(tmp)/'oracle.dylib'
            cmd=info['command'].copy()
            cmd.remove('-Wl,-exported_symbol,_prelude_native_curves')
            cmd.remove(str(args.out/'objects/ecm_schedule.c.o'))
            cmd[-1]=str(oracle)
            subprocess.run(cmd,check=True)
            _,native=api(oracle)
            for bits,p,q in cases:
                set_n(p*q);assert pari.prime(p) and pari.prime(q)
                maximum=lim(c.byref(inp))
                for cap in (1,2):
                    hit,stage=run(f,cap,upper,p,q)
                    assert run(native,cap,upper,p,q)[0]==hit
                    budget_list=sorted({0,1,2,4,7,11,18,26,maximum,maximum+1})
                    trace=[]
                    for k in budget_list:
                        partial,where=run(f,cap,k,p,q)
                        trace.append([k,partial,where])
                        assert not partial or hit and where==stage
                    # A cutoff preserves previously admitted curves.
                    assert [v[1] for v in trace]==sorted(v[1] for v in trace) and trace[-1][1]==hit
                    records.append(dict(bits=bits,n=f'{p*q:x}',p=f'{p:x}',q=f'{q:x}',workers=cap,
                                        native_curves=maximum,full_hit=hit,stage=stage,
                                        original_agreement=True,prefixes=trace))
        assert {r['stage'] for r in records}=={0,1,2,3,4}
        for value in (0,1,2,2**130+1,2**192+1,2**159):
            set_n(value); stage=c.c_uint(99)
            assert f(c.byref(inp),c.byref(fp),c.byref(fq),1,upper,c.byref(stage))==-1 and stage.value==0
        for cap in (0,3):
            set_n(cases[0][1]*cases[0][2]);stage=c.c_uint(99)
            assert f(c.byref(inp),c.byref(fp),c.byref(fq),cap,upper,c.byref(stage))==-1 and stage.value==0
    finally:
        for z in (inp,fp,fq): clear(c.byref(z))
        pari.close()
    evidence=dict(native_curves=maxima,boundary_rejections=8,rows=records)
    args.evidence.write_text(json.dumps(evidence,indent=2)+'\n')
    print('native curves',maxima,'fixture/worker rows',len(records),'stages',sorted({r['stage'] for r in records}))
if __name__=='__main__': main()
