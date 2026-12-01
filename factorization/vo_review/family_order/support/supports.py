"""Exact family/block ordering optima on the eight published stock streams."""
import argparse
import csv
import gzip
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
WIDE = HERE.parents[1] / "wide_residual"
sys.path.insert(0, str(WIDE))
from prefix import core, evaluate_witness, load, powers, table
from verify import product_tree
from math import gcd, isqrt

WIDTHS = (1, 2, 4, 8, 16, 32, 64, 128, 256)
FIELDS = ("idx", "block_width", "mode", "total_polys", "opt_polys", "saved",
          "basis_dimension", "productive_words", "winner_mask", "tied_winners",
          "winner_required_blocks", "winner_required_polys")


def bits(mask):
    while mask:
        low = mask & -mask
        yield low.bit_length()-1
        mask ^= low


def rank_row(idx):
    return next(r for r in table(WIDE/f"prefix_results/rank-{idx}.tsv") if r["policy"] == "stock")


def generate(idx):
    meta, base, rows = load(idx)
    count, active = core(rows, "stock", int(meta["l1"]))
    ref = rank_row(idx)
    assert count == int(ref["admitted"]) and len(active) == int(ref["retained"])
    exterior = {p:len(base)+i for i,p in enumerate(sorted({p for _,ps in active for p in ps}))}
    pivots, kernel = {}, []
    for i,(row, labels) in enumerate(active):
        parity = row.neg
        for p,e in powers(row.base):
            if e & 1:
                parity |= 1 << base[p]
        for p in labels:
            parity |= 1 << exterior[p]
        provenance = 1 << i
        while parity:
            column = parity.bit_length()-1
            if column not in pivots:
                pivots[column] = parity,provenance
                break
            other,word = pivots[column]
            parity ^= other
            provenance ^= word
        else:
            witness = evaluate_witness(provenance,active,int(meta["n"]))
            kernel.append({"productive":witness is not None,
                           "coords":[active[j][0].coord for j in bits(provenance)]})
    assert len(kernel) == int(ref["nullity"]) == len(active)-len(pivots)
    assert kernel and any(r["productive"] for r in kernel)
    with (HERE/f"basis-{idx}.json.gz").open("wb") as f:
        with gzip.GzipFile(filename="",mode="wb",fileobj=f,mtime=0) as out:
            out.write(json.dumps(kernel,separators=(",",":")).encode())


def stock_trace(idx):
    meta = next(r for r in table(WIDE/"trace/meta.tsv") if int(r["idx"]) == idx)
    families, polys, valid = {}, [], set()
    for row in table(WIDE/f"trace/rows-{idx}.tsv.gz"):
        ordinal, f, s = (int(row[k]) for k in ("ordinal","family","sibling"))
        assert ordinal == len(polys) and s == families.get(f,0)
        families[f] = s+1
        polys.append((f,s,int(row["a"]),int(row["b"])))
        for stored in row["stored"].split(","):
            if stored != "-":
                offset, _, spare = map(int, stored.split(":"))
                assert spare == 1
                valid.add((ordinal,offset))
    assert sum(families.values()) == len(polys) == int(meta["polys"])
    assert max(families.values()) == 256
    return meta,families,polys,valid


def pair_from_rows(coords, polys, n, k, mid):
    roots, norms = [], []
    for row,pos in coords:
        _,_,a,b = polys[row]
        u = abs(2*a*(pos-mid)+b)
        roots.append(u)
        norms.append(u*u-k*n)
    target = product_tree(norms)
    y = isqrt(target)
    assert y*y == target
    x = product_tree(roots)%n
    g,h = gcd(x-y,n),gcd(x+y,n)
    assert g*h == n
    return g,h


