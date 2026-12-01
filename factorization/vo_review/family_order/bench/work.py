"""Collect public VO work counters in separate calls on the fixed scored products."""
import csv
import ctypes as C
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"measure"))
from run import COUNTS, Solver, Stats, Words, bind


class Params(C.Structure):
    _fields_=[("fb_size",C.c_int),("m",C.c_uint32),("q_cnt",C.c_int),
              ("lp_mult",C.c_uint32),("r2_exp",C.c_double),("pmin",C.c_uint32),
              ("hart_iters",C.c_uint32),("use_2lp",C.c_int),("slack",C.c_double),
              ("tiles",C.c_int),("negative",C.c_int)]


def main():
    folder=Path(sys.argv[1]).resolve()
    lib=folder/"work.dylib"
    subprocess.run(["clang","-dynamiclib",folder/"scalar.o","-lm","-o",lib],check=True)
    with (HERE/"inputs.tsv").open() as f:
        rows=[r for r in csv.DictReader(f,delimiter="\t") if r["group"]=="balanced"]
    assert len(rows)==12
    solver=Solver("vo",lib)
    default=bind(solver.lib,"vo_siqs208_default_params",[C.c_int],Params)
    parameterized=bind(solver.lib,"vo_siqs208_factor_params",
                       [C.c_void_p,Words,C.POINTER(Params),C.POINTER(Stats)],Words)
    try:
        with (HERE/"work.tsv").open("w") as f:
            out=csv.writer(f,delimiter="\t",lineterminator="\n")
            out.writerow(["seed","index","policy","q","mult","divisor",*COUNTS])
            for row in rows:
                n,p,q=(int(row[k],16) for k in ("n_hex","p_hex","q_hex"))
                for name,degree in (("vo_stock",9),("vo_q8",8),("vo_q9",9),("vo_q10",10)):
                    par=default(200)
                    assert (par.q_cnt,par.lp_mult)==(9,26)
                    if name=="vo_stock":
                        divisor,stats=solver.factor(n,True)
                    else:
                        par.q_cnt,par.lp_mult=degree,104
                        stats=Stats()
                        divisor=parameterized(solver.ctx,Words.from_int(n),
                                              C.byref(par),C.byref(stats)).number()
                    assert divisor in (p,q) and p*q==n
                    out.writerow([row["seed"],row["index"],name,degree,par.lp_mult,
                                  divisor,*(getattr(stats,k) for k in COUNTS)])
    finally:
        solver.close()


if __name__=="__main__":
    main()
