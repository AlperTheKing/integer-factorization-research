"""Run the resident-worker experiment using the packed matrices from bench.py."""
import argparse
from pathlib import Path
import subprocess
from bench import collect, HERE
from routing import write_routing

ap = argparse.ArgumentParser(description=__doc__)
ap.add_argument("--build", type=Path, required=True)
ap.add_argument("--out", type=Path, required=True)
args = ap.parse_args()
build = args.build.resolve()
exe = build/"resident"
subprocess.run(["rustc","--edition=2021","-C","opt-level=3","-C","target-cpu=generic",
                "-C","no-vectorize-loops","-C","no-vectorize-slp",str(HERE/"resident.rs"),
                "-o",str(exe)], check=True)
collect(exe, build/"inputs", args.out, "resident_", [("family",1),("family",2),("owner",2),
                                                    ("family",4),("owner",4)], 10)
write_routing(build / "inputs", args.out / "routing.tsv")
