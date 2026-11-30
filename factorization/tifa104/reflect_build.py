"""Use polynomial roots directly on the merged one-chunk scalar sieve path."""
import argparse
import hashlib
import os
from pathlib import Path
import subprocess

from build_variant import compile_objects, link
from fill_build import RUST

HERE = Path(__file__).resolve().parent
MERGED_C = "768edc65c3f9e4ca6957e1c1e40ba431033c3a560c12937e26cd1570a83cef91"
FILL_RUST = "c33cca3fbf410ac0c7450fd6e566e20393ddd76101220d5abee3a300914b8016"


def once(source, before, after):
    if source.count(before) != 1:
        raise ValueError(f"unexpected source marker: {before!r}")
    return source.replace(before, after)


def checked(path, digest):
    source = path.read_bytes()
    if hashlib.sha256(source).hexdigest() != digest:
        raise ValueError(f"unexpected input source: {path}")
    return source.decode()


def negative_kernel():
    original = checked(HERE / "fill.rs", FILL_RUST)
    kernel = original[original.index("#[inline(always)]"):].replace(
        "tifa_rust_fill_single(", "tifa_rust_fill_negative(")
    for side in ("roots1", "roots2"):
        read = f"*{side}.add(i)"
        kernel = once(kernel, f"{read} as usize", f"negative_index(step, {read})")
    return (HERE / "reflect.rs").read_text() + "\n" + kernel


def sieve_source(source, check):
    proto = source[source.index("extern void tifa_rust_fill_single("):source.index("_Static_assert")]
    new_proto = proto + proto.replace("tifa_rust_fill_single(", "tifa_rust_fill_negative(")
    source = once(source, proto, new_proto)
    init = """    memcpy(sieve->sol1->data, sieve->poly->sol1->data, sizecp);
    memcpy(sieve->sol2->data, sieve->poly->sol2->data, sizecp);"""
    source = once(source, init, "    if (!single_rust_fill(sieve)) {\n    " + init.replace("\n", "\n    ") + "\n    }")
    source = once(source, "        reset_poly_sols(sieve);",
                  "        if (!single_rust_fill(sieve)) reset_poly_sols(sieve);")
    copies = """    memcpy(sol1, poly->sol1->data, cpsize);
    memcpy(sol2, poly->sol2->data, cpsize);"""
    source = once(source, copies, "    if (!single_rust_fill(sieve)) {\n    " + copies.replace("\n", "\n    ") + "\n    }")
    previous = """        tifa_rust_fill_single(sieve_data, sieve_length, fbdata, log_primes->data,
            sol1data, sol2data, single_counts(sieve), sieve->nprimes_no_buckets,
            sieve->first_sieved, poly->idx_of_a, nprimes_in_a);"""
    args = """(sieve_data, sieve_length, fbdata, log_primes->data,
                poly->sol1->data, poly->sol2->data, single_counts(sieve), sieve->nprimes_no_buckets,
                sieve->first_sieved, poly->idx_of_a, nprimes_in_a);"""
    new = ("        if (sieve->next_chunkno_to_fill > 0) {\n            tifa_rust_fill_single" + args
           + "\n        } else {\n            tifa_rust_fill_negative" + args + "\n        }")
    if check:
        anchor = "siqs_sieve_t* alloc_siqs_sieve(mpz_t n,"
        source = once(source, anchor, (HERE / "reflect_oracle.c").read_text() + "\n" + anchor)
        new = "        unsigned char *expected = expected_scores(sieve);\n" + new + """
        if (memcmp(expected, sieve_data, sieve_length)) abort();
        free(expected);
        fprintf(stderr, "MATCH %d %u\\n", sieve->next_chunkno_to_fill, sieve_length);"""
        backup = "    const uint32_t* const avoid = poly->idx_of_a;"
        source = once(source, backup,
                      '    fprintf(stderr, "NATIVE %d %u\\n", sieve->next_chunkno_to_fill, sieve_length);\n' + backup)
    return once(source, previous, new)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for k in ("stock", "merged", "tail", "scan", "fill", "out", "gmp", "flint", "mpfr"):
        p.add_argument(k, type=Path)
    p.add_argument("--check", action="store_true", help="paint every eligible half independently")
    a = p.parse_args()
    a.out.mkdir()
    original = checked(a.merged / "siqs_sieve.c", MERGED_C)
    source = sieve_source(original, a.check)
    objects = compile_objects(a.stock, a.out, {"siqs_sieve.c": source})
    rs = a.out / "negative.rs"
    rs.write_text(negative_kernel())
    negative = a.out / "negative.o"
    subprocess.run([*RUST, "-C", "panic=abort", "--crate-type=lib", "--emit=obj", rs, "-o", negative], check=True)
    if a.check:
        tests = a.out / "reflect-tests"
        subprocess.run([*RUST, "--test", HERE / "reflect_tests.rs", "-o", tests],
                       env=dict(os.environ, REFLECT_KERNEL_RS=str(rs.resolve())), check=True)
        subprocess.run([tests, "--test-threads=1"], check=True)
    objects += [a.tail / "timed/siqs.c.o", a.scan / "scan.o", a.fill / "fill.o",
                a.tail / "tail.o", negative]
    for mode in ("default", "balanced"):
        link(a.stock, a.out / f"service-{mode}", a.merged / f"driver-{mode}.c",
             objects, a.flint, a.gmp, a.mpfr)


if __name__ == "__main__":
    main()
