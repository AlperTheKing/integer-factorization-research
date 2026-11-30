"""Check the maximal exponent directly on N, using only N to compute the images."""
import argparse
from collections import Counter
import csv
from math import gcd, lcm
from pathlib import Path

HERE = Path(__file__).resolve().parent


def verify(panel, scan, direct):
    with panel.open() as f:
        inputs = {r["n_hex"]:r for r in csv.DictReader(f, delimiter="\t")}
    with scan.open() as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    bounds = (3, 13, 64, 256, 1024)
    assert len(rows) == len(inputs)*len(bounds)*2
    small = [0]*16385
    for p in range(2, len(small)):
        if not small[p]:
            for m in range(p, len(small), p):
                if not small[m]:
                    small[m]=p
    exponent = lcm(*range(1,1025,2))
    assert exponent%2 and all(exponent%lcm(*range(1,b+1,2))==0 for b in bounds)
    lookup = {(r["n_hex"],int(r["bound"]),r["labels"]):r for r in rows}
    assert len(lookup)==len(rows)
    for n_hex, data in inputs.items():
        n = int(n_hex,16)
        assert n == int(data["p_hex"],16)*int(data["q_hex"],16)
        for b in bounds:
            exp = lcm(*range(1,b+1,2))
            for kind in ("prime","all"):
                r = lookup[n_hex,b,kind]
                for key in ("p","q"):
                    assert int(r["kernel_"+key])==gcd(exp,int(data[key+"_hex"],16)-1)
        if not direct:
            continue
        h=[0,1]
        for a in range(2,len(small)):
            p = small[a]
            value = pow(a,exponent,n) if a==p else h[p]*h[a//p]%n
            h.append(value)
        for kind in ("all","prime"):
            images=[1,n-1]+[h[a] for a in range(2,len(h)) if kind=="all" or a==small[a]]
            counts=Counter(images)
            r=lookup[n_hex,1024,kind]
            assert sum(k*(k-1)//2 for k in counts.values())==int(r["full_pairs"])
            assert counts[1]-1==int(r["neutral"])
    full_exp = lcm(*range(1,1025))
    stage_one = {n for n in inputs if any(1 < gcd(pow(a,full_exp,int(n,16))-1,int(n,16)) < int(n,16)
                                            for a in (2,3,5,7,11))}
    one_sided = {n for n in inputs if int(lookup[n,1024,"all"]["proper_pairs"])>0}
    assert len(stage_one)==1 and len(one_sided-stage_one)==47
    for b in bounds:
        for kind in ("prime","all"):
            selected=[r for r in rows if int(r["bound"])==b and r["labels"]==kind]
            cnt=lambda col:sum(int(r[col])>0 for r in selected)
            print(b,kind,len(selected),cnt("full_pairs"),cnt("proper_pairs"),sep="\t")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--direct",action="store_true",help="compute all maximal-exponent images modulo each product directly")
    args=parser.parse_args()
    verify(HERE.parent.parent/"reference104/matched_new-inputs.tsv", HERE/"spectrum.tsv", args.direct)
