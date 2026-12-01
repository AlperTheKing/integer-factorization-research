import csv
from pathlib import Path
from statistics import median

here=Path(__file__).resolve().parent
with (here/"release_timings.tsv").open() as f:
    rows=list(csv.DictReader(f,delimiter="\t"))
assert len(rows)==108
methods=["pristine","skip","orient"]
groups={}
for r in rows:
    idx=int(r["block"]),r["panel"],int(r["workers"]),r["method"]
    assert idx not in groups and int(r["calls"])==1728 and int(r["wall_ns"])>0
    groups[idx]=int(r["wall_ns"])
print("panel  workers  method  median_us_per_input  median_inputs_s  median_paired_pristine/method  range_over_blocks")
for panel in ["primary","confirmation","pooled"]:
    for w in [1,2]:
        subset=[panel] if panel!="pooled" else ["primary","confirmation"]
        def walls(b,method):
            return sum(groups[b,p,w,method] for p in subset)
        for method in methods:
            times=[walls(b,method) for b in range(9)]
            ratios=[walls(b,"pristine")/x for b,x in enumerate(times)]
            n=1728*len(subset)
            print(panel,w,method,f"{median(times)/1000/n:.3f} {n*1e9/median(times):.1f} {median(ratios):.4f} [{min(ratios):.4f}, {max(ratios):.4f}]")
print("Pooled median paired one-to-two worker throughput ratios:")
for m in methods:
    def total(b,w):return sum(groups[b,p,w,m] for p in ["primary","confirmation"])
    print(m,round(median(total(b,1)/total(b,2) for b in range(9)),4))
print("Total timed, reconstructed, A4-checked and independently hash-checked requests:",len(rows)*1728)
