"""Audit every request and compute prespecified paired, stratified timing summaries."""
from collections import Counter,defaultdict
from itertools import combinations
import json
from math import inf
from statistics import mean,median

from challenge_bench import HERE,LIMIT,PINS,ROTS,arms,cases,manifest,raw_file,read_rows,schedule,sha
from compare import save_rows
from compare_results import interval_sets

CAP=16*2**20
NA="NA"


def censored_median(rows):
    if any(r["status"]=="failure" for r in rows): return None
    return tuple(median(int(r["external_ns"]) if r["status"]=="ok" else limit for r in rows)
                 for limit in (LIMIT,inf))


def cell(ident,arm,rows):
    bounds=censored_median(rows)
    states=Counter(r["status"] for r in rows)
    ok=states["ok"]==len(ROTS)
    complete=[r for r in rows if r["status"]=="ok"]
    timing=lambda k: median(int(r[k]) for r in rows)/1e6 if ok else NA
    peaks=[int(r["peak_bytes"]) for r in complete]
    definitively_over=any(v>CAP for v in peaks)
    return dict(id=ident,panel=ident[0],bits=ident.split("-")[1],arm=arm,
                ok=states["ok"],timeouts=states["timeout"],failures=states["failure"],
                lo_ms=bounds[0]/1e6 if bounds else NA,hi_ms=bounds[1]/1e6 if bounds else NA,
                capped_ms=median(min(int(r["external_ns"]),LIMIT) for r in rows)/1e6 if bounds else NA,
                native_ms=timing("native_ns"),cpu_ms=timing("cpu_ns"),a4_ms=timing("a4_ns"),
                setup_ms=timing("setup_ns"),launch_warm_ms=timing("launch_warm_ns"),
                peak_MiB=max(peaks)/2**20 if peaks else NA,
                all_rotations_within_16=("no" if definitively_over else "yes" if ok else "unknown"),
                a4_calls=sum(int(r["a4_calls"]) for r in complete),
                pari_fallbacks=sum(int(r["fallbacks"]) for r in complete))


def audit(group,drivers):
    by_key=defaultdict(list)
    for rot in ROTS:
        plan=schedule(group,rot,drivers)
        for slot,(row,(ident,arm)) in enumerate(zip(read_rows(raw_file(rot)),plan,strict=True)):
            assert (row["id"],row["arm"],int(row["slot"]),int(row["rot"]))==(ident,arm,slot,rot)
            c=group[ident]
            assert row["bits"]==c["bits"]
            state=row["status"]
            if state=="ok":
                assert row["vector"]==c["factors"] and int(row["a4_calls"])==len(c["factors"].split(","))
                assert 0<int(row["native_ns"])<=int(row["external_ns"]) and int(row["peak_bytes"])>0
                assert int(row["fallbacks"])>=0 and int(row["cpu_ns"])>0 and int(row["a4_ns"])>=0
            elif state=="timeout":
                assert int(row["external_ns"])==LIMIT
            else:
                assert state=="failure" and row["error"]!="-"
            by_key[ident,arm].append(row)
    assert len(by_key)==len(group)*len(drivers)==728
    assert all(len(v)==len(ROTS) for v in by_key.values())
    for rr in by_key.values():
        loc=[int(r["slot"])%len(drivers) for r in rr]
        assert loc[0]+loc[1]==loc[2]+loc[3]==len(drivers)-1
    return by_key


def stats(agg,panels,arm,ids):
    cells=[agg[i,arm] for i in ids]
    valid=all(c["failures"]==0 for c in cells)
    whole=all(c["ok"]==len(ROTS) for c in cells)
    clock=lambda k:mean(c[k] for c in cells) if whole else NA
    rss=[c["peak_MiB"] for c in cells if c["peak_MiB"]!=NA]
    return dict(panels=panels,arm=arm,inputs=len(ids),ok=sum(c["ok"] for c in cells),
                timeouts=sum(c["timeouts"] for c in cells),failures=sum(c["failures"] for c in cells),
                mean_ms_lo=mean(c["lo_ms"] for c in cells) if valid else NA,
                mean_ms_hi=mean(c["hi_ms"] for c in cells) if valid else NA,
                capped_mean_ms=mean(c["capped_ms"] for c in cells) if valid else NA,
                mean_native_ms=clock("native_ms"),mean_cpu_ms=clock("cpu_ms"),mean_a4_ms=clock("a4_ms"),
                mean_setup_ms=clock("setup_ms"),mean_launch_warm_ms=clock("launch_warm_ms"),
                largest_observed_peak_MiB=max(rss) if rss else NA,peak_complete=whole,
                within_16_MiB=sum(c["all_rotations_within_16"]=="yes" for c in cells),
                exceed_16_MiB=sum(c["all_rotations_within_16"]=="no" for c in cells),
                unknown_16_MiB=sum(c["all_rotations_within_16"]=="unknown" for c in cells),
                a4_calls=sum(c["a4_calls"] for c in cells),pari_fallbacks=sum(c["pari_fallbacks"] for c in cells))


