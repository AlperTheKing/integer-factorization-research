"""Build a scalar cofactor-lifting candidate from the packaged joint TIFA 0.5.1 library."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess

from build_variant import compile_objects, link
from fill_build import RUST
from reflect_build import checked, once

HERE = Path(__file__).resolve().parent
SOURCE = "924bcdcdb1b1ffa4385da2bef8a39d21e3a1df520cea6e3178d1efbb2cdb568c"


def source_with_lift(original):
    pos = original.index("uint32_t bern_21_rt_pairs_lp_siqs(")
    after = original.index("\n}\n",pos) + 3
    head, tail = original[:pos], original[pos:after]
    begin = tail.index("                    if (0 == mpz_invert(nsp_inv, nsp, n))")
    end = tail.index("                    *matching_a = *candidate_a;", begin)
    tail = tail[:begin] + """                    if (!lift_pair(*x, *candidate_x, found_x, n, nsp_ui)) {
                        goto next_candidate;
                    }
""" + tail[end:]
    for dead in ("    mpz_t nsp_inv;\n    mpz_init(nsp_inv);\n", "    mpz_clear(nsp_inv);\n",
                 "                    mpz_mul(*x, *candidate_x, found_x);\n",
                 "                    mpz_mul(*x, *x, nsp_inv);\n"):
        tail = once(tail, dead, "")
    return head + (HERE / "cofactor_lift.c").read_text() + "\n" + tail + original[after:]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for k in ("stock", "package", "driver", "gmp", "flint", "mpfr", "out"):
        parser.add_argument(k,type=Path)
    parser.add_argument("--check",action="store_true")
    a=parser.parse_args()
    a.out.mkdir()
    src = a.stock / "tifa_factor-0.5.1/lib/utils/src/bernsteinisms.c"
    flags = ["-DTIFA_CHECK_COFACTOR_LIFT"] if a.check else []
    objects = compile_objects(a.stock, a.out, {src.name:source_with_lift(checked(src,SOURCE))}, flags)
    rust = a.out / "cofactor_lift.o"
    rs = HERE / "cofactor_lift.rs"
    subprocess.run([*RUST, "-C", "panic=abort", "--crate-type=lib", "--emit=obj", rs, "-o", rust],
                   check=True)
    if a.check:
        test = a.out / "word-test"
        subprocess.run([*RUST,"--test",rs,"-o",test],check=True)
        subprocess.run([test,"--test-threads=1"],check=True)
    archive = a.out / "libtifa-lift.a"
    shutil.copyfile(a.package / "libtifa-fast.a",archive)
    subprocess.run(["ar","r",archive,*objects,rust],env=dict(os.environ,ZERO_AR_DATE="1"),check=True)
    subprocess.run(["ranlib",archive],check=True)
    for obj in [*objects,rust]:
        if subprocess.check_output(["ar","p",archive,obj.name]) != obj.read_bytes():
            raise ValueError(f"archive mismatch: {obj.name}")
    link(a.stock,a.out/"service",a.driver,[],a.flint,a.gmp,a.mpfr,archive=archive)


if __name__=="__main__":
    main()
