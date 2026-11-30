"""Link two pinned Yamaquasi p-1 budgets ahead of the same TIFA 0.5.2 service."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

from rustlib_build import REVISION, LOCK, digest
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tifa104"))
from build_variant import link


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f"unexpected upstream driver at {old!r}")
    return text.replace(old, new)


def bridge(source):
    body = source.read_text()
    assert digest(source) == "20944caab0046cf1d9cde42a066b217d672b1695934e4186fac7daace1b7dffd"
    body = replace_once(body, "int main(void)", """extern uint64_t yama_divisor(unsigned, uint64_t, uint64_t);

int main(int argc, char **argv)""")
    body = replace_once(body, "    flint_set_num_threads(1);", """    if (argc != 2 || argv[1][1] || argv[1][0] < '0' || argv[1][0] > '2') return 2;
    unsigned mode = argv[1][0] - '0';
    flint_set_num_threads(1);""")
    body = replace_once(body, r"wall_ns\tcpu_ns", r"wall_ns\tcpu_ns\tprefix_hit\tprefix_ns")
    body = replace_once(body, "        int fallback = solve(n, words, &p, &q);", """        int hit = 0, fallback = 0;
        uint64_t prefix_ns = 0;
        if (mode) {
            uint64_t d = yama_divisor(mode, (uint64_t)(words >> 64), (uint64_t)words);
            if (d > 1 && words % d == 0 && words / d <= UINT64_MAX) {
                p = d;
                q = (uint64_t)(words / d);
                hit = valid_pair(words, p, q);
                if (hit && p > q) { uint64_t tmp = p; p = q; q = tmp; }
            }
            prefix_ns = nanos(CLOCK_MONOTONIC) - wall;
        }
        if (!hit) fallback = solve(n, words, &p, &q);""")
    body = replace_once(body, r'PRIu64 "\n",', r'PRIu64 "\t%d\t%" PRIu64 "\n",')
    return replace_once(body, "fallback, wall, cpu);", "fallback, wall, cpu, hit, prefix_ns);")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--one-curve", action="store_true", help="build the separate single ECM curve experiment")
    for name in ("yama", "cargo_home", "stock", "driver", "archive", "flint", "gmp", "mpfr", "out"):
        cli.add_argument(name, type=lambda s: Path(s).resolve())
    a = cli.parse_args()
    revision = subprocess.check_output(["git","-C",a.yama,"rev-parse","HEAD"], text=True).strip()
    assert revision == REVISION and digest(a.yama/"Cargo.lock") == LOCK
    a.out.mkdir()
    src = a.out / "source"
    src.mkdir()
    with subprocess.Popen(["git","-C",a.yama,"archive",REVISION], stdout=subprocess.PIPE) as archive:
        subprocess.run(["tar","-xf","-","-C",src],stdin=archive.stdout,check=True)
        assert archive.wait() == 0
    assert digest(src/"Cargo.lock") == LOCK
    wrapper = HERE/("rustlib_prefix_curve.rs" if a.one_curve else "rustlib_prefix.rs")
    shutil.copy2(wrapper, src/"prefix.rs")
    with (src/"Cargo.toml").open("a") as f:
        f.write('\n[[example]]\nname = "prefix"\npath = "prefix.rs"\ncrate-type = ["staticlib"]\n')
    flags = "-C target-cpu=generic -C no-vectorize-loops -C no-vectorize-slp"
    env = dict(os.environ,CARGO_HOME=str(a.cargo_home),CARGO_TARGET_DIR=str(a.out/"target"),RUSTFLAGS=flags)
    subprocess.run(["cargo","build","--release","--locked","--offline","-j1","--example","prefix"],
                   env=env,cwd=src,check=True)
    driver = a.out/"prefix.c"
    driver.write_text(bridge(a.driver))
    lib = a.out/"target/release/examples/libprefix.a"
    link(a.stock,a.out/"service",driver,[lib],a.flint,a.gmp,a.mpfr,archive=a.archive)
    meta = dict(revision=revision, rustflags=flags, hashes={k:digest(p) for k,p in
                {"service":a.out/"service","tifa_archive":a.archive,"driver":a.driver,
                 "instrumented_driver":driver,"upstream_pm1":src/"src/pollard_pm1.rs",
                 "lock":src/"Cargo.lock","prefix":wrapper}.items()})
    if a.one_curve:
        meta["hashes"]["upstream_ecm"] = digest(src/"src/ecm.rs")
    (a.out/"build.json").write_text(json.dumps(meta,indent=2)+"\n")


if __name__ == "__main__":
    main()
