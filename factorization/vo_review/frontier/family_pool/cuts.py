"""Exact certificates of cross-worker partial relations in eight fixed SIQS traces."""
import argparse
from collections import Counter, defaultdict
import csv
from dataclasses import dataclass
from itertools import zip_longest
from math import gcd
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from rank import Prefix, polynomial_inputs, read_tsv, validated_relations
from reliability import probability_rows


@dataclass
class Row:
    poly: int
    pos: int
    outside: int
    mask: int
    stored: bool
    root: int
    negative: int
    factors: list


class Kernel:
    """Pivot only on ordinary parity; carry the CRT tag, cut and row provenance."""
    def __init__(self):
        self.pivots = {}
        self.dependencies = []
        self.productive = False

    def add(self, mask, cut, support):
        while mask > 1:
            col = mask.bit_length() - 1
            if col not in self.pivots:
                self.pivots[col] = mask, cut, support
                return
            v, c, s = self.pivots[col]
            mask, cut, support = mask ^ v, cut ^ c, support ^ s
        self.dependencies.append((mask,cut,support))
        self.productive |= bool(mask)

    def cheapest_witness(self, site_masks):
        deps = iter(self.dependencies)
        neutral = []
        for tag, cut, support in deps:
            if tag:
                first_cut, first_support = cut, support
                break
            neutral.append((cut,support))
        for tag, cut, support in deps:
            neutral.append((cut ^ first_cut, support ^ first_support) if tag else (cut,support))
        if len(neutral) > 22:
            raise ValueError("exhaustive certificate exceeds the verification budget")
        cut, support = first_cut, first_support
        cuts = [cut]
        best = (cut.bit_count(), support.bit_count(), support)
        min_workers = sum(bool(support & m) for m in site_masks)
        for step in range(1, 1 << len(neutral)):
            # Consecutive reflected Gray-code masks flip bit v_2(step).
            dc, ds = neutral[(step & -step).bit_length()-1]
            cut, support = cut ^ dc, support ^ ds
            cuts.append(cut)
            best = min(best, (cut.bit_count(), support.bit_count(), support))
            min_workers = min(min_workers,sum(bool(support & m) for m in site_masks))
        if best[0] % 2:
            raise ValueError("odd number of cross-worker incidences")
        return best[0]//2, best[2], cuts, min_workers


