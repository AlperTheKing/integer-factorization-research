import csv
import gzip
import statistics as st
import sys
from collections import Counter, defaultdict
from pathlib import Path
from summarize import ratio_interval

HERE = Path(__file__).resolve().parent
arms = ("base","retain","native","msiqs")
with (HERE/"gate_inputs.tsv").open() as f:
    labels={(int(r["bits"]),int(r["idx"])):tuple(int(r[k]) for k in ("n","p","q"))
            for r in csv.DictReader(f,delimiter="\t")}
cells,within = defaultdict(list),defaultdict(dict)
with gzip.open(HERE/"gate_times.tsv.gz","rt") as f:
    for r in csv.DictReader(f,delimiter="\t"):
        key=int(r["bits"]),int(r["idx"])
        assert labels[key]==tuple(int(r[k]) for k in ("n","p","q"))
        assert all(r[k] in ("1","2") for k in ("a4_p","a4_q"))
        rep,slot,arm=int(r["rep"]),int(r["slot"]),r["arm"]
        assert slot not in within[key,rep]
        within[key,rep][slot]=arm
        cells[key,arm].append(int(r["complete_ns"])/1e6)
for key in labels:
    orders=[tuple(within[key,rep][slot] for slot in range(4)) for rep in range(4)]
    assert all({order[i] for order in orders} == set(arms) for i in range(4))
    assert set(Counter((a,b) for order in orders for a,b in zip(order,order[1:])).values()) == {1}
with (HERE/"gate_work.tsv").open() as f:
    work={(int(r["bits"]),int(r["idx"]),r["arm"]):
          tuple(int(r[k]) for k in ("polys","surv_cands","full_rels","lp1_rels","deps_tested"))
          for r in csv.DictReader(f,delimiter="\t")}
w=csv.writer(sys.stdout,delimiter="\t",lineterminator="\n")
w.writerow("bits inputs arm mean_complete_ms median_complete_ms base_over_arm ci025 ci975 wins_over_base total_polys survivors full_relations lp1 deps".split())
for bits in (130,160,200):
    keys=sorted(k for k in labels if k[0]==bits)
    assert len(keys)==8
    base=[st.median(cells[k,"base"]) for k in keys]
    for arm in arms:
        t=[st.median(cells[k,arm]) for k in keys]
        ci=ratio_interval(base,t,bits+13127)
        val=[st.mean(t),st.median(t),sum(base)/sum(t),*ci]
        counts=(map(sum,zip(*(work[*k,arm] for k in keys))) if arm!="msiqs" else ["NA"]*5)
        w.writerow([bits,len(keys),arm,*(f"{v:.5f}" for v in val),
                    sum(x<y for x,y in zip(t,base)),*counts])
