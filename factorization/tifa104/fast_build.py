"""Package the verified scalar changes into a standard TIFA static library."""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import tempfile

from build_variant import compile_objects, source_root
from fill_build import fill_source
from scan_build import DIGEST, RUST_FLAGS, scan_source
from tail_build import tail_source


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("stock", "out", "gmp"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--expanded", action="store_true",
                        help="use direct polynomial roots and allow up to 1024 primes in a single chunk")
    args = parser.parse_args()
    stock, out, gmp = (p.resolve() for p in (args.stock, args.out, args.gmp))
    src = source_root(stock) / "lib"
    bld = stock / "build"
    original = bld / "lib/libtifa.a"
    here = Path(__file__).resolve().parent
    inputs = {}
    for path, digest in [(src / "algo/src/siqs.c", "5c47926b8c410e68c57c59d232f3890309482c02610d1e0d200a6a2d58413f35"),
                         (src / "utils/src/siqs_sieve.c", DIGEST)]:
        body = path.read_bytes()
        if hashlib.sha256(body).hexdigest() != digest:
            raise ValueError(f"source differs from the verified SIQS input: {path}")
        inputs[path.name] = body.decode()
    db = json.loads((bld / "compile_commands.json").read_text())
    records = [r for r in db if "CMakeFiles/tifa_objects.dir/" in r["command"]]
    if not records:
        raise ValueError("missing TIFA compiler records")
    for record in records:
        flags = set(shlex.split(record["command"]))
        if not {"-fno-vectorize", "-fno-slp-vectorize", "-U__ARM_NEON", "-U__SSE2__",
                "-DTIFA_NO_SIEVE_GROUPS", "-DTIFA_NO_AVX512"} <= flags:
            raise ValueError("expected a scalar stock build")
    cc = shlex.split(records[0]["command"])[0]
    inputs["siqs.c"] = tail_source(inputs["siqs.c"])
    out.mkdir()
    rust_units = {name: here / f"{name}.rs" for name in ("scan", "fill", "tail")}
    if args.expanded:
        from wide_build import wide_rust, wide_sieve
        from reflect_build import negative_kernel, sieve_source
        inputs["siqs_sieve.c"] = sieve_source(wide_sieve(inputs["siqs_sieve.c"]), False)
        rust_units["fill"] = out / "fill.rs"
        rust_units["fill"].write_text(wide_rust())
        rust_units["negative"] = out / "negative.rs"
        rust_units["negative"].write_text(negative_kernel())
    else:
        inputs["siqs_sieve.c"] = scan_source(fill_source(inputs["siqs_sieve.c"]))
    objects = compile_objects(stock, out, inputs)
    for name, unit in rust_units.items():
        obj = out / f"{name}.o"
        subprocess.run(["rustc", *RUST_FLAGS, "--crate-type=lib", "--emit=obj", "-C", "panic=abort",
                        str(unit), "-o", str(obj)], check=True)
        objects.append(obj)
    library = out / "libtifa-fast.a"
    shutil.copyfile(original, library)
    before = Counter(subprocess.check_output(["ar", "t", library], text=True).splitlines())
    for i, obj in enumerate(objects):
        if before[obj.name] != (1 if i < 2 else 0):
            raise ValueError(f"unexpected archive member {obj.name}")
    archive_env = dict(os.environ, ZERO_AR_DATE="1")
    subprocess.run(["ar", "r", library, *objects], check=True, env=archive_env)
    subprocess.run(["ranlib", library], check=True, env=archive_env)
    after = Counter(subprocess.check_output(["ar", "t", library], text=True).splitlines())
    if after != before + Counter(obj.name for obj in objects[2:]):
        raise ValueError("archive has duplicate or missing members")
    for obj in objects:
        if subprocess.check_output(["ar", "p", library, obj.name]) != obj.read_bytes():
            raise ValueError(f"archive data differs for {obj.name}")
    with tempfile.TemporaryDirectory() as temp:
        native, packaged = (Path(temp) / name for name in ("native", "packaged"))
        for directory, archive in ((native, original), (packaged, library)):
            directory.mkdir()
            subprocess.run(["ar", "x", str(archive)], cwd=directory, check=True)
        replaced = {obj.name for obj in objects[:2]}
        for name in before:
            if name.endswith(".o") and name not in replaced:
                if (native/name).read_bytes() != (packaged/name).read_bytes():
                    raise ValueError(f"original object changed unexpectedly: {name}")
    includes = [bld, src / "algo/include", src / "data/include", src / "utils/include", gmp / "include"]
    subprocess.run([cc, "-O2", "-std=c11", "-fno-vectorize", "-fno-slp-vectorize",
                    *[f"-I{p}" for p in includes], str(here / "fast_cli.c"), library,
                    f"-L{gmp / 'lib'}", "-lgmp", "-pthread", "-lm", "-o", out / "tifa-fast"], check=True)
    print(library)


if __name__ == "__main__":
    main()
