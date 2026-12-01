"""Relink the pinned, single-worker TIFA dispatcher and VO on fixed public inputs."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import shlex
import subprocess

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[4]
# The published checkout may live beside the separately supplied source trees.
DEFAULT_DEPENDENCIES = REPO if (REPO / "neon-factor/src/vo_siqs208.c").is_file() else REPO.parent
ROOT = Path(os.environ.get("VO_JOIN_DEPENDENCIES", str(DEFAULT_DEPENDENCIES))).resolve()
INPUT = HERE.parent / "inputs.tsv"
DIGEST = "7208f52b7bd0cdcad04689e1dca10c39f08d366adf110de4ddef99488c4b8088"
SOURCE = ROOT / "claude-factor/baselines/build/tifa-src"
BUILD = SOURCE.parent / "tifa-native"
VO = ROOT / "neon-factor/src"
GMP = Path("/opt/homebrew/opt/gmp")
LEVELS = {0: 0, 2: 15, 4: 20, 7: 25, 11: 30}
CONTROL = HERE.parents[2] / "multi_leaf/reference"
OBJECT_SET = "d5009ba6fab7b2e638a05ed39abce2c9899ce0e2b881ec9790a67a9c7aa818cd"
VO_HEADER = "c961da9eb5388c5b49c80f01ebb80301bc3512180b1b3424d65dd4129063f04d"
SCHEDULE = SOURCE / "lib/utils/src/ecm_schedule.c"
FACTOR = SOURCE / "lib/algo/src/tifa_factor.c"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def patch(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f"missing unique upstream code: {old}")
    return text.replace(old, new)


def patch_factor(source, cap=True):
    source = patch(source, '#include "impl.h"', '#include "impl.h"\nextern int join_vo_divisor(mpz_t, const mpz_t);')
    if cap:
        source = patch(source, "if (ecm_schedule_prepass(g, n, schedule, budget, max_bits))",
                   "if (mpz_sizeinbase(n, 2) == 130) max_bits = JOIN_TARGET_BITS;\n"
                   "    if (ecm_schedule_prepass(g, n, schedule, budget, max_bits))")
    return patch(source, "    siqs_params_t params;", """    if (sizen == 130 && mode == FIND_COMPLETE_FACTORIZATION) {
        mpz_t g;
        mpz_init(g);
        if (join_vo_divisor(g, n)) {
            mpz_array_t *found = alloc_mpz_array(4);
            append_mpz_to_array(found, g);
            mpz_divexact(g, n, g);
            append_mpz_to_array(found, g);
            ecode = add_found(factors, multis, found, n, mode);
            free_mpz_array(found);
            mpz_clear(g);
            return ecode;
        }
        mpz_clear(g);
    }
    siqs_params_t params;""")


def observed_schedule(source):
    marker = "bool ecm_schedule_prepass("
    before, after = source.split(marker, 1)
    old = "if (mont_pm1(g, n, 2, schedule->pm1_plan) == 1) {"
    after = patch(after, old, old + "\n        if (mpz_sizeinbase(n, 2) == 130) join_observe(1);")
    old = "if (mont_ecm_nth_curve(g, n, k++, plan)) {"
    before = patch(before, old, "if (mpz_sizeinbase(n, 2) == 130) join_observe(5);\n            " + old
                   + "\n                if (mpz_sizeinbase(n, 2) == 130) join_observe(2);")
    return "extern void join_observe(unsigned);\n" + before + marker + after


def compile_copy(original, modified, dest, defs, commands):
    entry = next(row for row in commands if Path(row["file"]).resolve() == original.resolve())
    command = shlex.split(entry["command"])
    obj = command[command.index("-o") + 1]
    command[command.index(obj)] = str(dest)
    command[command.index(entry["file"])] = str(modified)
    subprocess.run(command + defs, cwd=entry["directory"], check=True)
    return obj


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    expected = json.loads((CONTROL / "build.json").read_text())["sha256"]
    tifa = BUILD / "lib/libtifa.0.5.1.dylib"
    gmp = GMP / "lib/libgmp.dylib"
    upstream = [VO / "vo_siqs208.c", gmp, tifa, CONTROL / "bridge.c"]
    for file in upstream:
        if digest(file) != expected[file.name]:
            raise ValueError(f"upstream source differs: {file}")
    if digest(VO / "vo_siqs208.h") != VO_HEADER:
        raise ValueError("VO ABI differs")
    if digest(FACTOR) != "41785da1bec66c873dfae0e2339ae059f95b0440a588fa2a82f95e8b2ffca390":
        raise ValueError("dispatcher differs")
    if digest(SCHEDULE) != "e72c8158ee6cf8548825f259c80f21919a0d615adf8467a4bc2d9b02cb9db9bc":
        raise ValueError("curve scheduler differs")
    if digest(INPUT) != DIGEST:
        raise ValueError("fixture manifest differs")
    with INPUT.open() as fp:
        rows = list(csv.DictReader(fp, delimiter="\t"))
    if [int(r["idx"]) for r in rows] != list(range(181)):
        raise ValueError("fixture indices differ")
    numbers = [int(r["n"]) for r in rows]
    if len(set(numbers)) != len(numbers) or any(n.bit_length() != 130 for n in numbers):
        raise ValueError("fixtures must be distinct 130-bit products")
    table = [f"#define FIXTURE_COUNT {len(numbers)}", "static const uint64_t fixtures[FIXTURE_COUNT][4] = {"]
    for n in numbers:
        words = [f"UINT64_C({(n >> (64 * i)) & (2**64-1)})" for i in range(4)]
        table.append("    {" + ", ".join(words) + "},")
    (out/"fixtures.h").write_text("\n".join(table + ["};", ""]))
    commands = json.loads((BUILD/"compile_commands.json").read_text())
    link = shlex.split((BUILD/"lib/CMakeFiles/tifa_shared.dir/link.txt").read_text())
    original_objs = [s for s in link if s.endswith(".o")]
    obj_digest = hashlib.sha256()
    for obj in original_objs:
        obj_digest.update((obj + "\t" + digest(BUILD/"lib"/obj) + "\n").encode())
    if obj_digest.hexdigest() != OBJECT_SET:
        raise ValueError("original compiled TIFA object set differs")
    dispatcher = out/"tifa_factor.c"
    scheduler = out/"schedule.c"
    dispatcher.write_text(patch_factor(FACTOR.read_text()))
    scheduler.write_text(observed_schedule(SCHEDULE.read_text()))
    c = link[0]
    includes = [f"-I{out}", f"-I{BUILD}", f"-I{VO}", f"-I{GMP}/include",
                *[f"-I{SOURCE}/lib/{d}/include" for d in ("algo","utils","data")]]
    vo_obj = out/"vo.o"
    subprocess.run([c, "-O3", "-DNDEBUG", "-c", str(VO/"vo_siqs208.c"), "-o", str(vo_obj)], check=True)
    observed = out/"schedule.o"
    schedule_key = compile_copy(SCHEDULE, scheduler, observed, [], commands)
    libs = {}
    for count, bits in LEVELS.items():
        obj = out/f"factor-{count}.o"
        factor_key = compile_copy(FACTOR, dispatcher, obj, [f"-DJOIN_TARGET_BITS={bits}"], commands)
        if factor_key not in original_objs or schedule_key not in original_objs:
            raise ValueError("required original object absent from link command")
        for diag in (False, True):
            suffix = "-observed" if diag else ""
            dest = out/f"join{count}{suffix}.dylib"
            repl = {factor_key: str(obj)}
            if diag:
                repl[schedule_key] = str(observed)
            objects = [repl.get(s, s) for s in original_objs]
            symbols = ["fixture_init", "fixture_close", "fixture_call"] + (["fixture_diagnostic"] if diag else [])
            cmd = [c, "-O3", "-DNDEBUG", "-dynamiclib", "-install_name", f"@rpath/{dest.name}",
                   *includes, *(["-DJOIN_OBSERVE"] if diag else []), str(HERE/"bridge.c"),
                   *objects, str(vo_obj), str(gmp), "-lm",
                   *[f"-Wl,-exported_symbol,_{s}" for s in symbols], "-o", str(dest)]
            subprocess.run(cmd, cwd=BUILD/"lib", check=True)
            libs[dest.name] = digest(dest)
    hashes = {f.name: digest(f) for f in upstream + [INPUT, FACTOR, SCHEDULE, VO/"vo_siqs208.h", out/"fixtures.h"]}
    print(json.dumps(dict(compiler=subprocess.check_output([c,"--version"],text=True).splitlines()[0],
                          caps=LEVELS, sources=hashes, bridge_sha256=digest(HERE/"bridge.c"),
                          tifa_object_set=obj_digest.hexdigest(), dylibs=libs), indent=2))


if __name__ == "__main__":
    main()
