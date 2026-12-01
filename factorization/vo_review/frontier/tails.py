"""Compare exterior-parity capacity after adding sampled eligible rows to stock."""
import csv
import gzip
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent


def gzrows(name):
    with gzip.open(HERE / name, "rt") as stream:
        yield from csv.DictReader(stream, delimiter="\t")


def capacity(labels):
    return len(labels) - len(set(labels) - {1})


def first_capacity(rows, target):
    current = 0
    seen = set()
    for coord, label in sorted(rows.items()):
        if label == 1 or label in seen:
            current += 1
        seen.add(label)
        if current == target:
            return coord
    raise AssertionError("trajectory did not reach the target exterior capacity")


def compare(idx, stock, sample_ordinals, additions, mode):
    cutoff = max(stock)
    added = {k: label for k, label in additions.items() if k <= cutoff}
    used = {k: v for k, v in stock.items() if k[0] in sample_ordinals}
    assert not stock.keys() & added.keys()
    sampled_gain = capacity([*used.values(), *added.values()]) - capacity(used.values())
    gain = capacity([*stock.values(), *added.values()]) - capacity(stock.values())
    stock_labels = set(stock.values()) - {1}
    counts = Counter(added.values())
    extras = set(counts) - {1}
    matched = extras & stock_labels
    never = extras - stock_labels
    assert gain == len(added) - len(never)
    assert gain == counts[1] + sum(counts[x] for x in matched) + sum(counts[x]-1 for x in never)
    assert gain-sampled_gain == len(matched - set(used.values()))

    target = capacity(stock.values())
    stock_first = first_capacity(stock, target)
    augmented_first = first_capacity(stock | added, target)
    assert augmented_first <= stock_first <= cutoff
    return (idx, mode, len(stock), target, cutoff[0], len(additions)-len(added),
            len(added), counts[1], sum(counts[x] for x in matched), len(never),
            sampled_gain, gain, *stock_first, *augmented_first)


def main():
    stock = defaultdict(dict)
    for row in gzrows("capture/stored.tsv.gz"):
        idx, poly, pos, lp, lp2 = (int(row[k]) for k in ("idx","ordinal","pos","lp1","lp2"))
        assert lp >= 1 and lp2 == 1 and (poly,pos) not in stock[idx]
        stock[idx][poly,pos] = lp
    sample_ordinals = defaultdict(set)
    with (HERE / "truth/per_poly.tsv").open() as source:
        for row in csv.DictReader(source, delimiter="\t"):
            sample_ordinals[int(row["idx"])].add(int(row["ordinal"]))
    additions = defaultdict(dict)
    matched = defaultdict(set)
    visited = set()
    for row in gzrows("truth/eligible.tsv.gz"):
        idx, poly, pos, flags, lp = (int(row[k]) for k in ("idx","ordinal","pos","status","outside"))
        coord = (poly, pos)
        assert poly in sample_ordinals[idx]
        assert (idx,poly,pos) not in visited
        visited.add((idx,poly,pos))
        if coord in stock[idx]:
            assert flags & (4|8) and stock[idx][coord] == lp
            matched[idx].add(coord)
        else:
            assert not flags & (4|8|16)
            additions[idx,"all"][coord] = lp
            if not flags & 1:
                additions[idx,"front_only"][coord] = lp
    writer = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
    writer.writerow("idx mode stock_rows stock_J last_stock_poly excluded_after_last_stock added "
                    "added_full added_partial_with_stock_partner unique_exterior_labels_absent_from_stock "
                    "extra_J_sampled extra_J_full_stock stock_first_poly stock_first_pos "
                    "first_equal_capacity_poly first_equal_capacity_pos".split())
    for idx in sorted(stock):
        assert matched[idx] == {k for k in stock[idx] if k[0] in sample_ordinals[idx]}
        for mode in ("front_only","all"):
            writer.writerow(compare(idx, stock[idx], sample_ordinals[idx], additions[idx,mode],mode))


if __name__ == "__main__":
    main()
