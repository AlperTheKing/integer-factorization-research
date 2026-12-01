"""Build and measure the fixed offline parity matrices on a 64-bit Darwin host."""
import argparse
import csv
import gzip
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from statistics import mean, median
from time import monotonic_ns

HERE = Path(__file__).resolve().parent
ARMS = [(s, w) for w in (1, 2, 4) for s in ("unified", "split")]


def summarize(raw, rss, path, arms=ARMS, repeats=12):
    samples = {}
    with gzip.open(raw, "rt") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            key = (r["trace"], r["method"], int(r["workers"]))
            samples.setdefault(key, []).append(int(r["ns"]))
    cases = sorted({k[0] for k in samples})
    if len(cases) != 16 or len(samples) != 16*len(arms) or any(len(v) != repeats for v in samples.values()):
        raise ValueError("timing matrix is incomplete")
    with path.open("w") as out:
        w = csv.writer(out, delimiter="\t", lineterminator="\n")
        w.writerow(("rows", "method", "workers", "mean_input_median_us", "peak_bytes_min", "peak_bytes_max"))
        for mode in ("stored", "all"):
            for method, workers in arms:
                times = [median(samples[c,method,workers]) for c in cases if c.endswith("-"+mode)]
                peaks = rss[method,workers]
                w.writerow((mode,method,workers,f"{mean(times)/1e3:.3f}",min(peaks),max(peaks)))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--build", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    if sys.platform != "darwin":
        raise SystemExit("The published memory observations use Darwin wait4 bytes.")
    build, out = args.build.resolve(), args.out.resolve()
    build.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    exe, inputs = build/"rank", build/"inputs"
    flags = ["--edition=2021", "-C", "opt-level=3", "-C", "target-cpu=generic",
             "-C", "no-vectorize-loops", "-C", "no-vectorize-slp"]
    subprocess.run(["rustc", *flags, str(HERE/"rank.rs"), "-o", str(exe)], check=True)
    start = monotonic_ns()
    subprocess.run([sys.executable, str(HERE/"pack.py"), str(inputs)], check=True)
    elapsed = monotonic_ns()-start
    bins = sorted(inputs.glob("*.bin"))
    metadata = {"rustc": subprocess.check_output(["rustc","--version"], text=True).strip(),
                "generic_scalar_flags": flags, "pack_ns_including_python_startup": elapsed,
                "packed_bytes": sum(p.stat().st_size for p in bins),
                "packed_sha256": {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in bins}}
    (out/"receipt.json").write_text(json.dumps(metadata, indent=2)+"\n")
    collect(exe, inputs, out, "", ARMS, 12)


def collect(exe, inputs, out, prefix, arms, repeats):
    raw = out/(prefix+"calls.tsv.gz")
    raw.write_bytes(gzip.compress(subprocess.check_output([str(exe),"time",str(inputs)]), mtime=0))
    rss = {arm:[] for arm in arms}
    with (out/(prefix+"rss.tsv")).open("w") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(("rep", "method", "workers", "process_peak_bytes"))
        for rep, order in enumerate((arms, arms[::-1]), 1):
            for method, workers in order:
                cmd = [str(exe),"rss",str(inputs),method,str(workers)]
                with subprocess.Popen(cmd) as process:
                    _, status, usage = os.wait4(process.pid, 0)
                    process.returncode = os.waitstatus_to_exitcode(status)
                    if process.returncode:
                        raise RuntimeError("rank/RSS measurement failed")
                rss[method,workers].append(usage.ru_maxrss)
                writer.writerow((rep,method,workers,usage.ru_maxrss))
    summarize(raw,rss,out/(prefix+"summary.tsv"),arms,repeats)


if __name__ == "__main__":
    main()
