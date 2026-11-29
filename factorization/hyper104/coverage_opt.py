"""Exact best fixed sparse multiplier schedules on the finite ordinary panels."""
import argparse
from collections import defaultdict
from pathlib import Path
from coverage import BUDGET,KMAX,near_events,records


def events(paths):
    costs={}
    panels=defaultdict(set)
    for path in paths:
        for r in records(path):
            if r.get("panel","ordinary")!="ordinary":
                continue
            n,p,q=[int(r[key],16) for key in ("n_hex","p_hex","q_hex")]
            row={}
            for k,at,_,_ in near_events(p,q,KMAX,BUDGET):
                row[k]=min(row.get(k,BUDGET+1),at+1)
            assert n not in costs
            costs[n]=row
            panels[path.stem].add(n)
    return costs,panels


def tie(existing,new):
    if existing is None or (new[0],len(new[1]),new[1])<(existing[0],len(existing[1]),existing[1]):
        return new
    return existing


def options(costs,subset):
    by_k=defaultdict(dict)
    for n in subset:
        for k,c in costs[n].items():
            by_k[k][n]=c
    groups={n:frozenset((n,)) for n in subset if costs[n]}
    for ns in by_k.values():
        linked=frozenset.union(*(groups[n] for n in ns))
        for n in linked:
            groups[n]=linked
    parts=[]
    for comp in sorted(set(groups.values()),key=min):
        bits={n:1<<i for i,n in enumerate(sorted(comp))}
        # On the three ordinary panels every connected component has at most two inputs.
        if len(bits)>16:
            raise ValueError("component too large for subset DP")
        ks=set.union(*(set(costs[n]) for n in comp))
        dp={0:(0,())}
        for k in sorted(ks):
            choices=[]
            for level in sorted(set(by_k[k].values())):
                mask=sum(bits[n] for n,c in by_k[k].items() if c<=level)
                choices.append((mask,level))
            next_dp=dict(dp)
            for mask,(cost,plan) in dp.items():
                for hits,c in choices:
                    key=mask|hits
                    if key!=mask and cost+c<=BUDGET:
                        next_dp[key]=tie(next_dp.get(key),(cost+c,plan+((k,c),)))
            dp=next_dp
        parts.append((bits,dp))
    return parts,by_k


def optimize(parts):
    dp={0:(0,())}
    for _,states in parts:
        better=dict(dp)
        for mask,(cost,addition) in states.items():
            if not mask:
                continue
            for old,(paid,prefix) in dp.items():
                if cost+paid<=BUDGET:
                    key=old+mask.bit_count()
                    better[key]=tie(better.get(key),(cost+paid,prefix+addition))
        dp=better
    return dp


def wins(costs,ns,plan):
    return {n for n in ns if any(costs[n].get(k,BUDGET+1)<=v for k,v in plan)}


def time_weights(paths):
    values={}
    for i,path in enumerate(paths):
        for row in records(path):
            if row["method"]!=str(1-i) or row.get("panel","ordinary")!="ordinary":
                continue
            obs=sorted(map(int,row["wall_ns"].split(",")))
            assert len(obs)==6
            values[int(row["n_hex"],16)]=obs[2]+obs[3]  # doubled median ns, exact integer
    return values


def weighted(parts,times):
    # Each component offers one option per local subset at its minimum exact price.
    dp=[0]*(BUDGET+1)
    for bits,opts in parts:
        nxt=list(dp)
        for mask,(cost,_) in opts.items():
            if not mask:
                continue
            saved=sum(times[n] for n,bit in bits.items() if mask&bit)
            for j in range(cost,BUDGET+1):
                value=dp[j-cost]+saved
                if value>nxt[j]:
                    nxt[j]=value
        dp=nxt
    return dp


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("inputs",nargs="+",type=Path)
    ap.add_argument("--timings",nargs=2,type=Path,help="archived multiplier and new hyperbolic benchmark")
    args=ap.parse_args()
    costs,panels=events(args.inputs)
    all_ns=set(costs)
    panels["pooled"]=all_ns
    times=time_weights(args.timings) if args.timings else {}
    if times and set(times)!=all_ns:
        raise ValueError("baseline coverage differs from ordinary panel")
    print("training","training_n","budget","max_fixed_plan_hits","minimum_price","nonempty_multipliers",
          "potentially_productive_k","max_inputs_per_k","max_component_size","old_hits","new_hits",
          "baseline_us","free_fixed_max_saved_us","max_free_fixed_speedup","free_multiplier_upper_speedup",
          "plan_k:terms",sep="\t")
    for name,ns in panels.items():
        parts,by_k=options(costs,ns)
        dp=optimize(parts)
        weight=weighted(parts,times) if times else None
        for budget in (256,4096,65536):
            count=max(count for count,(cost,plan) in dp.items() if cost<=budget)
            paid,plan=dp[count]
            assert len(wins(costs,ns,plan))==count
            assert len(set(k for k,v in plan))==len(plan) and sum(v for k,v in plan)==paid
            hp=[len(wins(costs,panels[p.stem],plan)) for p in args.inputs]
            limits=["NA"]*4
            if weight is not None:
                total=sum(times[n] for n in ns)
                free=sum(times[n] for n in ns if any(c<=budget for c in costs[n].values()))
                limits=[f"{total/(2000*len(ns)):.3f}", f"{weight[budget]/(2000*len(ns)):.3f}",
                        f"{total/(total-weight[budget]):.5f}",f"{total/(total-free):.5f}"]
            print(name,len(ns),budget,count,paid,len(plan),len(by_k),max(map(len,by_k.values())),
                  max(len(d) for d,states in parts),*hp,*limits,",".join(f"{k}:{v}" for k,v in sorted(plan)),sep="\t")


if __name__=="__main__":
    main()
