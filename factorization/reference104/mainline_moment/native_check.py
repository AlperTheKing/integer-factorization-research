"""Untimed exact factor, square-witness and sieve-bound checks for the release and QA mounts."""
import argparse
import csv
import ctypes as c
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'wider_sign'))
from panel import Cert, PARI

class Mpz(c.Structure):
    _fields_=[('alloc',c.c_int),('size',c.c_int),('limbs',c.c_void_p)]

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--release',type=Path,default=Path('/private/tmp/qs-mainline-moment'))
    ap.add_argument('--qa',type=Path,default=Path('/private/tmp/qs-mainline-moment-qa'))
    ap.add_argument('--panel',type=Path,default=HERE.parent/'wider_sign/inputs.tsv')
    ap.add_argument('--pari',type=Path,default=PARI)
    ap.add_argument('--gmp',type=Path,default=Path('/opt/homebrew/opt/gmp/lib/libgmp.dylib'))
    ap.add_argument('--a4',type=Path,default=Path('/private/tmp/pairproof-a4-01/liba4pair.dylib'))
    ap.add_argument('--out',type=Path,default=HERE/'native-check.json')
    a=ap.parse_args()
    gmp=c.CDLL(str(a.gmp))
    init=getattr(gmp,'__gmpz_init')
    clear=getattr(gmp,'__gmpz_clear')
    parse=getattr(gmp,'__gmpz_set_str')
    text=getattr(gmp,'__gmpz_get_str')
    zptr=c.POINTER(Mpz)
    text.argtypes=[c.c_void_p,c.c_int,zptr]
    text.restype=c.c_void_p
    parse.argtypes=[zptr,c.c_char_p,c.c_int]
    init.argtypes=clear.argtypes=[zptr]
    assert sha256(a.a4.read_bytes()).hexdigest()=='53c214946f2b1b3b854f872bc5123cdeed857634281f3324b25f77da604f76ae'
    a4=c.CDLL(str(a.a4)).a4pair_mpz
    a4.argtypes=[zptr]
    a4.restype=c.c_int
    libs={}
    for kind,root,modes in [('release',a.release,('stock','positive','log','quarter')),
                            ('qa',a.qa,('positive','log','quarter'))]:
        for mode in modes:
            lib=c.CDLL(str(root/mode/'retained.dylib'))
            lib.parallel_factor.argtypes=[zptr,zptr,zptr,c.c_uint]
            lib.parallel_factor.restype=c.c_int
            lib.native_choice.argtypes=[c.c_char_p,c.POINTER(c.c_int),c.POINTER(c.c_uint),c.POINTER(c.c_uint)]
            libs[kind,mode]=lib
    def choice(lib,h):
        k=c.c_int(); fb=c.c_uint(); refine=c.c_uint()
        return lib.native_choice(h.encode(),c.byref(k),c.byref(fb),c.byref(refine)),k.value
    with a.panel.open() as f: rows=list(csv.DictReader(f,delimiter='\t'))
    quarter=libs['release','quarter']
    keys=set(); cases=[]
    for r in rows:
        bits=int(r['bits'])
        if bits not in (132,160,192): continue
        ok,k=choice(quarter,r['n_hex'])
        assert ok
        key=bits,k<0
        if key in keys: continue
        keys.add(key); cases.append(r)
    assert len(keys)==6
    for lib in libs.values():
        for n in ('aa','g','0','-b',f'{2**130+1:x}',f'{2**192+1:x}',f'{2**159:x}'):
            assert not choice(lib,n)[0]
    pari=Cert(a.pari)
    result=[]
    try:
        for r in cases:
            n,p,q=[int(r[c],16) for c in ('n_hex','p_hex','q_hex')]
            assert p*q==n and p!=q and pari.prime(p) and pari.prime(q)
            pi=Mpz(); qi=Mpz(); nn=Mpz()
            for x in (pi,qi,nn): init(c.byref(x))
            assert parse(c.byref(nn),r['n_hex'].encode(),16)==0
            try:
                for (kind,mode),lib in libs.items():
                    ok,k=choice(lib,r['n_hex']); assert ok
                    for cap in ((1,2) if kind=='release' else (1,)):
                        counters=(c.c_uint64*6)()
                        if kind=='qa': lib.native_audit(counters)
                        before=list(counters)
                        assert lib.parallel_factor(c.byref(nn),c.byref(pi),c.byref(qi),cap)==1,(kind,mode,cap,r['n_hex'])
                        values=[]; verdicts=[]
                        for z in (pi,qi):
                            buf=c.create_string_buffer(160)
                            text(buf,16,c.byref(z))
                            values.append(int(buf.value,16))
                            verdicts.append(a4(c.byref(z)))
                        assert sorted(values)==[p,q] and all(s in (1,2) for s in verdicts)
                        trace={}
                        if kind=='qa':
                            lib.native_audit(counters)
                            names=('polynomials','negative_polynomials','roots','envelopes','witnesses','negative_witnesses')
                            trace=dict(zip(names,(y-x for x,y in zip(before,counters))))
                            assert trace['polynomials'] and trace['roots'] and trace['witnesses'],trace
                            if k<0: assert trace['negative_witnesses'] and trace['negative_polynomials'],trace
                        result.append(dict(kind=kind,mode=mode,workers=cap,bits=int(r['bits']),n=r['n_hex'],
                                           k=k,p=r['p_hex'],q=r['q_hex'],a4=verdicts,**trace))
            finally:
                for x in (pi,qi,nn): clear(c.byref(x))
    finally: pari.close()
    assert any(r.get('envelopes',0)>0 and r['k']<0 for r in result)
    a.out.write_text(json.dumps(result,indent=2)+'\n')
    print('untimed factor calls',len(result),'QA',sum(r['kind']=='qa' for r in result))
if __name__=='__main__':
    main()