def comparisons(panels,ids,drivers,summary,agg):
    directions=("router_513","router_176","router_-144","main_q1","main_q0","router_0","stock")
    assert set(directions)==set(drivers)
    complete=[arm for arm,r in summary.items() if r["ok"]==len(ids)*len(ROTS)]
    times={arm:{i:agg[i,arm]["lo_ms"] for i in ids} for arm in complete}
    bootstrap={arm:[] for arm in complete}
    for draw in interval_sets(ids):
        for arm in complete:
            bootstrap[arm].append(sum(times[arm][i] for i in draw))
    results=[]
    for cand,ref in combinations(directions,2):
        a,b=summary[ref],summary[cand]
        row=dict(panels=panels,reference=ref,candidate=cand,n=len(ids),
                 ratio_low=NA,ratio_high=NA,capped_ratio=NA,ratio=NA,lo95=NA,hi95=NA,wins=NA,
                 leave_one_min=NA,leave_one_max=NA)
        if not (a["failures"] or b["failures"]):
            row.update(ratio_low=a["mean_ms_lo"]/b["mean_ms_hi"],
                       ratio_high=a["mean_ms_hi"]/b["mean_ms_lo"],
                       capped_ratio=a["capped_mean_ms"]/b["capped_mean_ms"])
        if ref in complete and cand in complete:
            sorted_ratios=sorted(x/y for x,y in zip(bootstrap[ref],bootstrap[cand]))
            x=sum(times[ref].values()); y=sum(times[cand].values())
            leave=[(x-times[ref][i])/(y-times[cand][i]) for i in ids]
            row.update(ratio=x/y,lo95=sorted_ratios[124],hi95=sorted_ratios[4874],
                       wins=sum(times[ref][i]>times[cand][i] for i in ids),
                       leave_one_min=min(leave),leave_one_max=max(leave))
        results.append(row)
    return results


def summarize():
    group=cases(); drivers=arms()
    assert json.loads(PINS.read_text())==manifest(group,drivers)
    observations=audit(group,drivers)
    agg={(i,a):cell(i,a,rr) for (i,a),rr in observations.items()}
    save_rows(HERE/"challenge_medians.tsv",list(agg.values()))
    summaries=[]; ratios=[]
    for panels in ("q","r","qr","s","t","st"):
        ids=sorted(i for i in group if i[0] in panels)
        table={arm:stats(agg,panels,arm,ids) for arm in drivers}
        summaries+=list(table.values())
        ratios+=comparisons(panels,ids,drivers,table,agg)
    save_rows(HERE/"challenge_summary.tsv",summaries)
    save_rows(HERE/"challenge_ratios.tsv",ratios)
    rows=[r for records in observations.values() for r in records]
    ok=[r for r in rows if r["status"]=="ok"]
    receipt=dict(inputs=len(group),arms=list(drivers),requests=len(rows),states=Counter(r["status"] for r in rows),
                 verified_factor_vectors=len(ok),a4_calls=sum(int(r["a4_calls"]) for r in ok),
                 pari_fallbacks=sum(int(r["fallbacks"]) for r in ok),
                 sha256={p.name:sha(p) for p in [PINS,*(raw_file(rot) for rot in ROTS),
                     HERE/"challenge_summary.tsv",HERE/"challenge_ratios.tsv",HERE/"challenge_medians.tsv"]})
    (HERE/"challenge_audit.json").write_text(json.dumps(receipt,indent=2)+"\n")
    print(receipt["states"],receipt["a4_calls"],"A4")


if __name__=="__main__":
    summarize()
