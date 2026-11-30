"""Certify independent fixtures and audit wider signed polynomial and root traces."""
import argparse
import csv
import ctypes
import os
from pathlib import Path
import random
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'cofactor_strategy'))
from study_setup import Cert, PARI, draw_candidate_prime


def selector(provider):
    choose=ctypes.CDLL(str(provider.resolve())).signed_native_choice
    choose.argtypes=[ctypes.c_char_p]
    choose.restype=ctypes.c_int
    return choose


def one_fixture(cert,choose,bits,pbits,want):
    rng=random.Random(f'wider-sign-audit/1173071/{bits}/{pbits}/{want}')
    for i in range(4000):
        p,q=sorted((draw_candidate_prime(pbits,rng),draw_candidate_prime(bits-pbits,rng)))
        n=p*q
        if n.bit_length()!=bits or p==q or not cert.prime(p) or not cert.prime(q):
            continue
        hn=f'{n:x}'
        k=choose(hn.encode())
        if want=='negative-extended':
            if k<0 and (abs(k)*n).bit_length()>bits:
                return hn,p,q
        elif (k<0)==(want=='negative'):
            return hn,p,q
    raise RuntimeError('required fixed sign not found')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('providers',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--a4',type=Path,default=Path('/private/tmp/pairproof-a4-01/liba4pair.dylib'))
    parser.add_argument('--pari',type=Path,default=PARI)
    parser.add_argument('--gmp',type=Path,default=Path('/opt/homebrew/Cellar/gmp/6.3.0'))
    args=parser.parse_args()
    choose={m:selector(args.providers/'qa'/'balanced'/f'm{m}'/'retained.dylib') for m in (2,3)}
    cert=Cert(args.pari)
    # Only generated labels are provided to this driver. The native solver receives only N.
    try:
        cases=[(bits,width,sign,*one_fixture(cert,choose[3],bits,width,sign))
               for bits,width,sign in [(132,66,'negative'),(144,72,'positive'),
                                       (160,80,'negative'),(192,96,'negative'),(192,40,'positive'),
                                       (192,96,'negative-extended')]]
    finally:
        cert.close()
    with tempfile.TemporaryDirectory() as temp, args.output.open('w') as stream:
        exe=Path(temp)/'audit'
        subprocess.run(['clang','-O2','-std=c11','-I'+str(args.gmp/'include'),str(HERE/'providers_audit.c'),
                        '-L'+str(args.gmp/'lib'),'-lgmp','-o',str(exe)],check=True)
        out=csv.writer(stream,delimiter='\t',lineterminator='\n')
        out.writerow('bits small_bits adaptive_sign n_hex p_hex q_hex hint mode workers k p_a4 q_a4 checked_polys checked_roots'.split())
        for bits,width,sign,hn,p,q in cases:
            n=p*q
            # General and balanced run at both caps on the first width; check the upper boundary explicitly.
            if bits==132:
                arms=[(hint,m,cap) for hint in ('general','balanced') for m in (0,1,3) for cap in (1,2)]
            elif bits==144:
                arms=[('balanced',2,1),('general',3,1)]
            elif bits==160:
                arms=[('balanced',3,1)]
            elif width==96:
                arms=[('balanced',3,1 if sign=='negative-extended' else 2)]
            else:
                arms=[('general',3,1)]
            for hint,mode,cap in arms:
                qa=mode in choose
                root=args.providers/'qa' if qa else args.providers
                lib=root/hint/f'm{mode}'/'retained.dylib'
                k=choose[mode](hn.encode()) if qa else 0
                run=subprocess.run([exe,lib,args.a4,str(cap),hn],text=True,capture_output=True,
                                   env=dict(os.environ,OMP_NUM_THREADS='1',SIGNED_NATIVE_TRACE='1'),
                                   check=True,timeout=90)
                assert run.stdout.split()[:3]==[hn,f'{p:x}',f'{q:x}']
                pv,qv=run.stdout.split()[3:]
                count=roots=0
                for line in run.stderr.splitlines():
                    head,disc,ha,hb,nr=line.split()
                    d,a,b=int(disc,16),int(ha,16),int(hb,16)
                    assert head=='P' and d==n*k and a>0 and (b*b-d)%a==0
                    if k<0: assert (b*b-d)//a>0
                    assert int(nr)>0
                    roots+=int(nr)
                    count+=1
                if qa and hint=='balanced': assert count
                out.writerow([bits,width,sign,hn,f'{p:x}',f'{q:x}',hint,mode,cap,k or '',pv,qv,count,roots])
                stream.flush()


if __name__=='__main__':
    main()
