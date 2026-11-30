"""Replay fixed worker allocations to simultaneous, disjoint polynomial families."""
import argparse
import csv
from collections import Counter
from functools import lru_cache
from itertools import chain, groupby, product, zip_longest
from operator import itemgetter
from pathlib import Path
import sys

from budget import archive
from budget_verify import insert
from frontier import direct_productive, encode, read_trace, rows_of, square_witness

HERE = Path(__file__).resolve().parent


def first_solo(family):
    pivots = {}
    for i, poly in enumerate(family, 1):
        if absorb(pivots, poly.rows):
            return i
    return None


def absorb(pivots, rows):
    for row in rows:
        x = row.vector
        while x > 1:
            k = x.bit_length()-1
            prev = pivots.get(k)
            if prev is None:
                pivots[k] = x
                break
            x ^= prev
        if x == 1:
            return True
    return False


def allocations(workers):
    return [a for a in product(range(workers+1), repeat=4) if sum(a) == workers]


def span(families, widths, allocation, check=False):
    events = []
    for i,(family,w,h) in enumerate(zip(families,widths,allocation)):
        if not h:
            continue
        for j,poly in enumerate(family):
            events.append(((j//h+1)*w, i, j+1, poly))
    pivots = {}
    prefix = [0]*4
    for t,batch in groupby(sorted(events,key=itemgetter(0)),key=itemgetter(0)):
        old = prefix.copy()
        won = False
        for _,i,j,poly in batch:
            prefix[i] = j
            if not won:
                won = absorb(pivots, poly.rows)
        if won:
            if check:
                assert not direct_productive(chain.from_iterable(rows_of(f,k) for f,k in zip(families,old)))
                assert direct_productive(chain.from_iterable(rows_of(f,k) for f,k in zip(families,prefix)))
            return t, tuple(prefix)
    return None, None


def separate_span(widths, earliest, allocation):
    available = [((j+h-1)//h)*w for w,j,h in zip(widths,earliest,allocation) if h and j is not None]
    return min(available,default=None)


def duplicates(families, lengths, n):
    keys = Counter()
    seen = set()
    cross = set()
    for family,k in zip(families,lengths):
        local = Counter((min(row.y % n, -row.y % n),row.rhs) for row in rows_of(family,k))
        keys.update(local)
        cross.update(seen.intersection(local))
        seen.update(local)
    return sum(keys.values()), sum(x-1 for x in keys.values()), len(cross)


def fits(prefix, widths, workers, deadline):
    """Exact packing of whole polynomial jobs onto identical worker lanes."""
    sizes = sorted((w for k,w in zip(prefix,widths) for _ in range(k)),reverse=True)
    if not sizes:
        return True
    last = next(i for i,w in enumerate(sizes) if w == sizes[-1])
    @lru_cache(None)
    def place(j, remaining):
        if j == last:
            return sum(r//sizes[-1] for r in remaining) >= len(sizes)-j
        width = sizes[j]
        for i,r in enumerate(remaining):
            if r < width or (i and r == remaining[i-1]):
                continue
            slots = list(remaining)
            slots[i] -= width
            if place(j+1, tuple(sorted(slots))):
                return True
        return False
    return place(0,(deadline,)*workers)


def feasible_prefix(families, widths, workers, deadline, exact):
    """Find any productive prefix under the deadline or prove none exists."""
    caps = tuple(min(len(f), workers*(deadline//w)) for f,w in zip(families,widths))
    limit = workers*deadline
    bases = []
    for family,cap in zip(families,caps):
        table = [{}]
        for poly in family[:cap]:
            next_basis = table[-1].copy()
            for row in poly.rows:
                insert(next_basis,row.vector)
            table.append(next_basis)
        bases.append(table)
    def productive(hi):
        items = sorted((t[h] for t,h in zip(bases,hi)),key=len,reverse=True)
        if any(0 in m for m in items):
            return True
        merged = items[0].copy()
        for item in items[1:]:
            for v in item.values():
                insert(merged,v)
                if 0 in merged:
                    return True
        return False
    stack = [((0,0,0,0),caps)]
    tested = 0
    while stack:
        lo,hi = stack.pop()
        spare = limit - sum(k*w for k,w in zip(lo,widths))
        if spare < 0:
            continue
        hi = tuple(min(u,l+spare//w) for l,u,w in zip(lo,hi,widths))
        tested += 1
        if not productive(hi):
            continue
        if sum(k*w for k,w in zip(hi,widths)) <= limit:
            if not exact or fits(hi,widths,workers,deadline):
                return hi,tested
            if lo == hi or not fits(lo,widths,workers,deadline):
                continue
        d = max(range(4),key=lambda i:widths[i]*(hi[i]-lo[i]))
        mid = (lo[d]+hi[d])//2
        assert mid < hi[d]
        stack.append((lo,hi[:d]+(mid,)+hi[d+1:]))
        stack.append((lo[:d]+(mid+1,)+lo[d+1:],hi))
    return None,tested


def process(seed, directory, archival, labels, lower):
    old = archive(archival)
    streams = [read_trace(directory/f"{seed}-r{i}.txt") for i in range(1,5)]
    for bundle in zip_longest(*streams):
        assert None not in bundle and len({b[0] for b in bundle}) == 1
        (_,idx,bits,hx) = bundle[0][0]
        n,p,q = int(hx,16), *labels[hx]
        raw = [r[1] for r in bundle]
        assert old[hx][:len(raw[0])] == raw[0]
        raw[0] = old[hx]
        families = encode(n,p,q,raw)
        widths = [family[0].length for family in families]
        assert all(all(poly.length == w for poly in family) for w,family in zip(widths,families))
        earliest = [first_solo(f) for f in families]
        single_costs = [j*w for j,w in zip(earliest,widths) if j is not None]
        assert min(single_costs) == lower[hx]
        for total in [2,4]:
            uniform = (1,1,0,0) if total == 2 else (1,1,1,1)
            fixed = (total,0,0,0)
            scores = []
            for assignment in allocations(total):
                merged,lengths = span(families,widths,assignment)
                separate = separate_span(widths,earliest,assignment)
                if separate is not None:
                    assert merged is not None and merged <= separate
                if merged is not None:
                    assert merged*total >= lower[hx]
                    scores.append((merged,sum(int(x>0) for x in assignment),assignment,lengths))
            best,_,best_layout,_ = min(scores)
            homogeneous = min(t for t,k,_,_ in scores if k == 1)
            assert best <= homogeneous
            result = dict(seed=seed,id=idx,bits=bits,n_hex=hx,workers=total,
                          min_serial=lower[hx],rank1_span=separate_span(widths,earliest,fixed),
                          best_single_family=homogeneous,mixed_separate=separate_span(widths,earliest,uniform),
                          mixed_shared=0,best_shared=best,best_layout=','.join(map(str,best_layout)),
                          equal_layout_rows=0,duplicate_rows=0,cross_duplicate_keys=0)
            for layout in dict.fromkeys((uniform,best_layout)):
                t,lengths = span(families,widths,layout,check=True)
                assert t is not None
                factor,_ = square_witness(n,families,lengths)
                assert factor in (p,q)
                if layout == uniform:
                    result["mixed_shared"] = t
                    rows,dup,cross = duplicates(families,lengths,n)
                    result.update(equal_layout_rows=rows,duplicate_rows=dup,cross_duplicate_keys=cross)
            candidate,boxes = feasible_prefix(families,widths,total,homogeneous-1,False)
            exact_boxes = 0
            final = homogeneous
            exact_prefix = None
            if candidate:
                cheaper,visited = feasible_prefix(families,widths,total,homogeneous-1,True)
                exact_boxes += visited
                if cheaper:
                    low,final = (lower[hx]+total-1)//total, homogeneous-1
                    exact_prefix = cheaper
                    while low < final:
                        mid = (low+final)//2
                        cheaper,visited = feasible_prefix(families,widths,total,mid,True)
                        exact_boxes += visited
                        if cheaper:
                            final,exact_prefix = mid,cheaper
                        else:
                            low = mid+1
                    assert fits(exact_prefix,widths,total,final)
                    factor,_ = square_witness(n,families,exact_prefix)
                    assert factor in (p,q)
            result.update(relaxed_strict_prefix=",".join(map(str,candidate)) if candidate else "-",
                          relaxation_boxes=boxes, packing_boxes=exact_boxes, dynamic_span=final,
                          dynamic_strict_prefix=",".join(map(str,exact_prefix)) if exact_prefix else "-")
            yield result


def table(path):
    with path.open() as f:
        return list(csv.DictReader(f,delimiter='\t'))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("traces",type=Path)
    ap.add_argument("archive",type=Path)
    ap.add_argument("seed",type=int,choices=[105211,105223])
    args = ap.parse_args()
    suffix = "primary" if args.seed == 105211 else "replication"
    labels = {r["n_hex"]:(int(r["p_hex"],16),int(r["q_hex"],16))
              for r in table(HERE.parent/"results/adic104-bench-inputs.tsv")}
    lower = {r["n_hex"]:int(r["minimum_positions"]) for r in table(HERE/f"budget_exact_{suffix}.tsv")}
    writer = None
    for row in process(args.seed,args.traces,args.archive,labels,lower):
        if writer is None:
            writer = csv.DictWriter(sys.stdout,fieldnames=row,delimiter="\t",lineterminator="\n")
            writer.writeheader()
        writer.writerow(row)
        sys.stdout.flush()


if __name__ == "__main__":
    main()
