"""Maximum root-mark overlap under translations and reflections on each sibling edge."""
from collections import Counter
import csv
import gzip
import io
import sys
from run import HERE, compute

def main():
    pilot = sys.argv[1:] == ["--pilot"]
    if not pilot and len(sys.argv) != 1:
        raise SystemExit("expected no option or --pilot")
    raw = compute("pilot" if pilot else "siblings")
    records = list(csv.DictReader(io.StringIO(raw.decode()), delimiter="\t"))
    if pilot:
        assert len(records) == 496
        print(f"first complete family: {len(records)} edges")
        return
    with gzip.open(HERE/"polynomials.tsv.gz", "rt") as f:
        polys = list(csv.DictReader(f, delimiter="\t"))
    sizes = Counter((r["idx"],r["family"]) for r in polys)
    target = {(r["idx"],r["ordinal"]):r for r in polys}
    keys = set()
    for r in records:
        key = (r["idx"],r["family"],int(r["source"]),int(r["target"]))
        if key in keys or key[2] >= key[3]:
            raise ValueError(("duplicate or reversed edge",key))
        keys.add(key)
        a,b = (target[(key[0],str(i))] for i in key[2:])
        if a["family"] != r["family"] or b["family"] != r["family"]:
            raise ValueError(("cross-family edge",key))
        if key[3] == key[2]+1 and r["best_translation"] != b["shared_full"]:
            raise ValueError(("different adjacent overlap",key))
        if max(int(r[k]) for k in ("best_translation","best_reflection")) > min(int(a["all_marks"]),int(b["all_marks"])):
            raise ValueError(("excess credit",key))
    assert len(records) == sum(n*(n-1)//2 for n in sizes.values())
    (HERE/"siblings.tsv.gz").write_bytes(gzip.compress(raw,mtime=0))
    print(f"{len(sizes)} families, {len(records)} undirected edges")

if __name__ == "__main__":
    main()
