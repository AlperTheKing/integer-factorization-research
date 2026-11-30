"""Check the actual polynomial generator, sieve scores and 128-bit products with Python integers."""
import argparse
import csv
import json
import math
from pathlib import Path
import subprocess
import tempfile

from family_odd_build import source_for_odd

HERE = Path(__file__).resolve().parent
PANEL = HERE.parents[1] / "tifa104/joint_holdout-inputs.tsv"


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("output", type=Path)
    args = ap.parse_args()
    with PANEL.open() as f:
        inputs = [int(r["n_hex"],16) for r in csv.DictReader(f,delimiter="\t")
                  if int(r["bits"]) in (72,80,96,104,120,128) and int(r["id"]) % 4 == 0]
    # Force examples where kN cannot be stored even in an unsigned 128-bit word.
    for diff in (5,13,19,65):
        n = 2**128-diff
        if all(n%(p*p) for p in range(2,100)):
            inputs.append(n)
    assert len(set(inputs))==len(inputs) and any(n*(n%8)>=2**128 for n in inputs)
    tally = {}
    with tempfile.TemporaryDirectory() as tmp:
        trace = Path(tmp) / "trace.rs"
        exe = Path(tmp) / "trace"
        for name in ("base","follow"):
            source = (HERE/"family.rs").read_text() if name=="base" else source_for_odd()
            cut = source.index("#[allow(dead_code)]\nfn main()")
            trace.write_text(source[:cut] + (HERE/"family_audit.rs").read_text())
            subprocess.run(["rustc","--edition=2021","-O","-A","dead_code",str(trace),"-o",str(exe)],check=True)
            arms = ("cross1","cross4","cross12") if name=="base" else ("negfixed",)
            for arm in arms:
                seen=[]
                counts={"inputs":0,"polynomials":0,"score_checks":0,"products":0,"wide_kN_inputs":0}
                run = subprocess.run([exe,arm],input="".join(f"{n:x}\n" for n in inputs),
                                     text=True,capture_output=True,check=True)
                for line in run.stdout.splitlines():
                    tag,*fields=line.split()
                    if tag=="N":
                        n,k=int(fields[0],16),int(fields[1])
                        assert k==n%8 and (k*n)%8==1
                        seen.append(n)
                        counts["inputs"]+=1
                        counts["wide_kN_inputs"]+=int(k*n>=2**128)
                        values=list(map(int,fields[2:]))
                        base=list(zip(values[::3],values[1::3],values[2::3],strict=True))
                        for p,r,_ in base: assert (r*r-k*n)%p==0
                    elif tag=="P":
                        a,b,c,scale,*odd=map(int,fields)
                        assert 0<b<=a and b*b-k*n==4*a*c
                        assert scale*scale*math.prod(odd)==4*a
                        counts["polynomials"]+=1
                    elif tag=="X":
                        x,raw=map(int,fields)
                        value=(a*x+b)*x+c
                        assert (2*a*x+b)**2-k*n==4*a*value and value
                        expected=0
                        for p,r,weight in base:
                            if value%p: continue
                            expected+=weight
                            if p<=31 and r:
                                power=p*p
                                while power<=2048 and value%power==0:
                                    expected+=weight
                                    power*=p
                        assert raw==expected,(arm,n,x,raw,expected)
                        counts["score_checks"]+=1
                    elif tag=="M":
                        a,b,c=map(int,fields)
                        assert c==a*b%n
                        counts["products"]+=1
                    else:
                        raise ValueError(tag)
                assert seen==inputs
                tally[arm]=counts
    args.output.write_text(json.dumps(tally,indent=2)+"\n")
    print(tally)

if __name__=="__main__":
    main()
