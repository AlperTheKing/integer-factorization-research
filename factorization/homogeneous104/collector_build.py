"""Build the homogeneous collector using the previously checked prime-certificate implementation."""
import argparse
from pathlib import Path
import subprocess

HERE=Path(__file__).resolve().parent


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ("build","flint","gmp"): p.add_argument(arg,type=Path)
    args=p.parse_args()
    out=args.build.resolve()
    out.mkdir(parents=True,exist_ok=True)
    previous=(HERE.parent/"allrelations104/unrestricted.c").read_text()
    common=previous[:previous.index("static void polynomial(")]
    for old,new in (("static void emit(unsigned i, uwide v)","static void emit(unsigned i, int64_t u, uwide v)"),
                    ('printf("U %u", i);', 'printf("H %u %" PRId64, i,u);'),
                    ("static uint64_t positions, wider;","static uint64_t wider;")):
        if common.count(old)!=1: raise ValueError("affine collector interface changed")
        common=common.replace(old,new)
    (out/"atom_output.inc").write_text(common)
    subprocess.run(["cc","-O3","-Wall","-Wextra","-Werror","-std=gnu11",f"-I{out}",
                    f"-I{args.flint}/include",f"-I{args.gmp}/include",str(HERE/"collector.c"),
                    f"-L{args.flint}/lib",f"-L{args.gmp}/lib","-lflint","-lgmp",
                    "-o",str(out/"collector")],check=True)
