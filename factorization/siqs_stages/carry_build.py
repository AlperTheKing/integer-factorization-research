"""Build the scalar SIQS delayed-denominator branch using the ordinary stock driver."""
import json
import shlex
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DISPATCH = HERE.parent / "power_dispatch"
sys.path.insert(0, str(DISPATCH))
from tifa_build import BINARY, OUT, TIFA, ident, substitute

SOURCES = TIFA / "tifa_factor-0.5.2/lib"
DEST = OUT / "carry"
CARRY = DEST / "driver"
PINS = {
    "algo/src/siqs.c": "5c47926b8c410e68c57c59d232f3890309482c02610d1e0d200a6a2d58413f35",
    "utils/src/bernsteinisms.c": "924bcdcdb1b1ffa4385da2bef8a39d21e3a1df520cea6e3178d1efbb2cdb568c",
    "utils/src/lindep.c": "b8c95761a59866be64a516c43c4998801b4df2c56d6513cf1b08401aa01128e4",
}


def extend(src, signature, argument, names, end):
    """Keep the upstream ABI with a wrapper and produce the extended entry point."""
    a = src.index(signature)
    b = src.index(") {", a)
    base = src[a:b]
    name = signature.split()[1].split("(")[0]
    new = base.replace(name, name + "_carry", 1) + ", " + argument + ")"
    wrapper = base + ") {\n    return " + name + "_carry(" + names + ", NULL);\n}\n"
    cut = src.index(end, b)
    return src[:a] + new + src[b+1:cut] + wrapper + src[cut:], new + ";"


def relations(src):
    src, proto = extend(src, "uint32_t bern_21_rt_pairs_lp_siqs(", "uint32_t *den",
        "n, lpt, xi, smooth_yi, a_for_smooth_gx, cand_xi, cand_yi, cand_a, a_values, z",
        "uint32_t djb_batch_rt(")
    src = substitute(src, "if (0 == mpz_invert(nsp_inv, nsp, n)) {",
        "if (den ? mpz_gcd_ui(NULL, n, nsp_ui) != 1 : !mpz_invert(nsp_inv, nsp, n)) {")
    src = substitute(src, "                    mpz_mul(*x, *x, nsp_inv);", """                    if (den) {
                        den[xi->length] = nsp_ui;
                    } else {
                        mpz_mul(*x, *x, nsp_inv);
                    }""")
    return src, proto


def extraction(src):
    src, proto = extend(src, "ecode_t find_factors_decomp(", "const uint32_t *den",
        "factors, n, xi_array, yi_decomp, dependencies, factor_base",
        "//-----------------------------------------------------------------------------\n")
    # The marker ending the complete function is the following column-zero rule.
    marker = "        // The exponents are small: multiply"
    work = """        if (den) {
            const uint32_array_t *dep = dependencies->data[idep];
            uint32_t cursor = 0;
            while (cursor < dep->length) {
                uint64_t word = carry_word(den, dep->data, dep->length, &cursor);
                if (word == 1) break;
#if (GMP_LIMB_BITS == 64) && defined(__SIZEOF_INT128__)
                if (mont) {
                    const uint64_t operand[2] = {word, 0};
                    mont2_mul(ym, ym, operand, &mod);
                    ++ky;
                    continue;
                }
#endif
                mpz_mul_ui(y, y, (unsigned long)word);
                if (mpz_size(y) > mpz_size(n)) mpz_mod(y, y, n);
            }
        }
"""
    return substitute(src, marker, work + marker), proto


