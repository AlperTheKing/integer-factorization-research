"""Certify two-worker cuts on the eight existing 200-bit stock relation archives."""
import argparse
import csv
from math import sqrt
from pathlib import Path
import random
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"support"))
from supports import bits, combinations, read_basis, table, WIDE

DEN = 8


def load_labels(idx):
    lengths, labels = [], {}
    for r in table(WIDE / f"trace/rows-{idx}.tsv.gz"):
        ordinal,family,sibling = (int(r[k]) for k in ("ordinal","family","sibling"))
        if family == len(lengths):
            lengths.append(0)
        assert sibling == lengths[family]
        lengths[family] += 1
        for item in r["stored"].split(","):
            if item != "-":
                pos,ell,second = map(int,item.split(":"))
                assert second==1
                labels[ordinal,pos] = family,ell
    return lengths,labels


def degree_weights(lengths):
    # Bit t of ways[k] represents attainable total polynomial weight t at cardinality k.
    ways=[1]+[0]*len(lengths)
    for i,w in enumerate(lengths):
        for k in range(i,-1,-1):
            ways[k+1] |= ways[k]<<w
    return ways


def cardinalities(lengths):
    total=sum(lengths)
    low,high=(45*total+99)//100,55*total//100
    ways=degree_weights(lengths)
    interval=((1 << (high-low+1))-1) << low
    ks=[k for k,sums in enumerate(ways) if sums & interval]
    assert ks==[len(lengths)-k for k in reversed(ks)]
    return low,high,ks


def graph(coords, labels, m):
    by_label={}
    for coord in coords:
        family,ell=labels[coord]
        if ell>1:
            by_label[ell]=by_label.get(ell,0) ^ (1 << family)
    hyperedges = [v for ell,v in sorted(by_label.items()) if v]
    assert all(v.bit_count()%2 == 0 for v in hyperedges)
    incident=[0]*m
    lap=[[0]*m for _ in range(m)]
    edges=0
    for i,v in enumerate(hyperedges):
        fams=list(bits(v))
        for f in fams:
            incident[f] |= 1 << i
        if len(fams)==2:
            a,b=fams
            lap[a][b]-=1
            lap[b][a]-=1
            lap[a][a]+=1
            lap[b][b]+=1
            edges+=1
    assert all(sum(row)==0 for row in lap)
    return lap,incident,hyperedges,edges


def spectral_component(lap,lengths,low,high,ks):
    # A short terminal family can be isolated in the two-family-edge subgraph.
    todo=set(range(len(lap)))
    components=[]
    while todo:
        root=min(todo)
        todo.remove(root)
        seen=[root]
        for vertex in seen:
            more=[v for v in sorted(todo) if lap[vertex][v]]
            todo.difference_update(more)
            seen.extend(more)
        components.append(sorted(seen))
    vertices=max(components,key=len)
    if len(vertices)==len(lap):
        return lap,vertices,ks
    inside=set(vertices)
    outside_weights=1
    for v,w in enumerate(lengths):
        if v not in inside:
            outside_weights |= outside_weights << w
    allowed=0
    for w in bits(outside_weights):
        a,b=max(0,low-w),high-w
        if a<=b:
            allowed |= ((1 << (b-a+1))-1) << a
    ways=degree_weights([lengths[i] for i in vertices])
    valid=[k for k,w in enumerate(ways) if w & allowed]
    assert valid and valid==[len(vertices)-k for k in reversed(valid)]
    minor=[[lap[i][j] for j in vertices] for i in vertices]
    assert all(sum(row)==0 for row in minor)
    return minor,vertices,valid


def positive_float(lap,j):
    # Float Cholesky is used only to choose a trial integer. Exact minors certify it.
    m=len(lap)
    rows=[]
    for i in range(m):
        row=[]
        for k in range(i):
            previous=rows[k]
            value=DEN*(lap[i][k]+1)-sum(a*b for a,b in zip(row,previous))
            row.append(value/previous[-1])
        pivot=DEN*(lap[i][i]+1)-j-sum(a*a for a in row)
        if pivot <= 1e-6:
            return False
        row.append(sqrt(pivot))
        rows.append(row)
    return True


def trial(lap):
    lo,hi=-1,DEN*len(lap)
    while hi-lo>1:
        mid=(hi+lo)//2
        if positive_float(lap,mid):
            lo=mid
        else:
            hi=mid
    return lo


def positive_exact(lap,j):
    # Symmetric Bareiss elimination: pivot k is the next unscaled leading principal minor.
    m=len(lap)
    a=[[DEN*(lap[i][c]+1)-(j if i==c else 0) for c in range(m)] for i in range(m)]
    old=1
    for k in range(m):
        next_pivot=a[k][k]
        if next_pivot<=0:
            return 0
        krow=a[k]
        for i in range(k+1,m):
            row=a[i]
            left=krow[i]
            for col in range(i,m):
                # Fraction-free elimination divides exactly by the previous minor.
                row[col],remainder=divmod(next_pivot*row[col] - left*krow[col],old)
                assert remainder == 0
        old=next_pivot
    return old


def cost(part, incident):
    mask=0
    for f in bits(part):
        mask ^= incident[f]
    return mask


def weight(part,lengths):
    return sum(lengths[f] for f in bits(part))


