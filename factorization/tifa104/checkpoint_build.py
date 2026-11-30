"""Build a single-thread early SIQS solve using a pinned TIFA 0.5.1 source tree."""
import argparse
from pathlib import Path
import subprocess
from build_variant import compile_objects, link

HERE = Path(__file__).resolve().parent


def replace_once(body, before, after):
    if body.count(before) != 1:
        raise ValueError(f"mismatched pinned TIFA source at {before}")
    return body.replace(before, after)


def modify_siqs(body, percent):
    old = "    context->matrix_nrows += params->nrelations;"
    body = replace_once(body, old, old + """
    const uint32_t stock_target = context->matrix_nrows;
    if (tifa_threads() == 1 && params->linalg_method != BLOCK_LANCZOS
        && params->nrelations == 8 && mpz_sizeinbase(context->n, 2) >= 72
        && mpz_sizeinbase(context->n, 2) <= 104) {
        context->matrix_nrows = early_relation_count(context->matrix_ncols,
                                                     params->nrelations, PERCENT);
    }""".replace("PERCENT", str(percent)))
    # Size the candidate pool and LP hash table for the ordinary target so that
    # growth after an unsuccessful checkpoint can use the original resources.
    body = replace_once(body, "context->npairs_wanted = context->matrix_nrows;",
                        "context->npairs_wanted = stock_target;")
    body = replace_once(body, "LP_TABLE_SLOTS_PER_ROW * context->smooth_redgx->alloced",
                        "LP_TABLE_SLOTS_PER_ROW * stock_target")
    old = """    const uint32_t extra = context->matrix_nrows - context->matrix_ncols;
    if ((step == 0) || (extra + step > NRELATIONS_ROUNDS * step)) {
        return false;
    }
    context->matrix_nrows += step;"""
    new = """    const uint32_t stock_target = context->matrix_ncols + step;
    if (context->matrix_nrows < stock_target) {
        context->matrix_nrows = stock_target;
    } else {
        const uint32_t extra = context->matrix_nrows - context->matrix_ncols;
        if ((step == 0) || (extra + step > NRELATIONS_ROUNDS * step)) {
            return false;
        }
        context->matrix_nrows += step;
    }"""
    body = replace_once(body, old, new)
    return '#include <stdint.h>\nextern uint32_t early_relation_count(uint32_t, uint32_t, uint32_t);\n' + body


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("stock", "out", "flint", "gmp", "mpfr"):
        parser.add_argument(name, type=Path)
    parser.add_argument("percent", type=int, choices=[60, 72, 84, 93, 96])
    args = parser.parse_args()
    src = args.stock / "tifa_factor-0.5.1/lib/algo/src/siqs.c"
    objects = compile_objects(args.stock, args.out, {"siqs.c": modify_siqs(src.read_text(), args.percent)})
    rs = args.out.resolve() / "checkpoint.o"
    subprocess.run(["rustc", "--edition=2021", "--crate-type=lib", "--emit=obj", "-C",
                    "panic=abort", "-C", "target-cpu=generic", "-C", "opt-level=3",
                    "-C", "no-vectorize-loops", "-C", "no-vectorize-slp",
                    str(HERE / "checkpoint.rs"), "-o", str(rs)], check=True)
    link(args.stock, args.out / "service", HERE.parent / "hasse104/tifa_driver.c",
         objects + [rs], args.flint, args.gmp, args.mpfr)


if __name__ == "__main__":
    main()
