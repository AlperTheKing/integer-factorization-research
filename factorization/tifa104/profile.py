"""Instrument a separate diagnostic binary. Timings in the A/B study use ordinary builds."""
import argparse
import re
from pathlib import Path
from build_variant import compile_objects, link

SCOPES = {
    "tifa_factor.c": ["run_ecm_prepass"],
    "siqs.c": ["siqs_impl", "init_siqs_context", "init_factor_base_data", "collect_relations",
               "compute_reduced_polynomial_values", "keep_relations_with_smooth_gx",
               "collect_and_solve", "clear_siqs_context"],
    "siqs_sieve.c": ["fill_sieve", "scan_sieve"],
    "lindep.c": ["fill_trial_div_decomp"],
}
HERE = Path(__file__).resolve().parent
BRIDGE = HERE.parent / "hasse104/tifa_driver.c"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("stock", "out", "flint", "gmp", "mpfr"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    src = args.stock / "tifa_factor-0.5.1/lib"
    args.out.mkdir(parents=True, exist_ok=True)
    stages = [name for names in SCOPES.values() for name in names]
    header = args.out.resolve() / "phase.h"
    header.write_text("""
#include <stdint.h>
#include <time.h>
struct phase { unsigned index; uint64_t begin; };
extern uint64_t phase_ns[], phase_calls[];
static inline uint64_t phase_now(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (uint64_t)t.tv_sec * 1000000000 + t.tv_nsec;
}
static inline void phase_close(struct phase *p) {
    phase_ns[p->index] += phase_now() - p->begin;
    phase_calls[p->index]++;
}
""")
    bodies = {}
    for filename, names in SCOPES.items():
        path, = src.rglob(filename)
        body = path.read_text()
        for name in names:
            # Match the implementation, excluding its forward declaration.
            pattern = r"(?m)^([^\n;{}]*(?:\n\s*)?\b" + name + r"\([^;{}]*?\)\s*\{)"
            index = stages.index(name)
            injection = (f"\n    struct phase timer __attribute__((cleanup(phase_close)))"
                         f" = {{{index}, phase_now()}};")
            body, count = re.subn(pattern, lambda m: m.group(1) + injection, body)
            assert count == 1, (name, count)
        bodies[filename] = body
    body = BRIDGE.read_text().replace("int main(void)", f"uint64_t phase_ns[{len(stages)}], phase_calls[{len(stages)}];\nint main(void)")
    at = "        count++;"
    assert body.count(at) == 1
    body = body.replace(at, '        fprintf(stderr, "%s", hex);\n' +
                        ''.join(f'        fprintf(stderr, "\\t%llu\\t%llu", (unsigned long long)phase_calls[{i}], (unsigned long long)phase_ns[{i}]);\n' for i in range(len(stages))) +
                        '        fputc(10, stderr);\n        memset(phase_ns, 0, sizeof phase_ns);\n        memset(phase_calls, 0, sizeof phase_calls);\n' + at)
    bridge = args.out / "bridge.c"
    bridge.write_text("#include <string.h>\n" + body)
    objects = compile_objects(args.stock, args.out, bodies, ["-include", str(header)])
    link(args.stock, args.out / "profile", bridge, objects, args.flint, args.gmp, args.mpfr)
    (args.out / "columns").write_text("\t".join(["n_hex", *(s+t for s in stages for t in ("_calls", "_ns"))])+"\n")


if __name__ == "__main__":
    main()
