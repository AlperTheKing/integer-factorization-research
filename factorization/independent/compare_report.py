"""Validate the blinded run, then report paired end-to-end times and candidates' own split rates."""
import argparse
import csv
from collections import defaultdict
from pathlib import Path
import random
from statistics import mean,median
from compare_roster import attestation,expected_methods,header,parse,raw_attestation,verify_loaded


def read(path):
    with path.open() as f:
        return list(csv.DictReader((l for l in f if not l.startswith("#")),delimiter="\t"))


def ratio_interval(ref,values):
    rng=random.Random(777149)
    ratios=[]
    for _ in range(999):
        indices=rng.choices(range(len(ref)),k=len(ref))
        ratios.append(sum(ref[i] for i in indices)/sum(values[i] for i in indices))
    ratios.sort()
    return ratios[24],ratios[974]


def run(manifest,raw,out,required=None):
    cases={r["n_hex"]:r for r in manifest}
    if len(cases)!=132 or len(manifest)!=132: raise ValueError("wrong panel size")
    keys={(int(r["panel"]),int(r["id"]),int(r["bits"])) for r in manifest}
    if keys!={(p,i,72+i%33) for p in (1,2) for i in range(66)}: raise ValueError("wrong panel strata")
    obs=defaultdict(dict)
    for r in raw:
        n,method,rep=r["n_hex"],r["method"],int(r["sweep"])
        k=cases[n]
        if any(r[t]!=k[t] for t in ("panel","id","bits")) or not 1<=rep<=6 or rep in obs[n,method]:
            raise ValueError("duplicate or mismatched case")
        p,q=(int(r[col],16) for col in ("prime1_hex","prime2_hex"))
        if p*q!=int(n,16) or (p,q)!=(int(k["p_hex"],16),int(k["q_hex"],16)):
            raise ValueError("incorrect output")
        wall,cpu,hit,back=(int(r[col]) for col in ("wall_ns","cpu_ns","candidate_hit","flint_fallback"))
        if min(wall,cpu)<=0 or hit not in (0,1) or back not in (0,1) or hit+back>1:
            raise ValueError("invalid counters")
        if (method=="classical" or method in ("empty-native","empty-python")) and hit:
            raise ValueError("invalid empty/reference hit")
        obs[n,method][rep]=wall,cpu,hit,back
    methods=sorted({m for _,m in obs},key=lambda m:(m!="classical",m))
    if required is not None and set(methods)!=required:
        raise ValueError(f"raw methods differ from the frozen roster: missing={sorted(required-set(methods))} extra={sorted(set(methods)-required)}")
    if "classical" not in methods or "empty-native" not in methods or len(methods)<3:
        raise ValueError("missing common reference, routed control or candidate")
    if any(len(obs[n,m])!=6 for n in cases for m in methods):
        raise ValueError("incomplete matrix")
    w=csv.writer(out,delimiter="\t",lineterminator="\n")
    w.writerow("group method cases calls candidate_hits inputs_ever_hit inputs_always_hit flint_calls mean_median_wall_us mean_median_cpu_us ref_over_method ci95_low ci95_high hit_calls_median_us miss_calls_median_us free_search_ratio".split())
    groups={"all":list(cases)}
    for panel in ("1","2"): groups["panel"+panel]=[n for n,v in cases.items() if v["panel"]==panel]
    for a,b in ((72,79),(80,87),(88,96),(97,104)):
        groups[f"{a}-{b}"]=[n for n,v in cases.items() if a<=int(v["bits"])<=b]
    def median_component(n,m,k):
        return median(v[k] for v in obs[n,m].values())
    for group,ns in groups.items():
        ref=[median_component(n,"classical",0) for n in ns]
        for m in methods:
            wall=[median_component(n,m,0) for n in ns]
            cpu=[median_component(n,m,1) for n in ns]
            hits=[sum(t[2] for t in obs[n,m].values()) for n in ns]
            backs=sum(t[3] for n in ns for t in obs[n,m].values())
            hit_times=[v[0] for n in ns for v in obs[n,m].values() if v[2]]
            miss_times=[v[0] for n in ns for v in obs[n,m].values() if not v[2]]
            free=sum(median((1-v[2])*obs[n,"classical"][rep][0] for rep,v in obs[n,m].items()) for n in ns)
            low,high=ratio_interval(ref,wall)
            w.writerow([group,m,len(ns),6*len(ns),sum(hits),sum(h>0 for h in hits),sum(h==6 for h in hits),backs,
                        f"{mean(wall)/1000:.3f}",f"{mean(cpu)/1000:.3f}",f"{sum(ref)/sum(wall):.5f}",
                        f"{low:.5f}",f"{high:.5f}",f"{median(hit_times)/1000:.3f}" if hit_times else "-",
                        f"{median(miss_times)/1000:.3f}" if miss_times else "-",f"{sum(ref)/free:.5f}" if free else "inf"])


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ("manifest","raw","out"): ap.add_argument(name,type=Path)
    mode=ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--roster",type=Path)
    mode.add_argument("--exploratory",action="store_true")
    a=ap.parse_args()
    observed=raw_attestation(a.raw)
    required=None
    if a.roster:
        rh,doc=parse(a.roster)
        if observed!=attestation(rh,doc,"final"):
            raise ValueError("raw attestation differs from final frozen roster and artifact digests")
        verify_loaded(a.raw,doc)
        required=expected_methods(doc)
    elif observed!={"mode":"exploratory"}:
        raise ValueError("expected an explicitly exploratory timed raw ledger")
    # Validate before replacing any existing summary.
    import io
    buf=io.StringIO()
    run(read(a.manifest),read(a.raw),buf,required)
    a.out.write_text(header(observed)+"\n"+buf.getvalue())
