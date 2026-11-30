"""Compile and run TIFA's registered native C library tests against a selected archive."""
import argparse
import os
from pathlib import Path
import re
import subprocess
import tempfile
from build_variant import source_root


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("stock", "archive", "gmp"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--only", nargs="+", help="select registered test names")
    args = parser.parse_args()
    source = source_root(args.stock)
    tests = source / "tests"
    names = re.findall(r"^tifa_add_test\((\w+)\)", (tests/"CMakeLists.txt").read_text(), re.M)
    if args.only:
        unknown = set(args.only) - set(names)
        if unknown:
            parser.error(f"unknown test names: {unknown}")
        names = args.only
    includes = [args.stock.resolve()/"build", source/"lib/algo/include",
                source/"lib/data/include", source/"lib/utils/include", source/"lib/utils/src", tests,
                args.gmp.resolve()/"include"]
    archive = args.archive.resolve(strict=True)
    with tempfile.TemporaryDirectory() as tmp:
        for name in names:
            binary = Path(tmp) / name
            subprocess.run(["clang", "-O2", "-std=gnu11", *[f"-I{p}" for p in includes],
                            f'-DTIFA_TEST_FIXTURE_DIR="{tests / "fixtures"}"', str(tests/(name+".c")),
                            str(archive), f"-L{args.gmp.resolve()/'lib'}", "-lgmp", "-lm",
                            "-pthread", "-o", str(binary)], check=True)
            result = subprocess.run([binary], cwd=tmp, env=dict(os.environ, TIFA_TUNING_DIR=tmp),
                                    timeout=120, capture_output=True, text=True)
            if result.returncode:
                raise RuntimeError(f"{name} exited {result.returncode}\n{result.stdout}\n{result.stderr}")
            print(name, "passed", sep="\t", flush=True)


if __name__ == "__main__":
    main()
