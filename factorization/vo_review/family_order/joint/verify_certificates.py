"""Check saved winning certificates using only archive coordinates and norm products."""
import csv
import gzip
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
WIDE = HERE.parents[1]/"wide_residual"
sys.path.insert(0,str(HERE.parent/"support"))
from supports import pair_from_rows, stock_trace, table


def check(idx):
    meta,counts,polys,stored = stock_trace(idx)
    with gzip.open(HERE/f"witness-{idx}.json.gz","rt") as f:
        result = json.load(f)
    endpoint,w = result["endpoint"],result["square"]
    order = list(map(int,endpoint["order"].split(",")))
    start = min(order)*256
    rank = {f:j for j,f in enumerate(order)}
    coords = set(map(tuple,w["coordinates"]))
    assert len(coords) == len(w["coordinates"])
    needed = coords.copy()
    for row in table(WIDE/f"trace/rows-{idx}.tsv.gz"):
        ordinal=int(row["ordinal"])
        if row["candidates"] != "-":
            needed.difference_update((ordinal,int(p)) for p in row["candidates"].split(","))
    assert not needed
    def when(coord):
        ordinal,pos = coord
        fam,sibling = polys[ordinal][:2]
        if fam < min(order):
            return ordinal+1,pos
        return start+256*rank[fam]+sibling+1,pos
    last = max(coords,key=when)
    assert when(last) == (endpoint["first_polys"],endpoint["pos"])
    assert last == (endpoint["original_ordinal"],endpoint["pos"])
    n=int(meta["n"])
    g,h=pair_from_rows(coords,polys,n,int(meta["k"]),int(meta["m"]))
    assert (g,h) == (w["minus_gcd"],w["plus_gcd"]) and g*h==n and min(g,h)>1
    rows = list(table(HERE/f"orders-{idx}.tsv"))
    assert len(rows)==24 and len({r["order"] for r in rows})==24
    assert endpoint["first_polys"] == min(int(r["first_polys"]) for r in rows)


if __name__=="__main__":
    for idx in range(8):
        check(idx)
    print("All eight best-order square certificates verified from the original selected positions.")
