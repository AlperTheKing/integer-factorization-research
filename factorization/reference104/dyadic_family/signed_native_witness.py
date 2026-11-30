"""Record and independently replay actual square congruences on negative native searches."""
import argparse
import csv
import json
from math import gcd
import os
from pathlib import Path
import subprocess
from signed_native_build import HERE, compile_objects, source_root
from signed_native_balanced import OBJECTS
from signed_native_audit import read


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('stock','references','qa','runner','panel','a4','grid','empty','work','out'):
        parser.add_argument(name,type=Path)
    args=parser.parse_args()
    work=args.work.resolve()
    entry=(source_root(args.stock)/'lib/utils/src/lindep.c').read_text()
    info=json.loads((args.references/'build.json').read_text())
    base=next(cmd for cmd in info['commands'] if cmd[-1].endswith('/retained.dylib'))
    arc=next(x for x in base if x.endswith('.a'))
    control,=compile_objects(args.stock,work/'stock',{'lindep.c':entry})
    assert control.read_bytes()==subprocess.check_output(['ar','p',arc,'lindep.c.o'])
    start=entry.index('ecode_t find_factors_decomp')
    marker='            if (NOT_IN_ARRAY == index_in_mpz_array(gcd, factors)) {'
    pos=entry.index(marker,start)
    trace='''            mpz_add(x,x,y);
            gmp_fprintf(stderr,"W %Zx %u %u %Zx %Zx %Zx\\n",
                        n,idep,dependencies->data[idep]->length,x,y,gcd);
            mpz_sub(x,x,y);
'''
    instrumented,=compile_objects(args.stock,work,{'lindep.c':entry[:pos]+trace+entry[pos:]})
    upstream=(HERE.parent/'parallel_ref.c').read_text()
    assert upstream.count('.hint=TIFA_FACTOR_RANDOM')==1
    bridge=work/'balanced.c'
    bridge.write_text(upstream.replace('.hint=TIFA_FACTOR_RANDOM','.hint=TIFA_FACTOR_BALANCED'))
    cmd=base.copy()
    i=next(i for i,x in enumerate(cmd) if x.endswith('/parallel_ref.c'))
    cmd[i:i+1]=[str(bridge),*(str((args.qa/'m3'/name).resolve()) for name in OBJECTS),str(instrumented)]
    cmd[-1]=str(work/'retained.dylib')
    subprocess.run(cmd,check=True)
    cases={}
    for row in read(args.panel):
        if row['group']=='negative':
            cases.setdefault(row['bits'],row)
    assert len(cases)==4
    with args.out.open('w') as stream:
        out=csv.writer(stream,delimiter='\t',lineterminator='\n')
        out.writerow('bits n_hex k dep_index relation_count x_hex y_hex gcd_hex other_hex checked_polys'.split())
        for row in cases.values():
            env=dict(os.environ,PAIRPROOF_REFERENCES=str(work),SIGNED_NATIVE_TRACE='1',OMP_NUM_THREADS='1',
                     A4PAIR_LIB=str(args.a4.resolve()),
                     TIFA_TUNING_DIR=str((args.grid if int(row['bits'])<=104 else args.empty).resolve()))
            p,q=(int(row[name],16) for name in ('p_hex','q_hex'))
            n=p*q
            k=int(row['signed_k'])
            assert k<0 and n==int(row['n_hex'],16)
            run=subprocess.run([args.runner.resolve(),'retained1'],input=row['n_hex']+'\n',
                               text=True,capture_output=True,env=env,check=True,timeout=25)
            mode,hn,hp,hq,wall,cpu,source,fallback=run.stdout.split()
            assert [mode,hn,hp,hq,source,fallback]==['retained1',row['n_hex'],row['p_hex'],row['q_hex'],'retained1','0']
            lines=[s.split() for s in run.stderr.splitlines()]
            polynomials=[line for line in lines if line[0]=='P']
            assert polynomials and all(int(line[1],16)==k*n for line in polynomials)
            records=[line for line in lines if line[0]=='W']
            assert records
            for _,modulus,idx,count,x,y,d in records:
                xx,yy,factor=(int(v,16) for v in (x,y,d))
                assert int(modulus,16)==n and (xx*xx-yy*yy)%n==0
                assert gcd(n,xx-yy)==factor and factor in {p,q} and int(count)>0
                out.writerow([row['bits'],hn,k,idx,count,x,y,d,format(n//factor,'x'),len(polynomials)])


if __name__=='__main__':
    main()
