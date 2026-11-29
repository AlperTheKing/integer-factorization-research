"""Certify exact prime-form orders, generated 2-torsion and the bounded mixed search."""
import argparse
import csv
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
MULTIPLIERS = (1,3,5,7)


def read(path):
    with open(path) as f:
        yield from csv.DictReader((s for s in f if not s.startswith("#")),delimiter="\t")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest")
    p.add_argument("--gp",default="gp")
    p.add_argument("--limit",type=int)
    args = p.parse_args()
    cases = list(read(args.manifest))
    if args.limit is not None:
        cases=cases[:args.limit]
    print("seed","id","bits","n_hex","k","candidate_multiple","two_torsion_size","productive_forms",
          "any_divisor_hex","descent_steps","mixed_divisor_hex",
          *(f"{name}{i}" for i in range(4) for name in ("prime","order","top_divisor_hex")),sep="\t",flush=True)
    for case in cases:
        n, a, b = (int(case[s],16) for s in ("n_hex","p_hex","q_hex"))
        if a*b!=n or a>=b or n.bit_length()!=int(case["bits"]):
            raise ValueError("invalid synthetic product")
        body = f'print("P ",isprime({a})*isprime({b}))\n' + "".join(f"fsaudit({n},{k})\n" for k in MULTIPLIERS)
        run = subprocess.run([args.gp,"-qf","-s","64000000",str(HERE/"order.gp")],input=body,
                             text=True,capture_output=True,check=True)
        lines=run.stdout.splitlines()
        if run.stderr or len(lines)!=21 or lines[0]!="P 1":
            raise RuntimeError(f"PARI audit failed for {n:x}: {run.stderr} {lines[:2]}")
        for i,k in enumerate(MULTIPLIERS):
            record = lines[1+5*i].split()
            if len(record)!=9 or record[:3]!=["C",str(n),str(k)]:
                raise ValueError("mistagged audit")
            h,size,good,div,steps,mix = map(int,record[3:])
            generators=[]
            if size not in (1,2,4,8,16) or not 0<=good<size or bool(good)!=bool(div):
                raise ValueError("invalid subgroup certificate")
            if div not in (0,a,b) or mix not in (0,a,b) or mix and not good:
                raise ValueError("invalid constructive divisor")
            for s in lines[2+5*i:6+5*i]:
                mark,l,o,w=s.split()
                l,o,w=int(l),int(o),int(w)
                if mark!="G" or o<1 or h%o or w not in (0,a,b) or w and not good:
                    raise ValueError("invalid individual order certificate")
                generators.extend((l,o,f"{w:x}"))
            print(case["seed"],case["id"],case["bits"],case["n_hex"],k,h,size,good,
                  f"{div:x}",steps,f"{mix:x}",*generators,sep="\t",flush=True)


if __name__=="__main__":
    main()
