"""Build public serial and auxiliary threaded msiqs references on the holdout manifest."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
WORKERS = HERE.parents[1]
REVIEW = WORKERS.parent
REF = REVIEW.parent / "reference104"
MANIFEST = HERE.parent / "fixtures/inputs.tsv"
FIXED = "eee8dec5898477b44a2633613aa870e8bf559ae173e924c7d5631ef75701367f"
TMP = Path("/private/tmp")
SOURCE = TMP / "asal-reference104-msiqs"
SERIAL_ENGINE = TMP / "vo-first-factor-refs/msiqs.dylib"
GMP = Path("/opt/homebrew/Cellar/gmp/6.3.0")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def archived_hash(path, recorded):
    if path.is_relative_to(REVIEW.parent):
        tail = path.relative_to(REVIEW.parent).parts
        matches = [digest for original,digest in recorded.items() if Path(original).parts[-len(tail):] == tail]
        if len(matches) != 1:
            raise ValueError(f"Expected one archived digest for {path.relative_to(REVIEW.parent)}")
        return matches[0]
    return recorded[str(path)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=TMP / "vo-holdout-upstream-rebuild")
    parser.add_argument("--receipt", type=Path, help="write independent build receipt (default: OUT/rebuild.json)")
    parser.add_argument("--check-inputs", action="store_true", help="check source pins and fixture shape without compiling")
    args = parser.parse_args()
    out = args.out.resolve()
    receipt = args.receipt.resolve() if args.receipt else out / "rebuild.json"
    earlier = json.loads((WORKERS / "upstream/pins.json").read_text())
    native = json.loads((REVIEW / "measure/build.json").read_text())
    upstream = native["msiqs_top_level_source_and_header_sha256"]
    assert all(sha(SOURCE / name) == digest for name, digest in upstream.items())
    revision = subprocess.check_output(["git", "-C", SOURCE, "rev-parse", "HEAD"], text=True).strip()
    assert revision == native["msiqs_commit"] == earlier["msiqs_revision"]
    subprocess.run(["git", "-C", SOURCE, "diff", "--quiet", "HEAD", "--", "*.c", "*.h"], check=True)
    c_adapter = WORKERS / "upstream/fixture.c"
    pinned = [SERIAL_ENGINE, GMP / "lib/libgmp.dylib", c_adapter, REF / "parallel_ref.c",
              TMP / "qs-early-square-runner/runner", TMP / "pairproof-a4-01/liba4pair.dylib"]
    assert all(sha(p) == archived_hash(p, earlier["sha256"]) for p in pinned)
    assert sha(MANIFEST) == FIXED
    with MANIFEST.open() as stream:
        panel = [int(r["n_hex"], 16) for r in csv.DictReader(stream, delimiter="\t")]
    assert len(panel) == len(set(panel)) == 24 and {n.bit_length() for n in panel} == {198, 200, 206}
    if args.check_inputs:
        print(f"Verified {len(panel)} fixture values, source files, and pinned dependencies.")
        return
    out.mkdir(parents=True, exist_ok=True)
    table = out / "panel.h"
    lines = ["static const uint64_t panel[][4] = {"]
    for n in panel:
        words = [(n >> (64 * i)) & ((1 << 64) - 1) for i in range(4)]
        lines.append("    {" + ",".join(f"UINT64_C({w})" for w in words) + "},")
    table.write_text("\n".join(lines + ["};", ""]))
    original = c_adapter.read_text()
    assert original.count("cap != 1") == original.count("archived_msiqs(n, p, q, 1)") == 1
    threaded = out / "fixture2.c"
    threaded.write_text(original.replace("cap != 1", "cap != 2")
                         .replace("archived_msiqs(n, p, q, 1)", "archived_msiqs(n, p, q, 2)"))
    common = ["clang", "-O3", "-DNDEBUG", "-dynamiclib", "-Wl,-exported_symbol,_parallel_factor",
              f"-I{out}", f"-I{SOURCE}", f"-I{REF}", f"-I{GMP/'include'}"]
    sources = [SOURCE / (name + ".c") for name in ("siqs", "lanczos", "pr32_iter", "tinyecm64")]
    commands, outputs = {}, {}
    for name, flags in (("serial", [c_adapter, SERIAL_ENGINE]),
                        ("threaded", ["-march=native", "-falign-loops=32", "-DPSIQS", "-pthread",
                                      threaded, *sources])):
        directory = out / name
        directory.mkdir(exist_ok=True)
        library = directory / "retained.dylib"
        cmd = [*common, *flags, GMP / "lib/libgmp.dylib", "-lm", "-o", library]
        subprocess.run(cmd, check=True)
        commands[name] = [str(i) for i in cmd]
        outputs[name] = sha(library)
    pins = dict(manifest=FIXED, msiqs_revision=revision, compiler=subprocess.check_output(
        ["clang", "--version"], text=True).splitlines()[0], commands=commands, outputs=outputs,
        sha256={str(p):sha(p) for p in [*pinned, MANIFEST, Path(__file__), threaded, table]},
        upstream_sources=upstream)
    receipt.write_text(json.dumps(pins, indent=2, sort_keys=True) + "\n")
    print(json.dumps(outputs))


if __name__ == "__main__":
    main()
