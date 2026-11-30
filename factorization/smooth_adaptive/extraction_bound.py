"""Counterfactual zero extraction cost in the measured single-worker pipeline."""
from collections import defaultdict
from statistics import mean, median

from study import HERE, read_rows, save_rows


def main():
    labels={r["id"]:r for r in read_rows(HERE/"end_inputs.tsv.gz") if r["role"]=="formal"}
    obs=defaultdict(list)
    for r in read_rows(HERE/"end_calls.tsv.gz"):
        if r["id"] in labels and r["workers"]=="1" and r["method"] in ("carry","routed") and r["policy"]=="serial":
            obs[r["method"],r["id"]].append((int(r["wall"]),int(r["extract"])))
    rows=[]
    for m in ("carry","routed"):
        for group in ["all",*sorted({r["family"] for r in labels.values()}),*sorted({r["bits"] for r in labels.values()},key=int)]:
            ids=[i for i,r in labels.items() if group in ("all",r["bits"],r["family"])]
            xs=[]; ys=[]
            for i in ids:
                data=obs[m,i]; assert len(data)==5
                xs.append(median(w for w,e in data))
                ys.append(median(w-e for w,e in data))
            rows.append(dict(method=m,group=group,inputs=len(ids),wall_us=round(mean(xs)/1000,5),
                zero_extraction_us=round(mean(ys)/1000,5),conditional_speed_limit=round(sum(xs)/sum(ys),6)))
    save_rows(HERE/"extraction_bound.tsv",rows)
    for r in rows:
        if r["group"]=="all": print(r)


if __name__=="__main__":main()
