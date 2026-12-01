"""Exact release ticks in fixed archives with partially shared exterior labels."""
import csv
import gzip
from hashlib import sha256
from itertools import zip_longest
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
FRONTIER = HERE.parent.parent
sys.path.insert(0, str(FRONTIER))
from rank import polynomial_inputs, read_tsv, validated_relations

# Numerators over 8. Endpoints have a single deterministic mask.
FRACTIONS = (0, 4, 6, 7, 8)
SEEDS = range(32)


def archived():
    for prefix, contents in (("primary", "complete"), ("confirmation", "confirmation")):
        file = FRONTIER / (prefix + "_polynomials.tsv.gz")
        labels, polys = polynomial_inputs(file)
        families = {}
        for row in read_tsv(file):
            f = families.setdefault(int(row['idx']), [])
            if len(f) != int(row['ordinal']):
                raise ValueError('nonconsecutive polynomial ordinal')
            f.append(int(row['family']))
        base = {idx: {-1: 1} for idx in families}
        exterior = {idx: set() for idx in families}
        grouped = {idx: [[] for _ in fam] for idx, fam in families.items()}
        raw = FRONTIER / 'truth' / contents / 'eligible.tsv.gz'
        for idx, poly, _, ext, orig, keep, _, neg, factors in validated_relations(labels, polys, raw):
            col = base[idx]
            mask = (orig & 1) | (neg << 1)
            if ext > 1:
                exterior[idx].add(ext)
            for prime, exponent in factors:
                if prime != ext and exponent % 2:
                    mask |= 1 << col.setdefault(prime, len(col)+1)
            grouped[idx][poly].append((mask, ext, keep[0]))
        for idx, fam in families.items():
            if exterior[idx].intersection(base[idx]):
                raise ValueError('an exterior label also appears in the base parity columns')
            yield idx, fam, grouped[idx], exterior[idx], len(base[idx])+1


def schedule(families, rows, workers, mode):
    local = [[p for p,f in enumerate(families) if f % workers == owner] for owner in range(workers)]
    ticks = []
    for group in zip_longest(*local):
        step = []
        for owner, poly in enumerate(group):
            if poly is not None:
                for mask, ext, stored in rows[poly]:
                    if stored or mode == 'all':
                        step.append((mask, ext, owner))
        ticks.append(step)
    return ticks


def productive(ticks, share, workers, size):
    # Store one anchor for each exterior bucket. XORing a subsequent row
    # against it produces a basis of all locally or globally pairable rows.
    matches = [{} for _ in range(workers + 1)]
    basis = [0]*size
    for tick, step in enumerate(ticks, 1):
        for mask, ext, owner in step:
            if ext > 1:
                bucket = matches[workers if ext in share else owner]
                cached = bucket.get(ext)
                if cached is None:
                    bucket[ext] = mask
                    continue
                mask ^= cached
            while mask > 1:
                col = mask.bit_length()-1
                pivot = basis[col]
                if not pivot:
                    basis[col] = mask
                    break
                mask ^= pivot
            if mask == 1:
                return tick
    return None


def sample_bins(primes, seed):
    return {p: sha256(f'vo-archive-thinning-v1/{seed}/{p}'.encode('ascii')).digest()[0] >> 5
            for p in primes}


def main():
    ref = {(int(r['idx']),r['mode'],int(r['workers'])):r for r in read_tsv(HERE.parent/'cuts.tsv')}
    observations = []
    for idx, fam, rows, exts, size in archived():
        bins = [sample_bins(exts, seed) for seed in SEEDS]
        for workers in (2,4):
            for mode in ('stored','all'):
                ticks = schedule(fam, rows, workers, mode)
                record = ref[idx,mode,workers]
                earliest = int(record['joint_tick'])
                end = len(ticks)
                local_first = int(record['first_with_local_pairs']) if record['first_with_local_pairs'] else None
                if end != int(record['last_archived_tick']):
                    raise ValueError('archive lengths differ')
                extremes = {0:productive(ticks,set(),workers,size), 8:productive(ticks,exts,workers,size)}
                if extremes != {0:local_first, 8:earliest}:
                    raise ValueError('shared or local endpoint differs from archive')
                for seed, labels in enumerate(bins):
                    last = end+1
                    for frac in FRACTIONS:
                        if frac in extremes:
                            first = extremes[frac]
                        else:
                            first = productive(ticks,{p for p,b in labels.items() if b<frac}, workers,size)
                        value = first if first is not None else end+1
                        if not earliest<=value<=last:
                            raise ValueError('nested streaming support violated')
                        last = value
                        if seed and frac in extremes:
                            continue
                        observations.append((idx,mode,workers,frac,seed if frac not in extremes else '',
                                             earliest,end,first,first-earliest if first is not None else None))
    with gzip.open(HERE/'calls.tsv.gz','wt',newline='') as f:
        w = csv.writer(f,delimiter='\t',lineterminator='\n')
        w.writerow(('idx','mode','workers','eighths_shared','seed','full_tick','final_tick','productive_tick','excess_ticks'))
        w.writerows(observations)
    with (HERE/'summary.tsv').open('w',newline='') as f:
        w = csv.writer(f,delimiter='\t',lineterminator='\n')
        w.writerow(('mode','workers','eighths_shared','fixture_masks','productive','censored','same_tick',
                    'median_extra_ticks_on_success','max_extra_ticks_on_success','min_successes_per_input','max_successes_per_input'))
        for mode in ('stored','all'):
            for workers in (2,4):
                for frac in FRACTIONS:
                    subset = [r for r in observations if r[1:4] == (mode,workers,frac)]
                    extra = [r[-1] for r in subset if r[-1] is not None]
                    per_input = [sum(r[0]==i and r[-1] is not None for r in subset) for i in range(8)]
                    w.writerow((mode,workers,frac,len(subset),len(extra),len(subset)-len(extra),extra.count(0),
                                median(extra) if extra else None,max(extra,default=None),min(per_input),max(per_input)))


if __name__=='__main__':
    main()
