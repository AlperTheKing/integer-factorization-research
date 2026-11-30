"""Find the exact minimum-cost ordered subset on the frozen training ledger."""
import argparse
from collections import defaultdict
from functools import cache
from itertools import permutations
import json
from pathlib import Path
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from wider_sign.study import read,save,sha


def optimize(hit_masks, costs, sieve):
    depth = len(costs)
    @cache
    def survivors(mask):
        return tuple(i for i,h in enumerate(hit_masks) if h & mask == 0)
    def score(sequence):
        subtotal = mask = 0
        for j in sequence:
            subtotal += sum(costs[j][i] for i in survivors(mask))
            mask |= 1 << j
        return subtotal + sum(sieve[i] for i in survivors(mask))
    @cache
    def best(mask):
        live = survivors(mask)
        winner = sum(sieve[i] for i in live), ()
        for j in range(depth):
            if mask & (1 << j):
                continue
            future,tail = best(mask | (1 << j))
            total = sum(costs[j][i] for i in live) + future
            if total < winner[0]:
                winner = total, (j,)+tail
        return winner
    cost,chosen = best(0)
    assert score(chosen)==cost
    if depth <= 5:
        brute = min(score(s) for k in range(depth+1) for s in permutations(range(depth),k))
        assert cost==brute
    return chosen,cost,score(tuple(range(depth))),score(()),best.cache_info().currsize


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out",type=Path,default=HERE)
    args=ap.parse_args()
    raw=read(HERE/"level_training_calls.tsv.gz")
    panel=read(HERE/"level_training_inputs.tsv")
    policies=[]
    metrics=[]
    start=time.perf_counter()
    for bits,depth in ((144,5),(168,7),(192,9)):
        cases=[r["n_hex"] for r in panel if int(r["bits"])==bits and r["group"]!="warm"]
        assert len(set(cases))==len(cases)==192
        for workers in (1,2):
            observations=defaultdict(dict)
            for r in raw:
                if int(r["bits"])!=bits or int(r["workers"])!=workers:
                    continue
                key=(r["n_hex"],int(r["level"]))
                rep=int(r["repeat"])
                assert rep not in observations[key]
                observations[key][rep]=int(r["ns"]),int(r["hit"])
            assert len(observations)==len(cases)*(depth+1)
            sieve=[]
            masks=[]
            costs=[[] for _ in range(depth)]
            for n in cases:
                single=observations[n,-1]
                assert set(single)=={0} and single[0][1]==1
                sieve.append(2*single[0][0])
                mask=0
                for j in range(depth):
                    pair=observations[n,j]
                    assert set(pair)=={0,1} and pair[0][1]==pair[1][1]
                    mask|=pair[0][1] << j
                    costs[j].append(pair[0][0]+pair[1][0])
                masks.append(mask)
            chosen,cost,natural,empty,subsets=optimize(masks,costs,sieve)
            sequence=",".join(map(str,chosen)) or "-"
            policies.append(dict(bits=bits,workers=workers,levels=sequence))
            scale=2e6*len(cases)
            metrics.append(dict(bits=bits,workers=workers,training_n=len(cases),subsets=subsets,chosen=sequence,
                                trained_ms=f"{cost/scale:.6f}",natural_ms=f"{natural/scale:.6f}",
                                empty_ms=f"{empty/scale:.6f}"))
    args.out.mkdir(exist_ok=True,parents=True)
    save(args.out/"level_policy.tsv",policies[0].keys(),policies)
    save(args.out/"level_training_fit.tsv",metrics[0].keys(),metrics)
    pins=dict(policy=sha(args.out/"level_policy.tsv"),ledger=sha(HERE/"level_training_calls.tsv.gz"),
              panel=sha(HERE/"level_training_inputs.tsv"),protocol=sha(HERE/"level_protocol.md"),
              training_code=sha(HERE/"level_train.py"),planner=sha(Path(__file__)),fit_seconds=time.perf_counter()-start)
    (args.out/"level_policy_freeze.json").write_text(json.dumps(pins,indent=2,sort_keys=True)+"\n")
    for row in metrics:
        print(row["bits"],row["workers"],row["chosen"],row["trained_ms"],row["natural_ms"])


if __name__=="__main__":
    main()
