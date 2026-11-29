"""Check each early answer and summarize the registered complete services."""
import csv
import sys
from collections import defaultdict
from math import isqrt
from statistics import fmean, median

manifest, timings = sys.argv[1:3]
extended = sys.argv[3:]==["--extended"]

def read_tsv(path):
    with open(path) as f:
        return list(csv.DictReader((s for s in f if not s.startswith("#")), delimiter="\t"))

def med_ns(text):
    t=list(map(int,text.split(",")))
    assert len(t)==4 and min(t)>0
    return median(t)

methods=["classical","stock","FLINT","PARI","wheel","stride_mask","crt4","bsgs_plain","bsgs_filtered"]
if extended:
    methods=["classical","stock","FLINT","PARI","short_mask","bsgs_plain","bsgs_filtered","crt4","crt5",
             "short_bsgs_filtered","short_crt4","short_crt5"]
inputs={(r["seed"],r["id"]):r for r in read_tsv(manifest)}
groups=defaultdict(list)
seen={}
for r in read_tsv(timings):
    ident=(r["seed"],r["id"])
    m=int(r["method"])
    assert (ident,m) not in seen and 0<=m<(12 if extended else 19)
    seen[ident,m]=r
    ref=inputs[ident]
    assert all(r[k]==ref[k] for k in ("bits","n_hex","panel"))
    n,p,q=(int(ref[k],16) for k in ("n_hex","p_hex","q_hex"))
    a0=1+isqrt(4*n-1)
    offset=p+q-a0
    assert p*q==n and offset==int(ref["target_offset"])
    d=int(r["divisor_hex"],16)
    family=m if m<4 else (m-4)%5+4
    cap=0 if m<4 else 1<<(16+4*((m-4)//5))
    if extended:
        family=m
        cap=0 if m<4 else (1<<16 if m==4 else 1<<24)
        assert int(r["second"])==(m>=9 and offset>=1<<16)
    assert bool(d)==(offset<cap)
    assert (not d or d in (p,q)) and int(r["offset"])==(offset if d else 2**32-1)
    assert int(r["hit_k"])==bool(d)
    baby,giant,col,test=0,0,0,0
    has_bsgs=(family in (5,6) or (family==9 and int(r["second"]))) if extended else family>=7
    if has_bsgs:
        base_stats=seen[ident,4] if extended and family==9 else {}
        stride=int(r["blocks"])-int(base_stats.get("blocks",0))
        baby,giant,col,test=map(int,(r["left"],r["right"],r["survivors"],r["roots"]))
        col-=int(base_stats.get("survivors",0))
        test-=int(base_stats.get("roots",0))
        # Independent set constructed from x, y ranges via x*y = n mod W.
        if (family in (6,9)) if extended else (family==8):
            w=1440
            admissible={ (x+(n*pow(x,-1,w))%w)%w for x in range(w) if x%2 and x%3 and x%5 }
            den=len(admissible)
            assert stride==w*max(1,int((cap/(w*den))**.5+.5))
            assert baby==den*(stride//w) and stride<=cap
        else:
            assert stride==baby==isqrt(cap)
        assert giant==(offset//stride+1 if d else (cap+stride-1)//stride)
        assert col>=test>=bool(d)
    row=(bool(d),med_ns(r["wall_ns"]),med_ns(r["cpu_ns"]),baby,giant,col,test)
    for seed in ("both",r["seed"]):
        groups[seed,r["panel"],cap,methods[family]].append(row)
assert len(seen)==(12 if extended else 19)*len(inputs)
assert len(inputs)==198
if extended:
    for ident in inputs:
        short=seen[ident,4]
        for m in (9,10,11):
            r=seen[ident,m]
            pure=seen[ident,m-3]
            second=int(r["second"])
            for col in ("survivors","roots","blocks","span"):
                assert int(r[col])==int(short[col])+second*int(pure[col])
            for col in ("left","right"):
                assert int(r[col])==second*int(pure[col])
print("seed","panel","cap","method","inputs","hits","mean_median_wall_us","mean_median_cpu_us","mean_babies","mean_giants","collisions","square_tests",sep="\t")
for (seed,panel,cap,name),values in sorted(groups.items()):
    hits,wall,cpu,babies,giants,cols,tests=zip(*values)
    print(seed,panel,cap,name,len(values),sum(hits),f"{fmean(wall)/1000:.5f}",f"{fmean(cpu)/1000:.5f}",f"{fmean(babies):.3f}",f"{fmean(giants):.3f}",sum(cols),sum(tests),sep="\t")
