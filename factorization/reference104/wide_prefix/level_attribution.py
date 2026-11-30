"""Separate dropping levels from reordering and quantify a training-only information bound."""
from pathlib import Path
from collections import defaultdict
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from wider_sign.study import read,save


def main():
    trials=defaultdict(list)
    for r in read(HERE/"level_training_calls.tsv.gz"):
        key=int(r["bits"]),int(r["workers"]),r["n_hex"],int(r["level"])
        trials[key].append((int(r["ns"]),int(r["hit"])))
    labels=read(HERE/"level_training_inputs.tsv")
    output=[]
    for row in read(HERE/"level_policy.tsv"):
        bits,cap=int(row["bits"]),int(row["workers"])
        depth={144:5,168:7,192:9}[bits]
        ids=[r["n_hex"] for r in labels if int(r["bits"])==bits and r["group"]!="warm"]
        seq=[] if row["levels"]=="-" else list(map(int,row["levels"].split(",")))
        def cost(n,j):
            obs=trials[bits,cap,n,j]
            return sum(t for t,_ in obs)/len(obs)
        def price(n,order):
            total=0
            for j in order:
                total+=cost(n,j)
                if trials[bits,cap,n,j][0][1]:
                    return total
            return total+cost(n,-1)
        def avg(order):
            return sum(price(n,order) for n in ids)/len(ids)/1e6
        prefix=min(range(depth+1),key=lambda k:avg(range(k)))
        # With advance knowledge of every hit and its time, probing any miss is dominated.
        lower=sum(min([cost(n,-1)]+[cost(n,j) for j in range(depth) if trials[bits,cap,n,j][0][1]])
                  for n in ids)/len(ids)/1e6
        output.append(dict(bits=bits,workers=cap,training_cases=len(ids),natural_ms=f"{avg(range(depth)):.6f}",
                           best_prefix_length=prefix,best_prefix_ms=f"{avg(range(prefix)):.6f}",
                           sorted_chosen_ms=f"{avg(sorted(seq)):.6f}",trained_ms=f"{avg(seq):.6f}",
                           free_per_input_hit_and_cost_ms=f"{lower:.6f}"))
    save(HERE/"level_attribution.tsv",output[0].keys(),output)


if __name__=="__main__":
    main()
