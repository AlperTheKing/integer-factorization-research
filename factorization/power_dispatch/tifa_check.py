"""Check all four complete backends on exact labels before formal timing."""
from collections import Counter
import json
import math
import os
from pathlib import Path
import subprocess
from bench import A4, RUST, RESIDUAL
from tifa_build import HERE, BINARY, ident

METHODS = {"pari":"parifull", "residual":"res1", "tifa":"tifafull", "residual_tifa":"tifares1"}


def validate(row, vector, exponent, n, method):
    assert len(row)==15 and row[0]=="row" and row[8]==vector
    assert int(row[7])==len(vector.split(",")) if vector else int(row[7])==0
    requested = method in ("residual","residual_tifa") and n.bit_length() >=192 and exponent == 1
    assert int(row[9])==requested and int(row[6])==(exponent if method in ("residual","residual_tifa") else 1)
    d=int(row[10],16)
    assert not d or requested and 1<d<n and n%d==0
    assert bool(d)==bool(int(row[12]))
    assert int(row[13])==(max(1,int(row[12])) if method in ("tifa","residual_tifa") and n>1 else 0)
    assert int(row[14])>=0 and (method in ("tifa","residual_tifa") or int(row[14])==0)


def main():
    cases=[{}, {2:1}, {3:1}, {2:3,3:2,5:1}, {65537:4}, {2:30,7:9,11:5},
           {65537:13}, {2:1,65537:7,10007:7}, {2:14,3:1,65537:15},
           {2:1,3:1,5:1,7:1,11:1,65537:1,2147483647:6}, {65537:1,2147483647:7}]
    ns=[math.prod(p**e for p,e in parts.items()) for parts in cases]
    env=dict(os.environ,RESIDUE_LIB=str(RESIDUAL),PROBE_ROTATION_SEED="491993")
    counts=Counter()
    for method, token in METHODS.items():
        proc=subprocess.run([str(BINARY),token,"1",str(RUST),str(A4)],env=env,text=True,
             input="".join(f"{n:x}\n" for n in ns),capture_output=True,check=True,timeout=12)
        setup,*rows,rss=proc.stdout.splitlines()
        assert setup.startswith("setup\t") and rss.startswith("rss\t")
        for line,parts,n in zip(rows,cases,ns,strict=True):
            vector=",".join(f"{p:x}^{e}" for p,e in sorted(parts.items()))
            row=line.split("\t")
            validate(row,vector,math.gcd(*parts.values()) if parts else 1,n,method)
            counts["outputs"]+=1
            counts["A4"]+=int(row[7])
            counts["stock_tifa_jobs"]+=int(row[13])
    receipt=dict(counts=counts,methods=METHODS,input_cases=len(cases),driver=ident(BINARY),
                 check=ident(Path(__file__)))
    (HERE/"tifa_check.json").write_text(json.dumps(receipt,indent=2)+"\n")
    print(receipt)


if __name__=="__main__":main()
