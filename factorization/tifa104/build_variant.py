"""Recompile selected TIFA objects with their original flags and link a separate service."""
import json
from pathlib import Path
import shlex
import subprocess


def source_root(stock):
    """Resolve the source tree selected when CMake built the stock archive."""
    stock = Path(stock).resolve()
    cache = stock / "build/CMakeCache.txt"
    if cache.is_file():
        marker = "CMAKE_HOME_DIRECTORY:INTERNAL="
        for line in cache.read_text().splitlines():
            if line.startswith(marker):
                configured = Path(line[len(marker):])
                local = stock / configured.name
                return local if local.is_dir() else configured
    return stock / "tifa_factor-0.5.1"


def compile_objects(stock, work, sources, flags=()):
    stock = Path(stock).resolve()
    work = Path(work).resolve()
    work.mkdir(parents=True, exist_ok=True)
    db = json.loads((stock / "build/compile_commands.json").read_text())
    objects = []
    for name, body in sources.items():
        row, = [r for r in db if Path(r["file"]).name == name
                and "tifa_objects.dir/" in r["command"]]
        original = Path(row["file"]).resolve()
        copy = work / name
        copy.write_text(body)
        args = shlex.split(row["command"])
        obj = work / (name + ".o")
        args[args.index("-o") + 1] = str(obj)
        args[args.index("-c") + 1] = str(copy)
        args += ["-I", str(original.parent), *flags]
        subprocess.run(args, cwd=row["directory"], check=True)
        objects.append(obj)
    return objects


def link(stock, out, bridge, objects, flint, gmp, mpfr, archive=None):
    stock, out, bridge, flint, gmp, mpfr = map(lambda p: Path(p).resolve(),
                                               (stock, out, bridge, flint, gmp, mpfr))
    src = source_root(stock) / "lib"
    includes = [stock / "build", src / "algo/include", src / "utils/include",
                src / "data/include", flint / "include", gmp / "include", mpfr / "include"]
    subprocess.run(["clang", "-O3", "-DNDEBUG", "-std=c11", "-fno-vectorize",
                    "-fno-slp-vectorize", *["-I" + str(d) for d in includes],
                    str(bridge), *map(str, objects), str(archive or stock / "build/lib/libtifa.a"),
                    "-L" + str(flint / "lib"), "-lflint", "-L" + str(gmp / "lib"),
                    "-lgmp", "-pthread", "-lm", "-o", str(out)], check=True)
