"""Audit complete factorizations, timing order, paired means and uncertainty."""
from collections import Counter, defaultdict
import json
from math import inf
import random
from statistics import mean, median

from compare import ARMS, HERE, LIMIT, ROTS, cases, read_rows, save_rows, schedule


def interval_sets(group):
    strata = defaultdict(list)
    for ident in sorted(group):
        panel,bits,_ = ident.split("-")
        strata[panel, bits].append(ident)
    rng = random.Random("siqs-stage-bootstrap/"+",".join("-".join(key) for key in sorted(strata)))
    for _ in range(5000):
        yield [rng.choice(cell) for cell in strata.values() for _ in cell]


def audit():
    group = cases()
    by_key = defaultdict(list)
    statuses = Counter()
    total_a4 = fallbacks = 0
    for rot in ROTS:
        rows = read_rows(HERE/f"comparison_{rot}.tsv.gz")
        expected = list(schedule(group,rot))
        assert len(rows) == len(expected)
        for k,(row,(ident,arm)) in enumerate(zip(rows,expected,strict=True)):
            assert row["id"]==ident and row["arm"]==arm and int(row["rot"])==rot and int(row["slot"])==k
            assert int(row["bits"]) == int(group[ident]["bits"])
            state=row["status"]
            statuses[state]+=1
            if state=="ok":
                assert row["vector"]==group[ident]["factors"]
                calls = len(row["vector"].split(","))
                assert int(row["a4_calls"])==calls and int(row["peak_bytes"])>0
                total_a4+=calls
                fallbacks+=int(row["fallbacks"])
            elif state=="timeout":
                assert int(row["external_ns"])==LIMIT
            else:
                assert state=="failure"
            by_key[ident,arm].append(row)
    assert len(by_key)==len(group)*len(ARMS)
    for rows in by_key.values():
        assert sorted(int(r["slot"])%len(ARMS) for r in rows)==list(ROTS)
    return group,by_key,dict(statuses=statuses,a4=total_a4,fallbacks=fallbacks)


def bounds(rows):
    if any(r["status"]=="failure" for r in rows):
        return None
    return tuple(median(int(r["external_ns"]) if r["status"]=="ok" else cap for r in rows)
                 for cap in (LIMIT,inf))


def summarize():
    group,raw,check = audit()
    summary,ratios = [],[]
    for panels in ("k","l","m","n","kl","mn","klmn"):
        ids = sorted(i for i in group if i[0] in panels)
        per_arm = {}
        for arm in ARMS:
            measured = {i: bounds(raw[i,arm]) for i in ids}
            per_arm[arm] = measured
            records = [r for i in ids for r in raw[i,arm]]
            statuses = Counter(r["status"] for r in records)
            complete = [r for r in records if r["status"]=="ok"]
            result=dict(panels=panels,arm=arm,inputs=len(ids),ok=statuses["ok"],
                        timeouts=statuses["timeout"],failures=statuses["failure"],
                        mean_ms_low="NA",mean_ms_high="NA",cpu_ms="NA",mean_setup_ms="NA",peak_MiB="NA")
            if all(v is not None for v in measured.values()):
                result["mean_ms_low"],result["mean_ms_high"] = (
                        round(mean(v[j] for v in measured.values())/1e6,6) for j in (0,1))
            if len(complete)==len(records):
                result["cpu_ms"] = round(mean(median(int(r["cpu_ns"]) for r in raw[i,arm]) for i in ids)/1e6,6)
            if complete:
                result["peak_MiB"]=round(max(int(r["peak_bytes"]) for r in complete)/2**20,4)
                result["mean_setup_ms"]=round(mean(int(r["setup_ns"]) for r in complete)/1e6,6)
            summary.append(result)
        for base in ("stock","retained"):
            for arm in ARMS:
                if arm==base or base=="retained" and arm=="stock": continue
                a,b=(per_arm[x] for x in (base,arm))
                stat=dict(panels=panels,reference=base,candidate=arm,n=len(ids),
                          ratio_low="NA",ratio_high="NA",lo95="NA",hi95="NA",wins="NA",
                          leave_one_min="NA",leave_one_max="NA")
                if all(v is not None for data in (a,b) for v in data.values()):
                    stat["ratio_low"]=round(sum(v[0] for v in a.values())/sum(v[1] for v in b.values()),6)
                    stat["ratio_high"]=round(sum(v[1] for v in a.values())/sum(v[0] for v in b.values()),6)
                    fully_observed=all(r["status"]=="ok" for i in ids for method in (base,arm) for r in raw[i,method])
                    if fully_observed:
                        def ratio(draw):
                            return sum(a[i][0] for i in draw)/sum(b[i][0] for i in draw)
                        bootstrap=sorted(ratio(draw) for draw in interval_sets(ids))
                        omit=[ratio([j for j in ids if j!=i]) for i in ids]
                        stat.update(lo95=round(bootstrap[124],6),hi95=round(bootstrap[4874],6),
                                    wins=sum(a[i][0]>b[i][0] for i in ids),
                                    leave_one_min=round(min(omit),6),leave_one_max=round(max(omit),6))
                ratios.append(stat)
    save_rows(HERE/"complete_summary.tsv",summary)
    save_rows(HERE/"complete_ratios.tsv",ratios)
    (HERE/"complete_audit.json").write_text(json.dumps(check,indent=2)+"\n")


if __name__=="__main__":
    summarize()
