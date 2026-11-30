"""Four-worker work bounds and list schedules using only recorded single-worker job times."""
from collections import defaultdict
import csv
import gzip
from heapq import heapify, heappop, heappush
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def project():
    schedule = json.loads((HERE/"queue_pins.json").read_text())
    by_block = defaultdict(list)
    with gzip.open(HERE/"queue_rows.tsv.gz","rt") as stream:
        for row in csv.DictReader(stream,delimiter="\t"):
            if row["workers"]=="1":
                assert row["status"]=="ok" and row["worker"]=="0"
                by_block[row["arm"],int(row["block"])].append(row)
    arms = ("stock","retained","paired")
    assert set(by_block)=={(arm,b) for arm in arms for b in range(6)}
    result = []
    for arm in arms:
        for block, expected in enumerate(schedule["orders"]):
            rows = sorted(by_block[arm,block],key=lambda r:int(r["position"]))
            assert [int(r["position"]) for r in rows]==list(range(32))
            assert [r["id"] for r in rows]==expected
            costs = [int(r["native_row"].split("|")[1]) for r in rows]
            assert min(costs)>0
            total = sum(costs)
            longest = max(costs)
            # Four times the lower bound keeps the total-work bound exact in ns.
            four_bound = max(4*longest,total)
            static = max(sum(costs[w::4]) for w in range(4))
            ready = [(0,w) for w in range(4)]
            heapify(ready)
            for cost in costs:
                available,w = heappop(ready)
                heappush(ready,(available+cost,w))
            fifo = max(t for t,_ in ready)
            assert four_bound<=4*min(static,fifo) and max(static,fifo)<=total
            result.append(dict(arm=arm,block=block,jobs=32,total_ns=total,
                longest_id=expected[costs.index(longest)],longest_ns=longest,
                longest_share=longest/total,work_bound_ns=total/4,
                ideal_lower_bound_ns=four_bound/4,ideal_upper_rate=32*4e9/four_bound,
                longest_sets_bound=4*longest>=total,
                static_ns=static,static_rate=32e9/static,static_speedup=total/static,
                fifo_ns=fifo,fifo_rate=32e9/fifo,fifo_speedup=total/fifo,
                fifo_over_ideal=4*fifo/four_bound))
    with (HERE/"queue_balance.tsv").open("w",newline="") as stream:
        writer = csv.DictWriter(stream,fieldnames=list(result[0]),delimiter="\t",lineterminator="\n")
        writer.writeheader()
        writer.writerows(result)
    return result


if __name__=="__main__":
    project()
