"""Observe the fixed manifest with the original TIFA policy and a diagnostic relink."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import re
import shlex
import subprocess
import tempfile


HERE = Path(__file__).resolve().parent
BASE = HERE.parents[3] / "claude-factor/baselines/build"
SOURCE = BASE / "tifa-src"
BUILD = BASE / "tifa-native"
LIB = BUILD / "lib/libtifa.0.5.1.dylib"
INPUT = HERE.parent / "inputs.tsv"
SCHEDULE = SOURCE / "lib/utils/src/ecm_schedule.c"
LINDEP = SOURCE / "lib/utils/src/lindep.c"
CURVES = SOURCE / "lib/data/src/z2z8_curves.c"
PINS = {
    INPUT: "c83379aa2aaa7b78cf1748af2e5291f8db2700ce14793aa1e3b0fdda605d4bef",
    LIB: "37f12389cd20b5ed140c9cb4c2fc68780053c035a1bcabd7e155979a99f6f2be",
    SCHEDULE: "e72c8158ee6cf8548825f259c80f21919a0d615adf8467a4bc2d9b02cb9db9bc",
    LINDEP: "b8c95761a59866be64a516c43c4998801b4df2c56d6513cf1b08401aa01128e4",
    CURVES: "2ac3b0a856e87369c228dce4bc0c5376bd47edd5ba3e997bf11141cbded3d3f6",
    SOURCE / "lib/utils/src/mont_ecm.c": "287ca98a15eff75c61ba447a714c9fe0ee68ed9bfe151871f96f08b089b3af49",
    SOURCE / "lib/algo/src/tifa_factor.c": "41785da1bec66c873dfae0e2339ae059f95b0440a588fa2a82f95e8b2ffca390",
}


def replace_after(text, section, original, modified):
    before, after = text.split(section, maxsplit=1)
    if after.count(original) != 1:
        raise ValueError(f"unmatched observation point in {section}")
    return before + section + after.replace(original, modified, 1)


def build(tmp, rows):
    (tmp / "fixture_numbers.h").write_text(
        "static const char *const fixture_numbers[] = {\n"
        + "".join(f'    "{row["n"]}",\n' for row in rows) + "};\n")
    sources = {file: file.read_text() for file in (SCHEDULE, LINDEP)}
    sources[SCHEDULE] = replace_after(sources[SCHEDULE], "bool ecm_schedule_prepass(",
        "if (mont_pm1(g, n, 2, schedule->pm1_plan) == 1) {",
        '''const bool got_pm1 = mont_pm1(g, n, 2, schedule->pm1_plan) == 1;
    observe_root(n, "pm1", -1, -1, PM1_B1, -1, got_pm1, g);
    if (got_pm1) {''')
    sources[SCHEDULE] = replace_after(sources[SCHEDULE], "static bool run_levels(",
        "if (mont_ecm_nth_curve(g, n, k++, plan)) {",
        '''const bool got_curve = mont_ecm_nth_curve(g, n, k++, plan);
            observe_root(n, "ecm", i, k-1, levels[i].b1, -1, got_curve, g);
            if (got_curve) {''')
    sources[LINDEP] = replace_after(sources[LINDEP], "ecode_t find_factors_decomp(",
        "mpz_gcd(gcd, x, n);",
        '''mpz_gcd(gcd, x, n);
        observe_root(n, "siqs", -1, -1, 0, idep,
                     mpz_cmp_ui(gcd, 1) > 0 && mpz_cmp(gcd, n) < 0, gcd);''')
    commands = json.loads((BUILD / "compile_commands.json").read_text())
    replaced = {}
    for file, content in sources.items():
        entry = next(e for e in commands if Path(e["file"]) == file)
        source = tmp / file.name
        source.write_text('#include <stdio.h>\n#include <gmp.h>\n'
            'extern void observe_root(mpz_srcptr, const char *, int, int, unsigned, int, int, mpz_srcptr);\n'
            + content)
        cmd = shlex.split(entry["command"])
        original_obj = cmd[cmd.index("-o") + 1]
        obj = str(tmp / (file.name + ".o"))
        replaced[original_obj] = obj
        cmd[cmd.index(original_obj)] = obj
        cmd[cmd.index(str(file))] = str(source)
        subprocess.run(cmd, cwd=entry["directory"], check=True)
    # Use the same compiled units as the native library. Replace only the two observed objects.
    link = shlex.split((BUILD / "lib/CMakeFiles/tifa_shared.dir/link.txt").read_text())
    objects = [replaced.get(arg, arg) for arg in link if arg.endswith(".o")]
    if set(replaced.values()) - set(objects):
        raise ValueError("missing observer object")
    cc = [link[0], "-std=c99", "-O2", "-I" + str(tmp), "-I" + str(BUILD),
          "-I/opt/homebrew/opt/gmp/include", *["-I" + str(SOURCE / f"lib/{sub}/include")
          for sub in ("algo", "data", "utils")], str(HERE / "observe.c")]
    tail = ["/opt/homebrew/opt/gmp/lib/libgmp.dylib", "-lm"]
    subprocess.run(cc + objects + tail + ["-o", str(tmp / "trace")], cwd=BUILD / "lib", check=True)
    subprocess.run(cc + [str(LIB), "-Wl,-rpath," + str(LIB.parent)] + tail
                   + ["-o", str(tmp / "stock")], check=True)


def collect(exe, rows):
    events = [[] for _ in rows]
    leaves = {}
    output = subprocess.check_output([str(exe)], text=True, timeout=180)
    for line in output.splitlines():
        kind, number, *fields = line.split("\t")
        idx = int(number)
        if kind == "leaves":
            if idx in leaves:
                raise ValueError("duplicate leaves")
            leaves[idx] = sorted(map(int, fields))
        elif kind == "event":
            method, level, k, b1, dep, hit, factor = fields
            events[idx].append((method, int(level), int(k), int(b1), int(dep), int(hit), factor))
        else:
            raise ValueError(line)
    expected = {i: sorted(int(row[f"p{j}"]) for j in range(4) if row[f"p{j}"]) for i, row in enumerate(rows)}
    if leaves != expected or any(math.prod(leaves[i]) != int(row["n"]) for i, row in enumerate(rows)):
        raise ValueError("inconsistent complete factorization")
    return leaves, events


def save(name, fields, lines):
    with (HERE / name).open("w") as out:
        writer = csv.writer(out, delimiter="\t", lineterminator="\n")
        writer.writerow(fields.split())
        writer.writerows(lines)


def report(rows, events):
    curves = [m.groups() for m in re.finditer(
        r"\{\s*(\d+)ULL,\s*(\d+)ULL,\s*(\d+)ULL,\s*(\d+)ULL\s*\}", CURVES.read_text())]
    if len(curves) != 27:
        raise ValueError("unexpected curve table")
    tries, roots = [], []
    for idx, (row, attempts) in enumerate(zip(rows, events)):
        if not attempts or attempts[0][0] != "pm1" or sum(e[5] for e in attempts) != 1 or not attempts[-1][5]:
            raise ValueError(f"incomplete first split for {idx}")
        base = (idx, row["block"], row["shape"])
        ks = [e[2] for e in attempts if e[0] == "ecm"]
        if ks != list(range(len(ks))):
            raise ValueError(f"nonconsecutive ECM identities on {idx}")
        for step, (method, level, k, b1, dep, hit, factor) in enumerate(attempts):
            identity = curves[k] if method == "ecm" else ("",) * 4
            tries.append(base + (step, method, level if level >= 0 else "", k if k >= 0 else "",
                "Z2xZ8" if method == "ecm" else "", *identity,
                b1 or "", b1 * 50 or "", max(105, b1) if b1 else "",
                dep if dep >= 0 else "", hit, factor))
        if factor == "" or not 1 < int(factor) < int(row["n"]) or int(row["n"]) % int(factor):
            raise ValueError(f"invalid root divisor on {idx}")
        roots.append(base + (method, len(ks), k if k >= 0 else "", b1 or "",
                             dep if dep >= 0 else "", factor, int(row["n"]) // int(factor)))
    save("events.tsv", "idx block shape step method level curve_k family dn dd yn yd b1 b2 effective_b1 dependency hit divisor", tries)
    save("roots.tsv", "idx block shape method curves_attempted hit_curve_k hit_b1 dependency divisor complement", roots)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build-only", type=Path, help="compile into a supplied scratch directory and stop")
    args = parser.parse_args()
    for path, digest in PINS.items():
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError(f"unexpected SHA-256 for {path.name}")
    with INPUT.open() as inp:
        rows = list(csv.DictReader(inp, delimiter="\t"))
    if len(rows) != 60 or any(int(row["idx"]) != i or int(row["n"]).bit_length() != 130 for i, row in enumerate(rows)):
        raise ValueError("fixture manifest mismatch")
    if args.build_only:
        args.build_only.mkdir(exist_ok=True)
        build(args.build_only.resolve(), rows)
        return
    with tempfile.TemporaryDirectory() as tmp:
        directory = Path(tmp)
        build(directory, rows)
        original, _ = collect(directory / "stock", rows)
        traced, events = collect(directory / "trace", rows)
        repeat, repeated_events = collect(directory / "trace", rows)
        if traced != original or repeat != original or events != repeated_events:
            raise ValueError("stock / instrumented outputs or trace replay disagree")
        report(rows, events)


if __name__ == "__main__":
    main()
