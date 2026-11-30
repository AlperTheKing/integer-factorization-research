"""Find and independently reconstruct the first useful parity dependency on a recorded stream."""
from collections import Counter, defaultdict, deque
import csv
import gzip
from itertools import groupby
from math import gcd
from theory_capture import BLOCK, HERE, read
from theory_prefix import table

MODES = ("one","one_seen","batch","final_anchor","wave4","all")


def eligible(row, mode, first, distance):
    seq,poly,y,a,b,fb,odd,mask = row
    if a == 1:
        return True
    if mode == "one":
        return False
    if a == b or mode == "all":
        return True
    anchor = min(first.get(a,10**15),first.get(b,10**15))
    if mode == "one_seen":
        return anchor < seq
    if mode == "batch":
        return (anchor-1)//BLOCK < (seq-1)//BLOCK
    if mode == "wave4":
        return min(distance.get(a,10**15),distance.get(b,10**15)) < 4
    return a in first or b in first


def peel(rows):
    # When exactly one row has a column, the XOR of its row indices is its sole index.
    count,indices = Counter(), Counter()
    alive = bytearray([1]) * len(rows)
    for i,r in enumerate(rows):
        for c in r[6]:
            count[c] += 1
            indices[c] ^= i
    queue = [c for c in count if count[c] == 1]
    while queue:
        c = queue.pop()
        if count[c] != 1:
            continue
        i = indices[c]
        assert alive[i]
        alive[i] = 0
        for col in rows[i][6]:
            indices[col] ^= i
            count[col] -= 1
            if count[col] == 1:
                queue.append(col)
    return [r for r,keep in zip(rows,alive) if keep]


def check_relation(n, rows):
    x = 1
    totals = Counter()
    for seq,poly,y,a,b,fb,_,_ in rows:
        x = (x*y) % n
        totals.update(fb)
        for p in (a,b):
            if p != 1:
                totals[p] += 1
    assert all(e % 2 == 0 for e in totals.values())
    z = 1
    for p,e in totals.items():
        z = z*pow(p,e//2,n) % n
    assert x*x % n == z*z % n
    assert gcd(x,n) == gcd(z,n) == 1
    return x,z,next((g for g in (gcd(x-z,n),gcd(x+z,n)) if 1<g<n),0)


def search(n, rows, mode, first, distance):
    selected = [r for r in rows if eligible(r,mode,first,distance)]
    core = peel(selected)
    pivots = {}
    dependencies = 0
    for i,row in enumerate(core):
        mask, support = row[7], 1 << i
        while mask:
            pivot = mask.bit_length()-1
            entry = pivots.get(pivot)
            if entry is None:
                pivots[pivot] = (mask,support)
                break
            mask ^= entry[0]
            support ^= entry[1]
        if mask:
            continue
        dependencies += 1
        terms = []
        while support:
            bit = support & -support
            terms.append(core[bit.bit_length()-1])
            support -= bit
        x,z,f = check_relation(n,terms)
        if f:
            return len(selected),len(core),dependencies,row[0],row[1],x,z,f,[r[0] for r in terms]
    return len(selected),len(core),dependencies,0,0,0,0,0,[]


def load_rows(n, source):
    data = []
    small,large = set(),set()
    for r in source:
        if r["native_kept"] != "1":
            continue
        fb = {int(p):int(e) for item in r["factors"].split(",") for p,e in [item.split("^")]}
        a,b,y = int(r["lp1"]),int(r["lp2"]),int(r["y_hex"],16)
        value = a*b
        for p,e in fb.items():
            value = value*pow(p,e,n) % n
        assert value % n == y*y % n and gcd(y,n)==1
        small.update(fb)
        large.update(p for p in (a,b) if p!=1)
        data.append((int(r["seq"]),int(r["poly"]),y,a,b,fb))
    assert not small & large
    columns = {p:i for i,p in enumerate(sorted(small)+sorted(large))}
    rows, first = [],{}
    for r in data:
        seq,poly,y,a,b,fb = r
        if a==1 and b!=1:
            first.setdefault(b,seq)
        odd = [columns[p] for p,e in fb.items() if e % 2]
        if a!=b:
            odd.extend(columns[p] for p in (a,b) if p!=1)
        rows.append((*r,odd,sum(1<<j for j in odd)))
    neighbors = defaultdict(list)
    for _,_,_,a,b,_,_,_ in rows:
        if a != b and a > 1:
            neighbors[a].append(b)
            neighbors[b].append(a)
    distance = dict.fromkeys(first,0)
    queue = deque(first)
    while queue:
        a = queue.popleft()
        if distance[a] >= 3:
            continue
        for b in neighbors[a]:
            if b not in distance:
                distance[b] = distance[a]+1
                queue.append(b)
    return rows,first,distance


def main():
    meta = {r["n_hex"]:r for r in read(HERE/"capture_streams.tsv")}
    records,witnesses = [],[]
    with gzip.open(HERE/"capture_graph.tsv.gz","rt") as stream:
        for h,source in groupby(csv.DictReader(stream,delimiter="\t"),key=lambda r:r["n_hex"]):
            n,m = int(h,16),meta[h]
            rows,first,distance = load_rows(n,source)
            wave_certificate = None
            for mode in MODES:
                selected,core,deps,seq,poly,x,z,f,terms = search(n,rows,mode,first,distance)
                if mode=="wave4":
                    wave_certificate = (seq,poly,deps,x,z,f,terms)
                if mode=="all":
                    # Earliest productive row is invariant under removal of exterior bridges.
                    assert wave_certificate and (seq,poly)==wave_certificate[:2]
                if f:
                    assert n%f==0 and {f,n//f}=={int(m["p_hex"],16),int(m["q_hex"],16)}
                    witnesses.append(dict(n_hex=h,mode=mode,x_hex=f"{x:x}",z_hex=f"{z:x}",
                                         factor_hex=f"{f:x}",sequences=",".join(map(str,terms))))
                assert mode!="all" or f
                release = min(((seq-1)//BLOCK+1)*BLOCK,int(m["eval_rows"])) if mode=="batch" and seq else seq
                records.append(dict(n_hex=h,bits=m["bits"],mode=mode,selected=selected,
                                    core=core,tested_dependencies=deps,useful_row=seq,release_row=release,
                                    poly=poly,witness_rows=len(terms),factor_hex=f"{f:x}" if f else "none"))
    assert len(records)==len(meta)*len(MODES)
    table(HERE/"theory_witness.tsv",records)
    import io
    text = io.StringIO()
    w = csv.DictWriter(text,fieldnames=list(witnesses[0]),delimiter="\t",lineterminator="\n")
    w.writeheader()
    w.writerows(witnesses)
    (HERE/"theory_certificates.tsv.gz").write_bytes(gzip.compress(text.getvalue().encode(),mtime=0))
    print("Proper splits by policy",dict(Counter(r["mode"] for r in records if r["useful_row"])))


if __name__=="__main__":
    main()
