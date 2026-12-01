"""Measure only the pinned transfer fixtures, using the published common A4 endpoint."""
import csv
import gzip
import hashlib
import json
from pathlib import Path
import random
import subprocess
import sys

HERE = Path(__file__).resolve().parent
REVIEW = HERE.parents[1]
REF = REVIEW.parent / "reference104"
TRANSFER = REVIEW / "family_order/transfer"
sys.path.insert(0, str(REF / "early_square"))
from confirm import dispatch, parse
from wider_sign.study import A4

SCRATCH = Path("/private/tmp")
UPSTREAM = SCRATCH / "vo-first-factor-refs/msiqs.dylib"
OUT = SCRATCH / "vo-transfer-upstream-serial"
RUNNER = SCRATCH / "qs-early-square-runner/runner"
VO = SCRATCH / "family-order-transfer-fixture/native_q8"
SOURCE = SCRATCH / "asal-reference104-msiqs"
GMP = Path("/opt/homebrew/Cellar/gmp/6.3.0")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def checked_inputs():
    transfer = json.loads((TRANSFER / "pins.json").read_text())
    earlier = json.loads((REVIEW / "first_factor/reference/build.json").read_text())
    native = json.loads((REVIEW / "measure/build.json").read_text())
    reference = json.loads((REF / "race-freeze.json").read_text())
    source_pins = native["msiqs_top_level_source_and_header_sha256"]
    files = {
        TRANSFER / "inputs.tsv": transfer["inputs"],
        RUNNER: transfer["runner"],
        A4: transfer["A4"],
        VO / "retained.dylib": transfer["native_q8/retained.dylib"],
        UPSTREAM: earlier["sha256"]["msiqs.dylib"],
        GMP / "lib/libgmp.dylib": native["gmp_sha256"],
        **{SOURCE / name: value for name, value in source_pins.items()},
    }
    bridge = REF / "parallel_ref.c"
    direct = json.loads((SCRATCH / "parallel-ref-01/build.json").read_text())
    files[bridge] = direct["source_sha256"]
    assert direct["source_sha256"] in json.dumps(reference)
    assert earlier["msiqs_revision"] == native["msiqs_commit"] == direct["msiqs"]
    assert all(sha(path) == expected for path, expected in files.items())
    with (TRANSFER / "inputs.tsv").open() as stream:
        rows = list(csv.DictReader(stream, delimiter="\t"))
    assert len(rows) == len({r["n_hex"] for r in rows}) == 24
    return rows, files, earlier["msiqs_revision"]


def prepare():
    rows, files, rev = checked_inputs()
    OUT.mkdir(exist_ok=True)
    lines = ["static const uint64_t panel[][4] = {"]
    for row in rows:
        n = int(row["n_hex"], 16)
        words = [(n >> (64 * i)) & ((1 << 64) - 1) for i in range(4)]
        lines.append("    {" + ",".join(f"UINT64_C({w})" for w in words) + "},")
    (OUT / "panel.h").write_text("\n".join(lines + ["};", ""]))
    cmd = ["clang", "-O3", "-DNDEBUG", "-dynamiclib", "-Wl,-exported_symbol,_parallel_factor",
           f"-I{OUT}", f"-I{SOURCE}", f"-I{REF}", f"-I{GMP / 'include'}", str(HERE / "fixture.c"),
           str(UPSTREAM), str(GMP / "lib/libgmp.dylib"), "-o", str(OUT / "retained.dylib")]
    subprocess.run(cmd, check=True)
    for path in (HERE / "measure.py", HERE / "fixture.c", HERE / "protocol.md",
                 OUT / "panel.h", OUT / "retained.dylib"):
        files[path] = sha(path)
    pins = dict(msiqs_revision=rev, commands=[cmd], sha256={str(p):h for p,h in files.items()})
    (HERE / "pins.json").write_text(json.dumps(pins, indent=2, sort_keys=True) + "\n")


def main():
    if sys.argv[1:] == ["--prepare"]:
        prepare()
        return
    assert sys.argv[1:] == ["--run"]
    rows, _, _ = checked_inputs()
    pins = json.loads((HERE / "pins.json").read_text())["sha256"]
    assert all(sha(Path(p)) == h for p, h in pins.items())
    receipts = []
    for rep in range(3):
        cells = sorted({(r["bits"], r["seed"]) for r in rows})
        random.Random(f"upstream/cells/{rep}").shuffle(cells)
        for bits, seed in cells:
            cell = [r for r in rows if (r["bits"], r["seed"]) == (bits, seed)]
            warm = [r for r in cell if r["group"] == "warm"]
            scored = [r for r in cell if r["group"] == "balanced"]
            assert len(warm) == 1 and len(scored) == 3
            arms = [("native_q8", VO), ("upstream_serial", OUT)]
            random.Random(f"upstream/inputs/{rep}/{bits}/{seed}").shuffle(scored)
            random.Random(f"upstream/arms/{rep}/{bits}/{seed}").shuffle(arms)
            for arm, folder in arms:
                block = dict(repeat=rep, workers=1, bits=int(bits), arm=arm)
                order = warm + scored
                rec = dispatch(RUNNER, folder, block, order, None)
                calls, errors = parse(block, order, rec["lines"])
                receipts.append(dict(**block, seed=seed, requests=[r["n_hex"] for r in order], **rec))
                encoded = "".join(json.dumps(r, separators=(",", ":")) + "\n" for r in receipts)
                target = HERE / "receipts.jsonl.gz"
                temp = target.with_suffix(".partial")
                temp.write_bytes(gzip.compress(encoded.encode(), mtime=0))
                temp.replace(target)
                if errors or rec["status"] != "0" or len(calls) != 4:
                    raise RuntimeError((block, rec["diagnostic"], errors))
            print(f"{len(receipts)}/36 paired blocks", flush=True)


if __name__ == "__main__":
    main()
