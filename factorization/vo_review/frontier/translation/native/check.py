"""Check the fixture root orientations and complete arithmetic trajectories."""
import argparse
import csv
import ctypes as C
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
U=C.c_uint64


def bind(lib,name,args,ret):
    f=getattr(lib,name)
    f.argtypes=args; f.restype=ret
    return f


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    opts=p.parse_args()
    with (HERE.parent/"inputs.tsv").open() as f:
        rows=list(csv.DictReader(f,delimiter="\t"))
    pins=json.loads((HERE/"build.json").read_text())
    expected=[]; witnessed=0
    modes={}
    for name,digest in pins["libraries"].items():
        path=opts.out/name
        if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
            raise ValueError("binary changed")
        lib=C.CDLL(str(path.resolve()))
        startup=bind(lib,"fixture_init",[],C.c_int)
        close=bind(lib,"fixture_close",[],None)
        rank=bind(lib,"fixture_rank",[C.c_uint,C.c_int],C.c_int)
        fb=bind(lib,"fixture_base_hash",[C.c_uint,C.c_int],U)
        work=bind(lib,"fixture_work",[C.c_uint,C.POINTER(U)],C.c_int)
        if not startup() or rank(len(rows),1)!=0 or fb(len(rows),1)!=0:
            raise ValueError("bad initialization or index guard")
        results=[]; signs=[0,0]
        for r in rows:
            i=int(r["idx"]); pair={int(r["p"]),int(r["q"])}
            kk=tuple(rank(i,s) for s in [0,1])
            sums=tuple(fb(i,s) for s in [0,1])
            buf=(U*18)()
            if not work(i,buf) or sum(int(v)<<(64*j) for j,v in enumerate(buf[14:])) not in pair:
                raise ValueError((name,i,"factor"))
            signs[int(kk[1]<0)]+=1
            results.append((kk,sums,list(buf)))
            witnessed+=1
        close()
        if expected and results!=expected:
            raise ValueError((name,"trajectory mismatch",next(i for i in range(len(rows)) if results[i]!=expected[i])))
        expected=results
        modes[name]=signs
    print(json.dumps(dict(fixtures=len(rows),factor_calls=witnessed,rank_and_base_hash_checks=witnessed*2,
        allowed_negative_counts=modes,trajectory_sha256=hashlib.sha256(json.dumps(expected).encode()).hexdigest()),indent=2))


if __name__=="__main__": main()
