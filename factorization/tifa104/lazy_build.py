"""Use TIFA's native on-demand plan cache from its first ECM level."""
import argparse
from pathlib import Path
from build_variant import compile_objects, link

HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("stock", "out", "flint", "gmp", "mpfr"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    plan_source = args.stock / "tifa_factor-0.5.1/lib/utils/src/ecm_schedule.c"
    body = plan_source.read_text()
    threshold = "#define EAGER_FBITS 60"
    if body.count(threshold) != 1 or "#define KEEP_FBITS  85" not in body:
        raise ValueError("requires pinned stock TIFA 0.5.1")
    # Keep all stage bounds, curves and p-1 parameters. Previously eager levels
    # are now handled by the same locked, retained acquisition as levels 65–85.
    body = body.replace(threshold, "#define EAGER_FBITS 0")
    objects = compile_objects(args.stock, args.out, {"ecm_schedule.c": body})
    link(args.stock, args.out / "service", HERE.parent / "hasse104/tifa_driver.c",
         objects, args.flint, args.gmp, args.mpfr)


if __name__ == "__main__":
    main()
