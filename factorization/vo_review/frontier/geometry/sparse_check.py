"""Check sparse update equivalence at every midpoint before running the follow-up."""
import csv
import ctypes as c
from pathlib import Path
import sys
import tempfile
from bench import measure
from build import build,inputs,HERE
from run import Solver,bind


def audit_sparse(folder,out):
    sparse=Solver("sparse_audit",folder/"sparse_audit.dylib")
    poly=Solver("poly",folder/"poly.dylib")
    hist=bind(sparse.lib,"geometry_work",[c.POINTER(c.c_uint64)],None)
    prev=[0]*67
    try:
        with (out/"mask_work.tsv").open("w") as f:
            w=csv.writer(f,delimiter="\t",lineterminator="\n")
            w.writerow("idx families zero_mask largest_mask polys all_bins sparse_bins".split())
            for idx,n,p,q in inputs():
                a,s=sparse.factor(n,True)
                b,t=poly.factor(n,True)
                assert a==b and a in (p,q)
                assert all(getattr(s,k)==getattr(t,k) for k,_ in s._fields_[:-3])
                result=(c.c_uint64*67)()
                hist(result)
                delta=[x-y for x,y in zip(result,prev)]
                prev=list(result)
                fam=sum(delta[:65])
                polys,updates=delta[-2:]
                assert polys==s.polys and fam<=polys and updates<=64*polys
                w.writerow([idx,fam,delta[0],max(j for j in range(65) if delta[j]),
                            polys,64*polys,updates])
    finally:
        sparse.close()
        poly.close()


def run(folder,a4,out):
    out.mkdir(exist_ok=True,parents=True)
    audit_sparse(folder,out)
    measure(folder,None,a4,out,("stock","family","poly","sparse"))


if __name__=="__main__":
    src,a4,out=map(Path,sys.argv[1:])
    with tempfile.TemporaryDirectory() as temp:
        folder=Path(temp)
        build(src,folder)
        run(folder,a4,out)