def partition_bounds(idx,mask,lengths,incident,low,high):
    m=len(lengths)
    rr=sum(1 << f for f in range(0,m,2))
    assert low <= weight(rr,lengths) <= high
    starts=[rr]
    rng=random.Random(0x4C4150 + idx*65536+mask)
    for _ in range(7):
        perm=list(range(m))
        rng.shuffle(perm)
        part=0
        for f in perm:
            proposed=part | (1<<f)
            if 2*weight(proposed,lengths)>sum(lengths):
                break
            part=proposed
        assert low <= weight(part,lengths) <= high
        starts.append(part)
    best=None
    for part in starts:
        parity=cost(part,incident)
        load=weight(part,lengths)
        while True:
            best_val=parity.bit_count()
            move=None
            delta=[(-w if part>>i & 1 else w) for i,w in enumerate(lengths)]
            for i,d in enumerate(delta):
                parity_i=parity^incident[i]
                if low <= load+d <= high:
                    value=parity_i.bit_count()
                    if value<best_val:
                        best_val,move=value,(1<<i,parity_i,load+d)
                for n in range(i):
                    if not low<=load+d+delta[n]<=high:
                        continue
                    p=parity_i^incident[n]
                    value=p.bit_count()
                    if value<best_val:
                        best_val,move=value,((1<<i)|(1<<n),p,load+d+delta[n])
            if move is None:
                break
            toggle,parity,load=move
            part ^= toggle
        assert parity==cost(part,incident) and load==weight(part,lengths) and low<=load<=high
        point=(parity.bit_count(),part)
        if best is None or point<best:
            best=point
    return rr,best[1]


FIELDS=("idx","word","families","total_polys","low_polys","high_polys","feasible_k",
        "exterior_labels_two","exterior_labels_many","spectral_component","component_k",
        "spectral_numerator","spectral_denominator",
        "determinant_hex","cut_lower","round_robin_cost","feasible_cost","worker1_polys",
        "worker1_families","worker1_family_mask","feasible_two","feasible_many")


def solve(verify):
    if verify:
        known={(int(r["idx"]),int(r["word"])):r for r in table(HERE/"cuts.tsv")}
    rows=[]
    for idx in range(8):
        lengths,labels=load_labels(idx)
        low,hi,ks=cardinalities(lengths)
        m=len(lengths)
        for word,coords,productive in combinations(read_basis(idx)):
            if not productive:
                continue
            lap,inc,edges,two=graph(coords,labels,m)
            minor,vertices,subks=spectral_component(lap,lengths,low,hi,ks)
            if verify:
                ref=known[idx,word]
                j=int(ref["spectral_numerator"])
                best=int(ref["worker1_family_mask"],16)
                rr=sum(1 << f for f in range(0,m,2))
                determinant=positive_exact(minor,j)
            else:
                j=trial(minor)
                determinant=positive_exact(minor,j)
                while determinant==0:
                    j-=1
                    determinant=positive_exact(minor,j)
                rr,best=partition_bounds(idx,word,lengths,inc,low,hi)
            assert determinant>0 and j>=0
            # Strict lower bound and an integral edge count permit floor + 1.
            c=len(vertices)
            activity=min(k*(c-k) for k in subks)
            floor=j*activity//(DEN*c)+1 if activity else 0
            two_actual=sum((v&best).bit_count()%2 for v in edges if v.bit_count()==2)
            many_actual=sum((v&best).bit_count()%2 for v in edges if v.bit_count()>2)
            feasible=cost(best,inc).bit_count()
            assert low<=weight(best,lengths)<=hi and best.bit_count() in ks
            assert floor<=two_actual<=feasible and feasible==two_actual+many_actual
            rec=dict(zip(FIELDS,(idx,word,m,sum(lengths),low,hi,",".join(map(str,ks)),two,len(edges)-two,
                               hex(sum(1<<v for v in vertices)),",".join(map(str,subks)),
                               j,DEN,hex(determinant),floor,cost(rr,inc).bit_count(),feasible,
                               weight(best,lengths),best.bit_count(),hex(best),two_actual,many_actual)))
            if verify:
                assert all(str(v)==ref[k] for k,v in rec.items()),(idx,word)
            rows.append(rec)
    assert len(rows)==16
    return rows


def write(name,rows):
    with (HERE/name).open("w") as f:
        out=csv.DictWriter(f,list(rows[0]),delimiter="\t",lineterminator="\n")
        out.writeheader()
        out.writerows(rows)


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--verify",action="store_true",help="check submitted bounds and partitions without searching")
    verify=cli.parse_args().verify
    rows=solve(verify)
    summary=[]
    for idx in range(8):
        group=[r for r in rows if r["idx"]==idx]
        best=min(group,key=lambda r:r["feasible_cost"])
        lb=min(group,key=lambda r:r["cut_lower"])
        summary.append(dict(idx=idx,productive_words=len(group),families=best["families"],
                            lower=lb["cut_lower"],feasible=best["feasible_cost"],
                            round_robin=min(r["round_robin_cost"] for r in group),
                            lower_word=lb["word"],feasible_word=best["word"]))
    if verify:
        assert [dict((k,str(v)) for k,v in r.items()) for r in summary]==list(table(HERE/"summary.tsv"))
    else:
        write("cuts.tsv",rows)
        write("summary.tsv",summary)
    print(summary,flush=True)


if __name__=="__main__":
    main()
