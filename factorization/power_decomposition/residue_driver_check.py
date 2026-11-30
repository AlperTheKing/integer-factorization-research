"""Audit complete output, actual split multiplicities, scan limits and rejected witnesses."""
import json
import math
import os
from pathlib import Path
import subprocess
import tempfile

from driver_build import HERE, digest
from driver_check import A4, RUST
from residue_driver_build import OUT

EXE = OUT/"driver"
HIDDEN = Path("/private/tmp/power-decomposition/libpp_hidden.dylib")
BOUND = (1 << 20) - 1
MODES = ("hrust", "parifull", "trial", "flinttrial", "res1", "res2", "resimage")
MOCK = r"""
#include <gmp.h>
#include <stdlib.h>
int pp_hidden_init_mode(unsigned mode) { return mode<=2; }
int pp_hidden(mpz_ptr d, mpz_srcptr n, unsigned mode) {
    if (getenv("FAULT")) {
        switch (atoi(getenv("FAULT"))) {
        case 1: mpz_set_ui(d,1); return 1;
        case 2: mpz_set(d,n); return 1;
        case 3: mpz_set_ui(d,11); return 1;
        default: return -1;
        }
    }
    if (mpz_divisible_ui_p(n,6)) {
        mpz_set_ui(d,6);
        return 1;
    }
    mpz_set_ui(d, 12345); /* A value accompanying a miss is immaterial. */
    return mode<=2 ? 0 : -1;
}
"""


def prime(n):
    return n>=2 and all(n%d for d in range(2, math.isqrt(n)+1))


def main():
    q = next(p for p in range(BOUND+1, BOUND+128) if prime(p))
    last = next(p for p in range(BOUND, BOUND-128, -1) if prime(p))
    # Include the last prime in range, and primes crossing GMP subtree boundaries.
    flags = bytearray([1])*(BOUND+1)
    flags[:2] = bytes(2)
    for p in range(2, math.isqrt(BOUND)+1):
        if flags[p]:
            start = p*p
            flags[start::p] = bytes((BOUND-start)//p+1)
    ps = [i for i, allowed in enumerate(flags) if allowed]
    batch = [ps[i] for block in (1, 2, 4, 8, 32, 256, 1024)
             for i in (64*block-1, 64*block) if i<len(ps)] + [last]
    cases = [{}, {2:6}, {2:189, 3:1}, {2:190, 3:1}, {2:156,3:155},
             {3:5,5:125}, {q:32}, {q:11, next(p for p in range(q+1,q+100) if prime(p)):10}]
    cases += [{p:11, q:10} for p in batch]
    values = [math.prod(p**e for p,e in f.items()) for f in cases]
    totals = {"requests":0,"A4_calls":0,"proper_hits":0,"misses":0,"skipped":0,"faults_rejected":0}
    observed = {}
    with tempfile.TemporaryDirectory() as root:
        mock = Path(root)/"mock.dylib"
        subprocess.run(["clang","-std=c11","-dynamiclib","-x","c","-","-I/opt/homebrew/opt/gmp/include",
                        "-L/opt/homebrew/opt/gmp/lib","-lgmp","-o",mock],input=MOCK,text=True,check=True)
        for library,methods in ((HIDDEN,MODES), (mock,("res1","res2","resimage"))):
            for cap in (1,2):
                for mode in methods:
                    proc=subprocess.run([EXE,mode,str(cap),RUST,A4],text=True,capture_output=True,check=True,
                        env=dict(os.environ,RESIDUE_LIB=str(library)),
                        input="".join(f"{n:x}\n" for n in values))
                    lines=proc.stdout.splitlines()
                    assert len(lines)==len(cases)+2
                    for f,n,line in zip(cases,values,lines[1:-1]):
                        row=line.split("\t")
                        assert len(row)==13 and row[0]=="row"
                        degree = math.gcd(*f.values()) if f else 1
                        expected_attempt=int(mode not in ("parifull","hrust") and degree==1 and n.bit_length()>=192)
                        d=int(row[10],16)
                        assert int(row[9])==expected_attempt
                        assert int(row[6])==(1 if mode=="parifull" else degree)
                        assert int(row[7])==len(f) and row[8]==",".join(f"{p:x}^{v}" for p,v in sorted(f.items()))
                        if expected_attempt:
                            if mode in ("trial","flinttrial"):
                                assert d==min([p for p in f if p<=BOUND],default=0)
                            if library==mock:
                                assert d==(6 if n%6==0 else 0)
                            if d:
                                assert 1<d<n and n%d==0
                                r=n
                                while r%d==0: r//=d
                                assert int(row[12])==1+int(r>1)
                                totals["proper_hits"]+=1
                            else:
                                assert row[12]=="0"; totals["misses"]+=1
                        else:
                            assert row[10:]==["0","0","0"]; totals["skipped"]+=1
                        totals["A4_calls"]+=len(f)
                        totals["requests"]+=1
                        desc=f"{'actual' if library==HIDDEN else 'mock'}:{mode}"
                        observed[desc] = observed.get(desc,0) + bool(d)
        n=2**156 * 3**155
        for bad in range(1,5):
            p=subprocess.run([EXE,"res1","1",RUST,A4],input=f"{n:x}\n",text=True,capture_output=True,
                             env=dict(os.environ,RESIDUE_LIB=str(mock),FAULT=str(bad)))
            assert p.returncode and "row\t" not in p.stdout and "invalid" in p.stderr
            totals["faults_rejected"]+=1
    data=dict(**totals, observed_hits=observed, smallest_excluded_prime=q, largest_included_prime=last,
              checksum={p.name:digest(p) for p in (EXE,RUST,A4,HIDDEN,Path(__file__))})
    (HERE/"residue_driver_check.json").write_text(json.dumps(data,indent=2)+"\n")
    print(json.dumps(totals))


if __name__=="__main__":
    main()
