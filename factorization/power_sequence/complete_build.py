"""Extend the frozen direct schedule to every prime degree through 127."""
import argparse
from fractions import Fraction
import json
from math import gcd, isqrt, lcm
import os
from pathlib import Path
import platform
import subprocess

from broad_image_build import BOUND, DEGREES, FILTERS, decode, expand, sha

HERE = Path(__file__).resolve().parent
OUT = Path("/tmp").resolve() / "factor-power-sequence"
BASE = Path("/tmp").resolve() / "power-sequence" / "valuation_tables.rs"
SUFFIX = "dylib" if platform.system() == "Darwin" else "so"


def verified(path, expected):
    if sha(path) != expected:
        raise ValueError(f"pinned dependency changed: {path}")
    return path


def prime(e):
    return e >= 2 and all(e % p for p in range(2, isqrt(e) + 1))


def select(plans, full):
    uncovered = set(DEGREES).difference(full["covered"])
    todo = {p for p in uncovered if prime(p)}
    selected = []
    while todo:
        def cost(p):
            visits = plans[str(p)]["steps"]
            gain = sum(k % p == 0 for k in uncovered)
            return Fraction(visits, gain), visits, p
        _, visits, p = min(cost(p) for p in todo)
        gain = sorted(k for k in uncovered if k % p == 0)
        selected.append(dict(degree=p, visits=visits, added=gain))
        uncovered.difference_update(gain)
        todo.remove(p)
    assert not uncovered and len(selected) == 18
    primes = [p for p in DEGREES if prime(p)]
    assert set(primes) <= set(full["degrees"]) | {row["degree"] for row in selected}
    return selected


