"""Build the labelled-fixture worker against the archived unmodified sources on macOS."""
import csv
import json
import hashlib
from pathlib import Path
import subprocess
import sys

here = Path(__file__).resolve().parent
review = here.parents[1]
out, vo, ms, gmp, a4 = (Path(s).resolve() for s in sys.argv[1:])
out.mkdir(parents=True, exist_ok=True)
pins = json.loads((review/"measure/build.json").read_text())
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
manifest = here.parent/"inputs.tsv"
assert sha(manifest) == "74820421c52009a8f5f781aa0037851de18baa7b8a969e168bff58ecbc695add"
with manifest.open() as f:
    rows = list(csv.DictReader(f, delimiter="\t"))
assert [int(r["idx"]) for r in rows] == list(range(17))
table = []
for r in rows:
    n, p, q = (int(r[c]) for c in ("n", "p", "q"))
    assert p*q == n and 0 < p < q and n.bit_length() == 200 and q.bit_length() <= 100
    table.append(f"(Words({[(n >> (64*i)) % 2**64 for i in range(4)]}), {p}, {q}),")
(out/"fixtures.rs").write_text("[\n" + "\n".join(table) + "\n]\n")
for s in ("vo_siqs208.c", "vo_siqs208.h"):
    assert sha(vo/s) == pins["vo_sources_sha256"][s]
for s, digest in pins["msiqs_top_level_source_and_header_sha256"].items():
    assert sha(ms/s) == digest
assert sha(a4) == pins["a4_sha256"]
assert sha(gmp/"lib/libgmp.dylib") == pins["gmp_sha256"]
bridge = review/"measure/ms_bridge.c"
assert sha(bridge) == pins["msiqs_bridge_sha256"]
rev = subprocess.check_output(["git", "-C", ms, "rev-parse", "HEAD"], text=True).strip()
assert rev == pins["msiqs_commit"]
ms_flags = ["-march=native", "-falign-loops=32", "-UPSIQS", "-I"+str(ms), "-I"+str(gmp/"include")]
srcs = [(vo/"vo_siqs208.c", ["-DNDEBUG"]), (bridge, ms_flags), (here/"rss.c", [])]
srcs.extend((ms/(stem+".c"), ms_flags) for stem in ("siqs", "lanczos", "pr32_iter", "tinyecm64"))
objects = []
for src, flags in srcs:
    obj = out/(src.stem + ".o")
    subprocess.run(["clang", "-O3", *flags, "-c", src, "-o", obj], check=True)
    objects.append(obj)
import os
cmd = ["rustc", "--edition=2021", "-O", here/"worker.rs", "-o", out/"worker"]
for arg in [*objects, a4, gmp/"lib/libgmp.dylib", "-Wl,-rpath,"+str(a4.parent), "-lm"]:
    cmd.extend(["-C", "link-arg="+str(arg)])
subprocess.run(cmd, env={**os.environ, "VO_FIXTURE_TABLE":str(out/"fixtures.rs")}, check=True)
print(json.dumps({"inputs":sha(manifest), "worker_rs":sha(here/"worker.rs"), "worker_sha256":sha(out/"worker"),
    "clang":subprocess.check_output(["clang","--version"],text=True).splitlines()[0],
    "rustc":subprocess.check_output(["rustc","--version"],text=True).strip(),
    "source":pins["vo_sources_sha256"]["vo_siqs208.c"],"msiqs_revision":rev,"msiqs_cflags":ms_flags[:3],"vo_cflags":["-O3","-DNDEBUG"],"a4":sha(a4)},indent=2))
