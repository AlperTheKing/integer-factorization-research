import csv
import gzip
from collections import defaultdict
from pathlib import Path
from statistics import mean, median

HERE = Path(__file__).resolve().parent
print("panel\tbits\tarm\tinputs\tfront_hits\tmean_classes\tmean_candidates\tmean_square_tests\textract_us\tcomplete_us")
all_seen = set()
for dataset in ("primary", "confirmation", "extra_one", "extra_two"):
    arms = (("cached315","cached630","parity630","trained","Edwards") if dataset.startswith("extra") else
            ("ordered","paired","ordered_masks","paired_masks","trained","Edwards","FLINT"))
    with (HERE / f"{dataset}_labels.tsv").open() as handle:
        labels = {int(r["n"]): (int(r["p"]), int(r["q"])) for r in csv.DictReader(handle, delimiter="\t")}
    assert len(labels) == 128 and not (all_seen & labels.keys())
    all_seen.update(labels)
    groups = defaultdict(dict)
    with gzip.open(HERE / f"{dataset}_times.tsv.gz", "rt") as handle:
        for r in csv.DictReader(handle, delimiter="\t"):
            n, arm, rep = int(r["n"]), r["arm"], int(r["pass"])
            assert labels[n] == (int(r["p"]), int(r["q"])) and int(r["p"]) * int(r["q"]) == n
            assert int(r["bits"]) == n.bit_length()
            assert rep not in groups[arm, n]
            groups[arm, n][rep] = r
    assert len(groups) == len(labels) * len(arms)
    for (arm, n), group in groups.items():
        assert set(group) == set(range(4))
        assert len({tuple(r[k] for k in ("classes","candidates","squares","front")) for r in group.values()}) == 1
        if arm in ("ordered_masks", "paired_masks"):
            a = group[0]
            b = groups[arm.removesuffix("_masks"), n][0]
            assert a["classes"] == b["classes"] and a["candidates"] == b["candidates"]
            assert int(a["squares"]) <= int(b["squares"])
    for bits in (32, 40):
        for arm in arms:
            rows = [v for (a,n),v in groups.items() if a == arm and n.bit_length() == bits]
            assert len(rows) == 64
            totals = [mean(int(r[0][key]) for r in rows) for key in ("classes","candidates","squares")]
            times = [mean(median(int(one[key]) for one in r.values()) for r in rows)/1000
                     for key in ("extract_ns","complete_ns")]
            print(dataset, bits, arm, len(rows), sum(int(r[0]["front"]) for r in rows),
                  *(f"{v:.3f}" for v in [*totals,*times]), sep="\t")
