"""Check complete-service timing rows and summarize paired measurements by class and width."""
import argparse
from collections import Counter
from pathlib import Path
from statistics import mean,median
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from cfrac104.bench_report import records,ratio_interval

NAMES=("classical-MPQS","stock-MPQS","FLINT","PARI","YAFU-Fermat","Hart-480",
       "short-scalar","long-scalar","long-wheel","long-mask","long-stride",
       "portfolio-scalar","portfolio-wheel","portfolio-mask","portfolio-stride")
PORT=(1,2,3,5,6,7,10,12,14,15,20,21,24,28,30,35)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("inputs",type=Path); ap.add_argument("timing",type=Path)
    args=ap.parse_args()
    cases={int(r["n_hex"],16):r for r in records(args.inputs)}
    panels=("ordinary","close","rational")
    seeds=(104911,104917)
    assert len(cases)==396
    assert Counter((int(v["seed"]),v["panel"],int(v["bits"])) for v in cases.values())=={
        (seed,p,b):2 for seed in seeds for p in panels for b in range(72,105)}
    data={}
    for r in records(args.timing):
        n,m=int(r["n_hex"],16),int(r["method"])
        lbl=cases[n]
        p,q=(int(lbl[k],16) for k in ("p_hex","q_hex"))
        d=int(r["divisor_hex"],16); k=int(r["hit_k"]); offset=int(r["offset"])
        assert all(lbl[key]==r[key] for key in ("seed","id","bits","panel"))
        assert p*q==n and p<q and n.bit_length()==int(r["bits"])
        assert 0<=m<len(NAMES) and (n,m) not in data and d in (0,p,q)
        if m<4: assert not (d or k)
        if m>=4 and d:
            assert (k==1 if m in (4,6,7,8,9,10) else k in PORT if m>=11 else k==480*(1+offset))
            bound=256 if m==6 else 4096 if m==5 or m>=11 else 65536
            assert offset<bound
        if not d: assert k==0 and offset==2**32-1
        samples=[list(map(int,r[field].split(","))) for field in ("wall_ns","cpu_ns")]
        assert all(len(x)==6 and min(x)>0 for x in samples)
        count=[int(r[c]) for c in ("span","survivors","roots","blocks")]
        data[n,m]=(median(samples[0])/1000,median(samples[1])/1000,d,k,offset,*count)
    assert len(data)==396*len(NAMES)
    for n in cases:
        for group in ((4,7,8,9,10),(11,12,13,14)):
            answer={(bool(data[n,m][2]),data[n,m][3],data[n,m][4]) for m in group}
            assert len(answer)==1,(n,group,answer)
    print("# Means of per-input medians in microseconds; paired 95% bootstrap intervals for control/method.")
    print("group","policy","inputs","stage_hits","wall_us","cpu_us","matched_us","control/method",
          "lo95","hi95","span","survivors","roots","blocks",sep="\t")
    groups=[("all",list(cases))]
    for panel in panels:
        ns=[n for n,r in cases.items() if r["panel"]==panel]
        groups.append((panel,ns))
        groups.extend((f"{panel}-{seed}",[n for n in ns if int(cases[n]["seed"])==seed]) for seed in seeds)
        groups.extend((f"{panel}-{lo}-{hi}",[n for n in ns if lo<=int(cases[n]["bits"])<=hi])
                      for lo,hi in ((72,79),(80,87),(88,95),(96,104)))
        if panel!="ordinary":
            groups.extend((f"{panel}-offset-{lo}-{hi}",[n for n in ns if lo<=int(cases[n]["target_offset"])<=hi])
                          for lo,hi in ((0,255),(256,4095),(4096,32767)))
    for label,ns in groups:
        base=[data[n,0][0] for n in ns]
        for m,name in enumerate(NAMES):
            wall=[data[n,m][0] for n in ns]
            lo,hi=ratio_interval(base,wall)
            print(label,name,len(ns),sum(bool(data[n,m][2]) for n in ns),f"{mean(wall):.3f}",
                  f"{mean(data[n,m][1] for n in ns):.3f}",f"{mean(base):.3f}",
                  f"{mean(base)/mean(wall):.4f}",f"{lo:.4f}",f"{hi:.4f}",
                  *(sum(data[n,m][j] for n in ns) for j in range(5,9)),sep="\t")
        for small,wheel,mask,stride in ((7,8,9,10),(11,12,13,14)):
            totals={m:mean(data[n,m][0] for n in ns) for m in (small,wheel,mask,stride)}
            ref=min((small,wheel),key=totals.get)
            cand=min((mask,stride),key=totals.get)
            lo,hi=ratio_interval([data[n,ref][0] for n in ns],[data[n,cand][0] for n in ns])
            print("# paired",label,NAMES[ref],NAMES[cand],f"{totals[ref]/totals[cand]:.4f}",f"{lo:.4f}",f"{hi:.4f}")


if __name__=="__main__":
    main()
