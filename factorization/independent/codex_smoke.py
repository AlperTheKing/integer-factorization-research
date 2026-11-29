"""Exercise both frozen adapters on the archived public primary window panel."""
import argparse
import csv
import ctypes
from pathlib import Path

HERE=Path(__file__).resolve().parent
WORD=ctypes.c_uint64
MASK=(1<<64)-1


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("directory",type=Path)
    args=ap.parse_args()
    with (HERE.parent/"results/window104-bench-inputs.tsv").open() as f:
        cases=[tuple(int(r[k],16) for k in ("n_hex","p_hex","q_hex")) for r in csv.DictReader(f,delimiter="\t")]
    if len(cases)!=132 or len({n for n,_,_ in cases})!=132 or any(p*q!=n for n,p,q in cases):
        raise ValueError("unexpected public panel")
    libraries=[ctypes.CDLL(str((args.directory/(name+".so")).resolve()))
               for name in ("codex-dyadic","codex-even-every2")]
    for lib in libraries:
        factor=lib.codex_factor
        factor.argtypes=[WORD,WORD]
        factor.restype=WORD
        for n,p,q in cases:
            if factor(n>>64,n&MASK) not in (p,q):
                raise ValueError("candidate did not return a certified factor of a public test input")
        # The known prime 2^89-1 is a native miss; the others exercise width guards.
        for n in ((1<<89)-1,15,(1<<105)+3):
            if factor(n>>64,n&MASK)!=0: raise ValueError("miss was not propagated")
        print(Path(lib._name).name,"verified factors",len(cases),"verified zero returns",3)


if __name__=="__main__": main()