def packed_slot(words, modulus):
    for index, w in enumerate(words):
        if w % modulus == 0:
            return index
    feasible = [(lcm(w, modulus) // w, i) for i, w in enumerate(words) if lcm(w, modulus) < 1 << 64]
    if feasible:
        scale, index = min(feasible)
        words[index] *= scale
        return index
    words.append(modulus)
    return len(words) - 1


def write_tail(path, plans, selected, base):
    text, wheels, words, rules = [], [], [], []
    emitted = set()
    payload = 0
    for index, row in enumerate(selected):
        e = row["degree"]
        plan = plans[str(e)]
        m, primes, H = expand(e, base, plan["extra"])
        assert m == plan["modulus"] and len(H) == plan["count"]
        assert len(H) * ((BOUND + m - 1) // m) == row["visits"]
        filters = sorted((q for q in FILTERS if q not in primes and gcd(e, q-1) > 1),
                         key=lambda q: (-gcd(e, q-1), q))[:3]
        assert len(filters) <= 3
        tags = []
        for q in filters:
            h = gcd(e, q-1)
            tag = f"C_{q}_{h}"
            if tag not in emitted:
                colors = [pow(x, (q-1)//h, q) for x in range(q)]
                text.append(f"static {tag}: [u16; {q}] = {colors};")
                emitted.add(tag)
                payload += 2*q
            tags.append(f"Filter {{ prime:{q}, colors:&{tag} }}")
        wheels.append(f"Wheel {{ e:{e}, modulus:{m}, primes:&{list(primes)}, image:&{H}, filters:&[{','.join(tags)}] }},")
        payload += 4*(len(primes)+len(H))
        source = packed_slot(words, m)
        extra = [packed_slot(words, q) for q in filters] + [0]*(3-len(filters))
        rules.append(f"Rule {{ wheel:{index}, source:{source}, extra:{extra} }},")
    assert 0 < len(words) < 256
    text += ["static WHEELS: &[Wheel] = &[", *wheels, "];",
             f"static WORDS0: &[u64] = &{words};", "static MODE0: &[Rule] = &[", *rules, "];",
             "static WORDS1: &[u64] = WORDS0;", "static MODE1: &[Rule] = MODE0;"]
    path.write_text("\n".join(text) + "\n")
    degrees = [row["degree"] for row in selected]
    return dict(degrees=degrees, covered=[k for k in DEGREES if any(k % e == 0 for e in degrees)],
                visits=sum(row["visits"] for row in selected), max_big_reductions=len(words)), payload


def generate(plan_only):
    full_receipt = json.loads((HERE/"broad_image_build.json").read_text())
    algebra_file = verified(OUT/"algebra.json", full_receipt["algebra_sha"])
    algebra = json.loads(algebra_file.read_text())
    full = algebra["schedules"][1]
    assert full == full_receipt["schedules"][1]
    selected = select(algebra["plans"], full)
    total = full["visits"] + sum(row["visits"] for row in selected)
    assert total == 798872
    design = dict(bound=BOUND, full_visits=full["visits"], full_coverage=full["covered"],
                  tail=selected, total_visits=total, algebra_sha=sha(algebra_file))
    plan_path = HERE/"complete_plan.json"
    if plan_path.exists() and json.loads(plan_path.read_text()) != design:
        raise ValueError("existing schedule disagrees with the algebra")
    if not plan_path.exists():
        plan_path.write_text(json.dumps(design, indent=2)+"\n")
    if plan_only:
        print(sha(plan_path), total)
        return
    src = verified(HERE/"broad_image.rs", full_receipt["sha256"]["broad_image.rs"])
    verified(HERE/"broad_image_build.py", full_receipt["sha256"]["broad_image_build.py"])
    base = decode(verified(BASE, full_receipt["base_table"]))
    table = OUT/"prime_tail_tables.rs"
    schedule, payload = write_tail(table, algebra["plans"], selected, base)
    old = json.loads((HERE/"broad_sequence_build.json").read_text())
    full_lib = verified(OUT/f"libbroad.{SUFFIX}", full_receipt["sha256"][f"libbroad.{SUFFIX}"])
    brent = Path(old["providers"]["brent"])
    verified(brent, old["sha256"][brent.name])
    loader = verified(HERE/"sequence.rs", old["sha256"]["sequence.rs"])
    helper = verified(HERE/"refined.rs", old["sha256"]["refined.rs"])
    prefix = loader.read_text().split("struct Stages {", 1)[0]
    resolver = helper.read_text().split("fn probe_function(", 1)[1].split("fn image_function()", 1)[0]
    glue = HERE/"complete_sequence.rs"
    merged = OUT/"complete_sequence_provider.rs"
    merged.write_text(prefix+"fn probe_function("+resolver+glue.read_text())
    tail = OUT/f"libprime_tail.{SUFFIX}"
    target = OUT/f"libcomplete_sequence.{SUFFIX}"
    flags = ["rustc", "--edition=2021", "--crate-type=cdylib", "-C", "opt-level=3", "-C", "panic=abort",
             "-C", "target-cpu=generic", "-C", "no-vectorize-loops", "-C", "no-vectorize-slp"]
    gmp_lib = Path(os.getenv("GMP_LIB", "/opt/homebrew/opt/gmp/lib"))
    gmp = verified(gmp_lib/f"libgmp.{SUFFIX}", full_receipt["sha256"][f"libgmp.{SUFFIX}"])
    commands = [[*flags, "-L", "native="+str(gmp_lib), str(src), "-o", str(tail)],
                [*flags, str(merged), "-o", str(target)]]
    env = {**os.environ, "BROAD_TABLES":str(table), "COMPLETE_TAIL":str(tail),
           "COMPLETE_FULL":str(full_lib), "COMPLETE_BRENT":str(brent)}
    for cmd in commands:
        subprocess.run(cmd, env=env, check=True)
    paths = (table, src, full_lib, tail, brent, loader, helper, merged, target, glue, gmp,
             HERE/"broad_image_build.py", plan_path, Path(__file__))
    receipt = dict(commands=commands, compiler=subprocess.check_output(["rustc", "-V"], text=True).strip(),
                   providers=dict(full=str(full_lib),tail=str(tail),brent=str(brent)), source_table=sha(table),
                   array_bytes=payload, schedules=[schedule], total_visits=total,
                   sha256={p.name:sha(p) for p in paths})
    (HERE/"complete_build.json").write_text(json.dumps(receipt, indent=2)+"\n")
    print(target, sha(target), "tail payload", payload)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan-only", action="store_true")
    generate(parser.parse_args().plan_only)
