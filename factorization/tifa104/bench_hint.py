"""Relink the standard TIFA bridge with its documented balanced-input setting."""
import argparse
from pathlib import Path
from build_variant import link


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("stock_build", "out_dir", "flint", "gmp", "mpfr"):
        parser.add_argument(arg, type=Path)
    parser.add_argument("--scan-build", type=Path, help="use the same two scanner objects as the default arm")
    args = parser.parse_args()
    original = Path(__file__).resolve().parents[1] / "hasse104" / "tifa_driver.c"
    body = original.read_text()
    if body.count("TIFA_FACTOR_RANDOM") != 1:
        raise ValueError("stock hint marker changed")
    args.out_dir.mkdir()
    bridge = args.out_dir / "balanced.c"
    bridge.write_text(body.replace("TIFA_FACTOR_RANDOM", "TIFA_FACTOR_BALANCED"))
    objects = []
    if args.scan_build:
        objects = [args.scan_build / "sieve-rust-bridge.o", args.scan_build / "scan.o"]
    link(args.stock_build, args.out_dir / "service", bridge, objects, args.flint, args.gmp, args.mpfr)


if __name__ == "__main__":
    main()
