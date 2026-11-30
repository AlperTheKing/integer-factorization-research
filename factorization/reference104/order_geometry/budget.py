"""Bound the attainable speed if balanced inputs keep their measured cost."""
import csv
import gzip
from collections import defaultdict
from pathlib import Path
import statistics

HERE = Path(__file__).resolve().parent


def costs(folder, filename, field, method):
    times = defaultdict(list)
    with gzip.open(HERE/folder/filename,"rt") as stream:
        for row in csv.DictReader(stream, delimiter="\t"):
            if row[field] == method:
                times[row["bits"], row["shape"], row["n_hex"]].append(int(row["wall_ns"]))
    assert len(times)==432 and all(len(samples)==4 for samples in times.values())
    return {key:statistics.median(samples) for key,samples in times.items()}


def main():
    rows=[]
    for folder,filename,field,method in (("data","blind.tsv.gz","stage","retained1"),
                                          ("race-data","calls.tsv.gz","method","previous_switch")):
        times=costs(folder,filename,field,method)
        for group in ("all","96","112","128"):
            selected={key:t for key,t in times.items() if group in ("all",key[0])}
            total=sum(selected.values())
            unchanged=sum(t for (_,shape,_),t in selected.items() if shape=="balanced")
            share=unchanged/total
            rows.append(dict(service=method,width=group,inputs=len(selected),balanced_time_share=f"{share:.5f}",
                      free_unbalanced_ceiling=f"{1/share:.5f}",balanced_speedup_for_10x=f"{10*share:.5f}",
                      balanced_speedup_for_20x=f"{20*share:.5f}"))
    with (HERE/"budget.tsv").open("w",newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=rows[0],delimiter="\t",lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__=="__main__":
    main()
