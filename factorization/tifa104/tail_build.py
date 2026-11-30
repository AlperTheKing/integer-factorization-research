"""Build the last-batch experiment against the pinned scalar TIFA release."""
import argparse
import hashlib
from pathlib import Path
import subprocess

from build_variant import compile_objects, link


def one(s, old, new):
    if s.count(old) != 1:
        raise ValueError("unexpected TIFA source block")
    return s.replace(old, new)


def tail_source(original):
    source = one(original, '#include "siqs_sieve.h"', '''#include "siqs_sieve.h"
extern uint32_t tifa_tail_count(uint32_t, uint32_t, uint32_t, uint32_t);
#ifdef TIFA_COUNT_TAIL
static unsigned long long short_groups, saved_target_slots, empty_short, total_groups, total_candidates;
__attribute__((destructor)) static void print_tail_counts(void) {
    fprintf(stderr, "groups=%llu candidates=%llu shortened=%llu local_quota_delta=%llu empty_short=%llu\\n",
            total_groups, total_candidates, short_groups, saved_target_slots, empty_short);
}
#endif''')
    source = one(source, "uint32_t max_to_go    = nrels_to_go;",
                 "uint32_t max_to_go    = nrels_to_go;\n    bool shortened = false;")
    source = one(source, """idle_batches = (context->smooth_redgx->length == nrels)
                       ? idle_batches + 1 : 0;""", """const uint32_t gained = context->smooth_redgx->length - nrels;
        const uint32_t previous = context->to_collect;
        idle_batches = (gained == 0) ? idle_batches + !shortened : 0;
#ifdef TIFA_COUNT_TAIL
        total_groups++;
        total_candidates += previous;
        empty_short += shortened && gained == 0;
#endif""")
    end = "context->to_collect = MIN(context->to_collect, max_to_go);"
    source = one(source, end, end + """
        const uint32_t ordinary = context->to_collect;
        context->to_collect = tifa_tail_count(ordinary, nrels_to_go, previous, gained);
        shortened = context->to_collect < ordinary;
#ifdef TIFA_COUNT_TAIL
        short_groups += shortened;
        saved_target_slots += ordinary - context->to_collect;
#endif""")
    return source


def build(stock, out, gmp, flint, mpfr):
    here = Path(__file__).resolve().parent
    stock, out = stock.resolve(), out.resolve()
    out.mkdir()
    original = (stock / "tifa_factor-0.5.1/lib/algo/src/siqs.c").read_bytes()
    if hashlib.sha256(original).hexdigest() != "5c47926b8c410e68c57c59d232f3890309482c02610d1e0d200a6a2d58413f35":
        raise ValueError("unexpected TIFA 0.5.1 siqs.c")
    source = tail_source(original.decode())
    flags = ["--edition=2021", "-O", "-C", "target-cpu=generic", "-C", "no-vectorize-loops",
             "-C", "no-vectorize-slp"]
    test = out / "tests"
    subprocess.run(["rustc", *flags, "--test", here / "tail.rs", "-o", test], check=True)
    subprocess.run([test, "--test-threads=1"], check=True)
    rust_obj = out / "tail.o"
    subprocess.run(["rustc", *flags, "-C", "panic=abort", "--crate-type=lib", "--emit=obj",
                    here / "tail.rs", "-o", rust_obj], check=True)
    for name, cflags in [("timed", []), ("counts", ["-DTIFA_COUNT_TAIL"])]:
        objects = compile_objects(stock, out / name, {"siqs.c": source}, cflags)
        service = "tifa-service" if name == "timed" else "tifa-service-counts"
        link(stock, out / service, here.parent / "hasse104/tifa_driver.c",
             objects + [rust_obj], flint, gmp, mpfr)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ["stock", "out", "gmp", "flint", "mpfr"]:
        parser.add_argument(key, type=Path)
    args = parser.parse_args()
    build(args.stock, args.out, args.gmp, args.flint, args.mpfr)
