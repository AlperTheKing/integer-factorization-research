"""Paired complete-service times and overlap of ordinary wheel/grid splits."""
from collections import defaultdict
from statistics import mean,median
import sys

from math import gcd
from shift_orders import read,orders,inputs
from shift_reach import exponent


def summary(name):
    rows=read(name)
    data=defaultdict(dict)
    first=rows[0]["method"]
    for r in rows:
        n,seed=int(r["n_hex"],16),r["seed"]
        method=r["method"]
        samples=[list(map(int,r[key].split(","))) for key in ("wall_ns","cpu_ns")]
        assert all(len(x)==4 and min(x)>0 for x in samples)
        for key in (r["panel"],r["panel"]+"-"+seed):
            assert n not in data[key,method]
            data[key,method][n]=(median(samples[0])/1000,median(samples[1])/1000,
                                  bool(int(r["divisor_hex"],16)))
    print("class","method","inputs","stage_hits","mean_median_wall_us","mean_median_cpu_us",
          "direct_mpqs_over_method","extra_hits_over_wheel","wheel_hits_missed",sep="\t")
    for (key,method),obj in data.items():
        ref=data[key,first]
        assert obj.keys()==ref.keys()
        wall=mean(o[0] for o in obj.values())
        hits={n for n,o in obj.items() if o[2]}
        additional,missed="-","-"
        if "-grid-" in method:
            partner=data[key,method.replace("-grid-","-wheel-")]
            comp={n for n,o in partner.items() if o[2]}
            additional,missed=len(hits-comp),len(comp-hits)
        print(key,method,len(obj),len(hits),f"{wall:.3f}",f"{mean(o[1] for o in obj.values()):.3f}",
              f"{mean(o[0] for o in ref.values())/wall:.6f}",additional,missed,sep="\t")
    if name=="collision104-shift-chirp.tsv":
        # A failed q-binomial denominator inversion can itself expose a factor.
        # Grant all inputs with any nonunit denominator a free complete answer.
        pairs={n:(p,q) for _,_,p,q,n in inputs(holdout=True)}
        od=orders()
        for (key,method),obj in data.items():
            if key!="ordinary" or "-chirp-" not in method: continue
            _,_,kind,b,h=method.split("-"); h=int(h)
            e=exponent(int(b)); step=1 if kind=="grid" else 30
            terms=2*h if kind=="grid" else h//4
            possible=set()
            for n in obj:
                for p in pairs[n]:
                    d=od[p,"minus"]
                    if d//gcd(d,e*step)<=terms: possible.add(n)
            rest=sum(v[0] for n,v in obj.items() if n not in possible)
            print("# free denominator",method,len(possible),f"{rest/len(obj):.3f}",sep="\t")


if __name__=="__main__":
    summary(sys.argv[1])
