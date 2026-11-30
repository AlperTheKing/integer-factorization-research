"""Verify the GMP quotient on directed signed controls and every matched live residual."""
import argparse
import csv
import io
import itertools
import math
import os
from pathlib import Path
import subprocess
import tempfile
import ext_study
import joint_holdout

HERE = Path(__file__).resolve().parent
HARNESS = """
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <gmp.h>
#include "cofactor_lift.c"
int main(void) {
    mpz_t x, y, n, q;
    mpz_inits(x, y, n, q, NULL);
    unsigned r;
    while (gmp_scanf("%Zd %Zd %Zd %u", x, y, n, &r) == 4) {
        int ok = lift_pair(q, x, y, n, r);
        gmp_printf("%d %Zd\\n", ok, q);
    }
    mpz_clears(x, y, n, q, NULL);
    return 0;
}
"""


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("checked_build","gmp","grid","panel"):
        p.add_argument(k,type=Path)
    a=p.parse_args()
    with tempfile.TemporaryDirectory() as work:
        tmp=Path(work)
        scratch=tmp/"signed.c"
        scratch.write_text(HARNESS)
        signed=tmp/"signed"
        subprocess.run(["clang","-O2","-std=c11",f"-I{HERE}",f"-I{a.gmp/'include'}",scratch,
                        a.checked_build/"cofactor_lift.o",f"-L{a.gmp/'lib'}","-lgmp","-o",signed],check=True)
        numerators=[0,1,-1,2**149+5,-2**179+7]
        moduli=[2,3,15,35,2**71-1,2**128-159]
        cofactors=[2,3,9,25,35,2991,14_999_999,15_000_000]
        cases=list(itertools.product(numerators,numerators,moduli,cofactors))
        payload="".join(f"{x} {y} {n} {r}\n" for x,y,n,r in cases)
        proc=subprocess.run([signed],input=payload,text=True,capture_output=True,check=True)
        nonunits=0
        for (x,y,n,r),line in zip(cases,proc.stdout.splitlines(),strict=True):
            ok,q=map(int,line.split())
            invertible=math.gcd(n,r)==1
            if bool(ok)!=invertible:
                raise ValueError((x,y,n,r))
            if not ok:
                nonunits+=1
                continue
            t=(-x*y*pow(n,-1,r))%r
            if q*r!=x*y+t*n or (q-x*y*pow(r,-1,n))%n:
                raise ValueError("signed exact quotient mismatch")
        print(f"{len(cases)} signed controls, including {nonunits} nonunits")
        with a.panel.open() as f:
            panel=list(csv.DictReader(f,delimiter="\t"))
        for group,widths in joint_holdout.GROUPS.items():
            rows=[r for r in panel if int(r["bits"]) in widths]
            directory=a.grid.resolve().parent if group.startswith("grid") else tmp
            run=subprocess.run([a.checked_build/"service"],input=ext_study.payload(rows),text=True,
                               capture_output=True,check=True,timeout=90,
                               env=dict(os.environ,TIFA_TUNING_DIR=str(directory),OMP_NUM_THREADS="1"))
            for r,v in zip(rows,csv.DictReader(io.StringIO(run.stdout),delimiter="\t"),strict=True):
                if any(v[k]!=r[k] for k in r) or v["fallback"]!="0":
                    raise ValueError(v)
            checks=run.stderr.splitlines()
            if not checks or set(checks)!={"checked lift"}:
                raise ValueError("missing checks or unexpected diagnostics")
            print(group, len(rows), len(checks), sep="\t")


if __name__=="__main__":
    main()
