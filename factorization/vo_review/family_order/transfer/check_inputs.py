"""Check the 48 prime labels against earlier published input/panel files."""
import csv
import ctypes
import gzip
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

from fixtures import HERE
from panel import lib, word

# Later, separately published panels can include the same inputs to reproduce this result.
# Compare with the tree from before this study and with the immediately preceding 12-input panel.
PRIOR = "e9e91839f9aecc349ba131092bceae54abb14eda"


def main():
    project = Path(sys.argv[1]).resolve()
    listing = subprocess.check_output(["git","-C",project,"ls-tree","-r","--name-only",PRIOR,"factorization"],text=True)
    files = [p for p in listing.splitlines() if re.search(r"(?:panel|inputs).*\.tsv(?:\.gz)?$",Path(p).name)]
    with (HERE/"inputs.tsv").open() as f:
        rows = list(csv.DictReader(f,delimiter="\t"))
    pairs = [(int(r["p_hex"],16),int(r["q_hex"],16)) for r in rows]
    numbers = {p for pair in pairs for p in pair}
    assert len(numbers) == 48 and len(rows) == 24
    wordbuf = word()
    try:
        for p in sorted(numbers):
            assert lib.fmpz_set_str(ctypes.byref(wordbuf),str(p).encode(),10)==0
            assert lib.fmpz_is_prime(ctypes.byref(wordbuf))==1
    finally:
        lib.fmpz_clear(ctypes.byref(wordbuf))
    for (p,q),r in zip(pairs,rows):
        bits = int(r["bits"])
        assert p<q and p.bit_length()==q.bit_length()==bits//2
        assert (p*q).bit_length()==bits and p*q==int(r["n_hex"],16)
    def read_labels(blob):
        rd = csv.DictReader(blob.decode().splitlines(),delimiter="\t")
        names = rd.fieldnames or []
        keys = ("p_hex","q_hex") if all(k in names for k in ("p_hex","q_hex")) else ("p","q")
        if any(k not in names for k in keys):
            return set()
        base = 16 if keys[0]=="p_hex" else 10
        out = set()
        for r in rd:
            for key in keys:
                s = r[key] or ""
                try: z=int(s,base)
                except ValueError: continue
                if z>1: out.add(z)
        return out
    prior = set()
    used_files = []
    for name in files:
        b = subprocess.check_output(["git","-C",project,"show",PRIOR+":"+name])
        labels = read_labels(gzip.decompress(b) if name.endswith(".gz") else b)
        if labels:
            used_files.append(name)
            prior.update(labels)
    bench = HERE.parent/"bench/inputs.tsv"
    prior.update(read_labels(bench.read_bytes()))
    assert numbers.isdisjoint(prior)
    out = dict(manifest_sha256=hashlib.sha256((HERE/"inputs.tsv").read_bytes()).hexdigest(),
               proved_labels=len(numbers),prior_commit=PRIOR,indexed_prior_files=len(files),
               prior_files_with_pq=len(used_files),preceding_panel_sha256=hashlib.sha256(bench.read_bytes()).hexdigest(),
               distinct_previous_numeric_labels=len(prior),shared_labels=0)
    print(json.dumps(out,indent=2))


if __name__ == "__main__":
    main()
