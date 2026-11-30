"""Link the preset local magnitude threshold on top of the frozen merged BALANCED path."""
import argparse
import hashlib
from pathlib import Path
import subprocess

from build_variant import compile_objects, link
from fill_build import fill_source
from scan_build import DIGEST, RUST_FLAGS, scan_source


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("stock","tail","scan","fill","out","gmp","flint","mpfr"):
        p.add_argument(key,type=Path)
    p.add_argument("--diagnostics", action="store_true",
                   help="also link comparable stock and candidate collector counters")
    a = p.parse_args()
    a.out.mkdir()
    here = Path(__file__).resolve().parent
    original = (a.stock / "tifa_factor-0.5.1/lib/utils/src/siqs_sieve.c").read_bytes()
    if hashlib.sha256(original).hexdigest() != DIGEST:
        raise ValueError("pinned source mismatch")
    base = scan_source(fill_source(original.decode()))
    init = "    if (!sieve->clean) {\n        TIFA_MEMSET(sieve_data, sieve->threshold, sieve_length);\n    }"
    assert base.count(init) == 1
    result = base.replace(init, """    if (single_rust_fill(sieve) && mpz_sizeinbase(poly->n, 2) <= 112) {
        extern void tifa_magnitude_init(unsigned char *, uint32_t, uint32_t, uint32_t,
            uint32_t, uint32_t, double, double, double);
        tifa_magnitude_init(sieve_data, sieve_length, sieve->threshold, sieve->clean,
            sieve->next_chunkno_to_fill < 0, poly->q2,
            mpz_get_d(poly->a), mpz_get_d(poly->b), mpz_get_d(poly->c));
    } else """ + init.lstrip())
    objects = compile_objects(a.stock,a.out,{"siqs_sieve.c":result})
    test = a.out/"tests"
    subprocess.run(["rustc",*RUST_FLAGS,"--test",here/"magnitude.rs","-o",test],check=True)
    subprocess.run([test,"--test-threads=1"],check=True)
    mag = a.out/"magnitude.o"
    subprocess.run(["rustc",*RUST_FLAGS,"-C","panic=abort","--crate-type=lib","--emit=obj",
                    here/"magnitude.rs","-o",mag],check=True)
    objects.extend([a.tail/"timed/siqs.c.o",a.scan/"scan.o",a.fill/"fill.o",a.tail/"tail.o",mag])
    bridge = (here.parent/"hasse104/tifa_driver.c").read_text()
    if bridge.count("TIFA_FACTOR_RANDOM") != 1:
        raise ValueError("unexpected API configuration")
    driver = a.out/"balanced.c"
    driver.write_text(bridge.replace("TIFA_FACTOR_RANDOM","TIFA_FACTOR_BALANCED"))
    link(a.stock,a.out/"service",driver,objects,a.flint,a.gmp,a.mpfr)
    if a.diagnostics:
        base_objects = compile_objects(a.stock,a.out/"base",{"siqs_sieve.c":base})
        shared = [a.tail/"counts/siqs.c.o",a.scan/"scan.o",a.fill/"fill.o",a.tail/"tail.o"]
        link(a.stock,a.out/"base-counts",driver,base_objects+shared,a.flint,a.gmp,a.mpfr)
        link(a.stock,a.out/"mag-counts",driver,[objects[0],*shared,mag],a.flint,a.gmp,a.mpfr)


if __name__ == "__main__":
    main()