def costs(coords, polys, families, width):
    required = {}
    indices = {c[0] for c in coords}
    for ordinal in indices:
        f,s,_,_ = polys[ordinal]
        block, pos = divmod(s, width)
        required[f,block] = max(required.get((f,block),0), pos+1)
    sizes = {key:min(width,families[key[0]]-key[1]*width) for key in required}
    assert all(0 < required[key] <= size for key,size in sizes.items())
    complete = sum(sizes.values()) - max(sizes[key]-end for key,end in required.items())
    prefix = sum(required.values())
    assert len(indices) <= prefix <= complete
    return {"contiguous":complete,"prefix":prefix},len(required),len(indices)


def read_basis(idx):
    with gzip.open(HERE/f"basis-{idx}.json.gz","rt") as f:
        return json.load(f)


def combinations(archive):
    kernel = [set(map(tuple,r["coords"])) for r in archive]
    for mask in range(1,1 << len(kernel)):
        coords = set()
        prediction = False
        for j in bits(mask):
            coords.symmetric_difference_update(kernel[j])
            prediction ^= archive[j]["productive"]
        yield mask, coords, prediction


def productive_polynomials(idx):
    """Yield (basis mask, {original polynomial ordinal: last needed physical position})."""
    for mask,coords,productive in combinations(read_basis(idx)):
        if productive:
            last = {}
            for ordinal,pos in coords:
                last[ordinal] = max(last.get(ordinal, -1),pos)
            yield mask,last


def check_case(idx):
    meta,families,polys,valid = stock_trace(idx)
    ref = rank_row(idx)
    archive = read_basis(idx)
    assert len(archive) == int(ref["nullity"])
    kernel = [set(map(tuple,r["coords"])) for r in archive]
    assert all(s <= valid and len(s) == len(r["coords"]) for s,r in zip(kernel,archive))
    pivot_rows = [max(s) for s in kernel]
    assert pivot_rows == sorted(set(pivot_rows))
    params = [int(meta[k]) for k in ("n","k","m")]
    labels = sorted([int(meta["divisor"]),params[0]//int(meta["divisor"])])
    best, ties = {}, {}
    productive = 0
    for mask,coords,prediction in combinations(archive):
        g,h = pair_from_rows(coords,polys,*params)
        assert (min(g,h)>1) == bool(prediction)
        if not prediction:
            continue
        assert sorted([g,h]) == labels
        productive += 1
        for width in WIDTHS:
            outcome,count,npoly = costs(coords,polys,families,width)
            for mode,value in outcome.items():
                key = width,mode
                if key not in best or value < best[key][0]:
                    best[key] = value,mask,count,npoly
                    ties[key] = 1
                elif value == best[key][0]:
                    ties[key] += 1
        assert count == len(families)  # width 256 is a complete family on these fixtures
    assert productive == 1 << (len(kernel)-1)
    results = []
    for (width,mode),(opt,mask,count,npoly) in best.items():
        results.append(dict(zip(FIELDS,(idx,width,mode,len(polys),opt,len(polys)-opt,
                        len(kernel),productive,mask,ties[width,mode],count,npoly))))
    return results


def write(path, fields, rows):
    with path.open("w") as f:
        out = csv.DictWriter(f,fields,delimiter="\t",lineterminator="\n")
        out.writeheader()
        out.writerows(rows)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--generate",action="store_true",help="rebuild basis from the full decompositions")
    args = ap.parse_args()
    if args.generate:
        for idx in range(8):
            generate(idx)
    results = [r for idx in range(8) for r in check_case(idx)]
    write(HERE/"optima.tsv",FIELDS,results)
    summaries = []
    for width in WIDTHS:
        for mode in ("contiguous","prefix"):
            rows = [r for r in results if r["block_width"] == width and r["mode"] == mode]
            assert len(rows) == 8
            total = sum(r["total_polys"] for r in rows)
            opt = sum(r["opt_polys"] for r in rows)
            summaries.append({"block_width":width, "mode":mode,"total_polys":total,
                              "opt_polys":opt,"saved":total-opt,"stock_over_opt":f"{total/opt:.6f}"})
    write(HERE/"summary.tsv",list(summaries[0]),summaries)
    print("Verified eight stock kernels, every dependency and all 144 finite minima.")


if __name__ == "__main__":
    main()
