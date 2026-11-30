"""Replace only the native Y-product formation in the combined 0.5.2 archive."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess

from build_variant import compile_objects, link, source_root
from fill_build import RUST
from root_product_build import link_public_cli
from tail_build import one

HERE = Path(__file__).resolve().parent
SOURCE = "b8c95761a59866be64a516c43c4998801b4df2c56d6513cf1b08401aa01128e4"
HOOK = """extern uint32_t tifa_pack_half_exponents(const uint32_t *, const uint32_t *,
    uint32_t, uint64_t *, uint32_t);

static inline bool packed_y(uint64_t ym[2], uint32_t *ky, const mont2_t *m,
                            const uint32_t *base, const uint32_t *exps, uint32_t len) {
    uint64_t words[128];
    uint32_t count = tifa_pack_half_exponents(base, exps, len, words, 128);
    if (count > 128) return false;
    uint32_t j = 0, reductions = 0;
#if PACKED_PAIR_WORDS
    for (; j + 1 < count; j += 2) {
        const unsigned __int128 p = (unsigned __int128) words[j] * words[j+1];
        const uint64_t b[2] = {(uint64_t)p, (uint64_t)(p >> 64)};
        mont2_mul(ym, ym, b, m);
        reductions++;
    }
#endif
    for (; j < count; j++) {
        const uint64_t b[2] = {words[j], 0};
        mont2_mul(ym, ym, b, m);
        reductions++;
    }
    *ky = reductions;
    return true;
}

"""


def patch_source(body):
    marker = "static inline void mont2_residue("
    body = one(body, marker, HOOK + marker)
    begin = "        for (uint32_t i = 0; i < nprimes; i++) {\n            const unsigned long int p = base_data[i];"
    end = "        }\n#if (GMP_LIMB_BITS == 64) && defined(__SIZEOF_INT128__)\n        if (mont) {\n            mont2_unscale(xm,"
    assert body.count(begin) == body.count(end) == 1
    i = body.index(begin)
    j = body.index(end,i) + len("        }\n")
    wrapped = "#if (GMP_LIMB_BITS == 64) && defined(__SIZEOF_INT128__)\n"
    wrapped += "        if (!mont || !packed_y(ym, &ky, &mod, base_data, decomp, nprimes))\n#endif\n        {\n"
    wrapped += "".join("    "+line if not line.startswith("#") else line
                       for line in body[i:j].splitlines(keepends=True)) + "        }\n"
    return body[:i] + wrapped + body[j:]


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("stock","combined","drivers","flint","gmp","mpfr","out"):
        cli.add_argument(name,type=lambda s:Path(s).resolve())
    a = cli.parse_args()
    a.out.mkdir()
    original = source_root(a.stock)/"lib/utils/src/lindep.c"
    assert hashlib.sha256(original.read_bytes()).hexdigest() == SOURCE
    native = a.stock/"build/lib/libtifa.a"
    combined = a.combined/"libtifa-root-product.a"
    def member(arc,name):
        return subprocess.check_output(["ar","p",arc,name])
    assert member(native,"lindep.c.o") == member(combined,"lindep.c.o")
    body = patch_source(original.read_text())
    rust = a.out/"packed_extract.o"
    subprocess.run([*RUST,"-C","panic=abort","--crate-type=lib","--emit=obj",HERE/"packed_extract.rs","-o",rust],check=True)
    env = dict(os.environ,ZERO_AR_DATE="1")
    args = (a.flint,a.gmp,a.mpfr)
    for hint in ("default","balanced"):
        for engine,archive in (("stock",native),("combined",combined)):
            link(a.stock,a.out/f"{engine}-{hint}",a.drivers/f"driver-{hint}.c",[],*args,archive=archive)

    # The independent GMP check and native exponent counts exist only in the diagnostic object.
    qa = (HERE/"packed_extract_test.c").read_text()
    anchor = "static void mpz_set_mont2(mpz_t z, const uint64_t v[2])"
    trace = "            mpz_set_mont2(y, ym);"
    qa_body = one(body,anchor,"static void check_y(mpz_srcptr, mpz_srcptr, const uint32_t *, const uint32_t *, uint32_t, uint32_t, uint32_t);\n"+anchor)
    qa_body = one(qa_body,trace,trace+"\n            check_y(n,y,base_data,decomp,nprimes,kx,ky);")
    test = a.out/"test.c"
    test.write_text("int test_packed(void); int main(void) { return test_packed(); }\n")
    for name,flag in (("packed64",0),("packed128",1)):
        opts = [f"-DPACKED_PAIR_WORDS={flag}"]
        obj, = compile_objects(a.stock,a.out/name,{"lindep.c":body},opts)
        fast = a.out/f"libtifa-{name}.a"
        shutil.copyfile(combined,fast)
        subprocess.run(["ar","r",fast,obj,rust],env=env,check=True)
        subprocess.run(["ranlib",fast],env=env,check=True)
        assert all(member(fast,p.name)==p.read_bytes() for p in (obj,rust))
        check_obj, = compile_objects(a.stock,a.out/f"qa-{name}",{"lindep.c":qa_body+"\n"+qa},opts)
        for hint in ("default","balanced"):
            link(a.stock,a.out/f"{name}-{hint}",a.drivers/f"driver-{hint}.c",[],*args,archive=fast)
            link(a.stock,a.out/f"trace-{name}-{hint}",a.drivers/f"driver-{hint}.c",[check_obj],*args,archive=fast)
        link_public_cli(a.stock,a.gmp,fast,a.out/f"tifa-{name}")
        link(a.stock,a.out/f"test-{name}",test,[check_obj],*args,archive=fast)
        subprocess.run([a.out/f"test-{name}"],check=True)


if __name__ == "__main__":
    main()