def collection(src):
    src = substitute(src, "    bool drop_duplicates;", "    uint32_t *carry_den;\n    bool drop_duplicates;")
    src = substitute(src, "    context->drop_duplicates = false;",
                     "    context->carry_den = NULL;\n    context->drop_duplicates = false;")
    src = substitute(src, "        free(context->relset);", "        free(context->carry_den);\n        free(context->relset);")
    # Collection may grow the relation arrays by several rounds. Reserve their
    # full native bound once. Keep the threaded collector on its existing path.
    marker = "    ecode_t ecode = (nthreads > 1)"
    src = substitute(src, marker, """    if (nthreads > 1) {
        restore_carry_rows(context->u, &context->carry_den, context->n);
    } else if (!context->carry_den && !context->drop_duplicates && params->use_large_primes) {
        const size_t maximum = (size_t)context->matrix_ncols
                             + (size_t)NRELATIONS_ROUNDS * params->nrelations;
        context->carry_den = tifa_calloc(maximum, sizeof(uint32_t));
    }
""" + marker)
    marker = "    context->drop_duplicates = true;\n\n    uint32_t relset_size"
    src = substitute(src, marker, "    restore_carry_rows(context->u, &context->carry_den, context->n);\n" + marker)
    src = substitute(src, "        bern_21_rt_pairs_lp_siqs(", "        bern_21_rt_pairs_lp_siqs_carry(")
    src = substitute(src, "            context->ptree->data[0]\n        );\n    } else {",
                     "            context->ptree->data[0], context->carry_den\n        );\n    } else {")
    src = substitute(src, "    ecode = find_factors_decomp(", "    ecode = find_factors_decomp_carry(")
    src = substitute(src, "                relations,\n                context->factor_base\n",
                     "                relations,\n                context->factor_base, context->carry_den\n")
    return substitute(src, '#include "tifa_alloc.h"', '#include "tifa_alloc.h"\n#include "carry_generated.h"')


RESTORE = """static void restore_carry_rows(mpz_array_t *u, uint32_t **slot, const mpz_t n) {
    if (!*slot) return;
    mpz_t r, inv;
    mpz_inits(r, inv, NULL);
    for (uint32_t i = 0; i < u->length; ++i) {
        if (!(*slot)[i]) continue;
        mpz_set_ui(r, (*slot)[i]);
        if (!mpz_invert(inv, r, n)) abort();
        mpz_mul(u->data[i], u->data[i], inv);
    }
    mpz_clears(r, inv, NULL);
    free(*slot);
    *slot = NULL;
}
"""


def build():
    assert sys.maxsize > (1 << 32)
    freeze = json.loads((DISPATCH / "tifa_build.json").read_text())
    archive = Path(freeze["archive"])
    flags_file = TIFA / "build/lib/CMakeFiles/tifa_objects.dir/flags.make"
    for path in (archive, BINARY, OUT / "driver.c", flags_file):
        assert ident(path) == freeze["paths"][str(path)], path
    for key, digest in PINS.items():
        assert ident(SOURCES / key) == digest, key
    DEST.mkdir(parents=True, exist_ok=True)
    siqs, bern, lindep = [(SOURCES / name).read_text() for name in PINS]
    bern, p1 = relations(bern)
    lindep, p2 = extraction(lindep)
    header = DEST / "carry_generated.h"
    header.write_text(p1 + "\n" + p2 + "\n" + RESTORE)
    decl = 'extern uint64_t carry_word(const uint32_t *, const uint32_t *, uint32_t, uint32_t *);\n'
    lindep = substitute(lindep, "ecode_t find_factors_decomp_carry(", decl + "ecode_t find_factors_decomp_carry(")
    flags = {k: shlex.split(v) for line in flags_file.read_text().splitlines()
             if line.startswith("C_") for k,v in [line.split(" = ",1)]}
    commands = []
    objects = []
    for name, source in (("siqs",collection(siqs)),("bernsteinisms",bern),("lindep",lindep)):
        path = DEST / (name + ".c")
        obj = DEST / (name + ".o")
        path.write_text(source)
        commands.append(["/usr/bin/clang", *flags["C_INCLUDES"], *flags["C_FLAGS"],
                         "-I"+str(DEST), "-c", str(path), "-o", str(obj)])
        objects.append(str(obj))
    rust = DEST / "carry.o"
    commands.append(["rustc","--crate-type","lib","--emit=obj","-O","-C","panic=abort",
                     "-C","no-vectorize-loops","-C","no-vectorize-slp",str(HERE/"carry.rs"),"-o",str(rust)])
    link = freeze["command"][:]
    link[link.index(str(archive)):link.index(str(archive))] = [*objects,str(rust)]
    link[-1] = str(CARRY)
    commands.append(link)
    for command in commands:
        subprocess.run(command, check=True)
    paths = [*(SOURCES / n for n in PINS), archive, BINARY, OUT/"driver.c", HERE/"carry.rs",
             Path(__file__).resolve(), header, *(DEST / (n + ".c") for n in ("siqs","bernsteinisms","lindep")), CARRY]
    (HERE/"carry_build.json").write_text(json.dumps(
        {"files":{str(p):ident(p) for p in paths},"commands":commands},indent=2)+"\n")


if __name__ == "__main__":
    build()