def verify(rows, support, owner, labels, expected_links):
    n, p, q = labels
    x = 1
    columns, site_counts = Counter(), Counter()
    workers, negative = set(), 0
    while support:
        low = support & -support
        row = rows[low.bit_length()-1]
        support ^= low
        x = x*row.root % n
        negative += row.negative
        for prime, exponent in row.factors:
            columns[prime] += exponent
        site = owner[row.poly]
        workers.add(site)
        if row.outside > 1:
            site_counts[site,row.outside] += 1
    in_cut = sum(v % 2 for v in site_counts.values())
    if negative % 2 or any(v % 2 for v in columns.values()) or in_cut != 2*expected_links:
        raise ValueError("witness disagrees with the integer relation columns")
    y = 1
    for prime, exponent in columns.items():
        y = y*pow(prime,exponent//2,n) % n
    if (x*x-y*y) % n or {gcd(x-y,n), gcd(x+y,n)} != {p,q}:
        raise ValueError("square congruence failed exact factor check")
    return len(workers)


def experiment(idx, workers, mode, families, rows, labels, mask_cases=()):
    owner = [f % workers for f in families]
    queues = [[i for i,site in enumerate(owner) if site == w] for w in range(workers)]
    polys = [[] for _ in families]
    site_masks = [0]*workers
    for i, row in enumerate(rows):
        if mode == "all" or row.stored:
            polys[row.poly].append((i,row))
            site_masks[owner[row.poly]] |= 1 << i
    global_pool = Kernel()
    local_match = Prefix()
    private = [Prefix() for _ in queues]
    offset = max(r.mask.bit_length() for r in rows)
    sites, observed_sites = {}, {}
    work = 0
    record = None
    for tick, group in enumerate(zip_longest(*queues), 1):
        for site, poly in enumerate(group):
            if poly is None:
                continue
            work += 1
            for rid, row in polys[poly]:
                label = row.outside
                cut = 0
                if label > 1:
                    index = sites.setdefault((site,label),len(sites))
                    cut = 1 << index
                    observed_sites[label] = observed_sites.get(label,0) | (1 << site)
                if record is None:
                    global_pool.add(row.mask,cut,1 << rid)
                if local_match.first_productive is None:
                    local_match.add(row.mask | (cut << offset),label,tick)
                if private[site].first_productive is None:
                    private[site].add(row.mask,label,tick)
        if record is None and global_pool.productive:
            links, support, cuts, min_workers = global_pool.cheapest_witness(site_masks)
            used = verify(rows, support, owner, labels, links)
            probabilities, terms = probability_rows(idx,mode,workers,cuts,sites,mask_cases) if workers > 1 else ([], [])
            bridge_rank = sum(mask.bit_count()-1 for mask in observed_sites.values())
            record = [idx, mode, workers, tick, work, len(global_pool.dependencies), bridge_rank,
                      links, support.bit_count(), used, min_workers, format(support, "x")]
    if record is None:
        raise ValueError("no joint witness in the archive")
    solo = [cell.first_productive for cell in private if cell.first_productive is not None]
    return record + [local_match.first_productive or "", min(solo,default=""), max(map(len,queues))], probabilities, terms


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-masks",action="store_true",help="compare each sampled sharing event to the independent tick replay")
    check = parser.parse_args().check_masks
    masks = defaultdict(list)
    if check:
        for r in read_tsv(HERE / "thinning" / "calls.tsv.gz"):
            masks[int(r["idx"]),r["mode"],int(r["workers"])].append(r)
    output = []
    probabilities = []
    polynomials = []
    for panel, subdir in (("primary","complete"), ("confirmation","confirmation")):
        pfile = HERE.parent / (panel + "_polynomials.tsv.gz")
        efile = HERE.parent / "truth" / subdir / "eligible.tsv.gz"
        labels, polys = polynomial_inputs(pfile)
        families, rows = {}, {}
        for r in read_tsv(pfile):
            idx, ordinal = int(r["idx"]), int(r["ordinal"])
            seq = families.setdefault(idx,[])
            if ordinal != len(seq):
                raise ValueError("polynomial index mismatch")
            seq.append(int(r["family"]))
        for idx,poly,pos,outside,mask,keep,root,negative,factors in validated_relations(labels, polys, efile):
            rows.setdefault(idx,[]).append(Row(poly,pos,outside,mask,keep[0],root,negative,factors))
        for idx in sorted(rows):
            for mode in ("stored","all"):
                for workers in (1,2,4):
                    cases = masks[idx,mode,workers]
                    if check and workers > 1 and len(cases) != 98:
                        raise ValueError("incomplete sampling for input/worker count")
                    record, rates, terms = experiment(idx,workers,mode,families[idx],rows[idx],labels[idx],cases)
                    output.append(record)
                    probabilities.extend(rates)
                    polynomials.extend(terms)
    writer = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
    writer.writerow(("idx","mode","workers","joint_tick","polys_visited","ordinary_nullity",
                     "available_bridge_rank","min_cross_worker_pairs","witness_rows","witness_workers",
                     "min_workers","witness_hex","first_with_local_pairs","first_solo","last_archived_tick"))
    writer.writerows(output)
    with (HERE / "reliability.tsv").open("w",newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(("idx","mode","workers","productive_dependencies","min_labels","max_labels",
                    "mandatory_labels","possible_labels","share_probability","earliest_probability",
                    "numerator","denominator"))
        w.writerows(probabilities)
    with (HERE / "polynomial.tsv").open("w",newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(("idx","mode","workers","degree","coefficient"))
        w.writerows(polynomials)


if __name__ == "__main__":
    main()
