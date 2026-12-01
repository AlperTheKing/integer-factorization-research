"""Reorder four archived families after granting all selected values exact prime parities."""
import argparse
import csv
import gzip
import json
import math
import sys
from itertools import permutations
from pathlib import Path

HERE = Path(__file__).resolve().parent
WIDE = HERE.parents[1]/"wide_residual"
sys.path.insert(0,str(WIDE))
from prefix import core, evaluate_witness, load, powers, table
sys.path.insert(0,str(HERE.parent/"support"))
from supports import pair_from_rows, stock_trace
# supports has already imported the separate wide_residual verifier.
import importlib.util
spec = importlib.util.spec_from_file_location("local_size", HERE.parent/"local"/"verify.py")
local = importlib.util.module_from_spec(spec)
spec.loader.exec_module(local)


def parity_rows(base,active):
    cols = {p:len(base)+i for i,p in enumerate(sorted({p for _,ext in active for p in ext}))}
    result = []
    for row,ext in active:
        mask = row.neg
        for p,e in powers(row.base):
            if e%2:
                mask |= 1 << base[p]
        for p in ext:
            mask |= 1 << cols[p]
        result.append(mask)
    return result


def add_row(mask, index, basis):
    word = 1 << index
    while mask:
        top = mask.bit_length()-1
        previous = basis.get(top)
        if previous is None:
            basis[top] = mask,word
            return 0
        other,source = previous
        mask ^= other
        word ^= source
    return word


def run(idx):
    meta,base,rows = load(idx)
    n,limit = int(meta["n"]),int(meta["l1"])
    count,active = core(rows,"all_square",limit)
    ref = next(r for r in table(WIDE/f"prefix_results/rank-{idx}.tsv") if r["policy"]=="all_square")
    assert count == int(ref["admitted"]) and len(active) == int(ref["retained"])
    _,families,polys,_ = stock_trace(idx)
    width = 256
    quartet = (int(ref["first_polys"])-1)//(4*width)
    family_ids = tuple(range(4*quartet,4*quartet+4))
    assert all(families.get(f)==width for f in family_ids)
    prior = family_ids[0]*width
    # The trace has full, contiguous 256-sibling families through the terminal quartet.
    assert all(polys[o][:2] == divmod(o,width) for o in range(prior+4*width))
    masks = parity_rows(base,active)
    groups = {f:[] for f in family_ids}
    stable = {}
    for i,(row,ext) in enumerate(active):
        ordinal,_ = row.coord
        f = polys[ordinal][0]
        if f < family_ids[0]:
            word = add_row(masks[i],i,stable)
            if word:
                assert evaluate_witness(word,active,n) is None
        elif f in groups:
            groups[f].append(i)
    factors = sorted([int(meta["divisor"]), n//int(meta["divisor"])])
    disc = n*int(meta["k"])
    midsize = int(meta["m"])
    base_primes = sorted(p for p in base if p>1)
    scores = {}
    for f in family_ids:
        a = polys[width*f][2]
        dividing = local.factors_of_a(a,base_primes)
        scores[f] = local.centred_log(a,disc,midsize) + sum(math.log(p)/(p-1) for p in dividing)
    predicted = tuple(sorted(family_ids,key=lambda f:(scores[f],f)))
    def evaluate(order):
        basis = stable.copy()
        for step,f in enumerate(order):
            for i in groups[f]:
                word = add_row(masks[i],i,basis)
                if not word:
                    continue
                result = evaluate_witness(word,active,n)
                if result:
                    row = active[i][0]
                    ordinal,pos = row.coord
                    assert row.coord in map(tuple,result["coordinates"])
                    assert sorted((result["minus_gcd"],result["plus_gcd"])) == factors
                    return prior+width*step+polys[ordinal][1]+1,pos,ordinal,result
        raise ValueError("a fully captured terminal quartet lost its productive square")
    outcomes = []
    chosen = {}
    for order in permutations(family_ids):
        count,pos,ordinal,witness = evaluate(order)
        rec = {"idx":idx,"quartet":quartet,"order":",".join(map(str,order)),
               "first_polys":count,"original_ordinal":ordinal,"pos":pos,
               "natural":int(order==family_ids),"scored":int(order==predicted)}
        outcomes.append(rec)
        # Use number of polynomials, then within-polynomial position to identify the first row.
        key = (count,pos,order)
        if not chosen or key < chosen["key"]:
            chosen = {"key":key,"witness":witness,"row":rec}
    ordinary = next(r for r in outcomes if r["natural"])
    assert (ordinary["first_polys"],ordinary["pos"]) == (int(ref["first_polys"]),int(ref["pos"]))
    winning = chosen["row"]
    w = chosen["witness"]
    g,h = pair_from_rows(w["coordinates"],polys,n,int(meta["k"]),midsize)
    assert (g,h) == (w["minus_gcd"],w["plus_gcd"])
    witness_path = HERE/f"witness-{idx}.json.gz"
    with witness_path.open("wb") as dst:
        with gzip.GzipFile(filename="",fileobj=dst,mode="wb",mtime=0) as z:
            z.write(json.dumps({"endpoint":winning,"square":w},separators=(",",":")).encode())
    nums = [r["first_polys"] for r in outcomes]
    summary = {"idx":idx,"quartet":quartet,"stock":int(meta["polys"]),
               "natural":ordinary["first_polys"],"best":min(nums),"worst":max(nums),
               "scored":next(r["first_polys"] for r in outcomes if r["scored"]),
               "n_best":sum(t==min(nums) for t in nums),
               "best_order":winning["order"],"scored_order":",".join(map(str,predicted))}
    return outcomes,summary


def write(name,rows):
    with (HERE/name).open("w") as f:
        w = csv.DictWriter(f,list(rows[0]),delimiter="\t",lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("indices",nargs="*",type=int,choices=range(8))
    args=ap.parse_args()
    for idx in args.indices or range(8):
        records,summary = run(idx)
        write(f"orders-{idx}.tsv",records)
        write(f"result-{idx}.tsv",[summary])
        print(summary,flush=True)


if __name__=="__main__":
    main()
