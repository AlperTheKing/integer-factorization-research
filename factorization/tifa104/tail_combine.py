"""Build the fixed tail, word scanner and single-chunk fill package in both hint modes."""
import argparse
from pathlib import Path

from build_variant import compile_objects, link


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ["stock", "tail", "scan", "fill", "out", "gmp", "flint", "mpfr"]:
        parser.add_argument(key, type=Path)
    a = parser.parse_args()
    a.out.mkdir()
    original = (a.stock / "tifa_factor-0.5.1/lib/utils/src/siqs_sieve.c").read_text()
    scan = (a.scan / "sieve-rust-bridge.c").read_text()
    fill = (a.fill / "siqs_sieve.c").read_text()
    start = original.index("static inline void scan_chunk(")
    stop = original.index("\n}", start) + 2
    if not scan.startswith(original[:start]) or not scan.endswith(original[stop:]):
        raise ValueError("the scanner changes more than the original scan function")
    if fill.count(original[start:stop]) != 1:
        raise ValueError("the fill patch has also changed the scan function")
    scan_function = scan[start:len(scan) - len(original[stop:])]
    merged = fill.replace(original[start:stop], scan_function)
    objects = compile_objects(a.stock, a.out, {"siqs_sieve.c": merged})
    objects += [a.tail / "timed/siqs.c.o", a.scan / "scan.o", a.fill / "fill.o", a.tail / "tail.o"]
    bridge = Path(__file__).resolve().parents[1] / "hasse104/tifa_driver.c"
    for hint in ["default", "balanced"]:
        body = bridge.read_text()
        if body.count("TIFA_FACTOR_RANDOM") != 1:
            raise ValueError("unexpected stock hint")
        copy = a.out / f"driver-{hint}.c"
        if hint == "balanced":
            body = body.replace("TIFA_FACTOR_RANDOM", "TIFA_FACTOR_BALANCED")
        copy.write_text(body)
        link(a.stock, a.out / f"service-{hint}", copy, objects, a.flint, a.gmp, a.mpfr)


if __name__ == "__main__":
    main()
