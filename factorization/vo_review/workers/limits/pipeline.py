"""Exact scheduling arithmetic on the eight archived 200-bit polynomial traces."""
from collections import defaultdict
import csv
from fractions import Fraction
import gzip
from pathlib import Path

HERE = Path(__file__).resolve().parent
TRACE = HERE.parents[1] / "wide_residual" / "trace"


def read(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt") as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def count(field):
    return 0 if field == "-" else 1 + field.count(",")


def ordered_time(units, produce, per_event, slots):
    """Time with a slot reserved from producer start through consumer completion."""
    complete_producer = complete_consumer = 0
    releases = [0] * slots if slots else None
    for i, n in enumerate(units):
        if releases is not None:
            complete_producer = max(complete_producer, releases[i % slots])
        complete_producer += produce
        complete_consumer = max(complete_consumer, complete_producer) + per_event * n
        if releases is not None:
            releases[i % slots] = complete_consumer
    return complete_consumer


def lower_time(units, produce, per_event):
    """Unlimited slots, cross-check via all cuts in the precedence graph."""
    suffix = sum(units)
    best = 0
    for k, n in enumerate(units, start=1):
        best = max(best, k * produce + suffix * per_event)
        suffix -= n
    return best


def least_slots(units, produce, per_event, target):
    """Fewest simultaneous slots admitting the best unrestricted finish time."""
    lo, hi = 0, 1
    while ordered_time(units, produce, per_event, hi) > target:
        lo, hi = hi, 2 * hi
    while lo + 1 < hi:
        n = (lo + hi) // 2
        if ordered_time(units, produce, per_event, n) == target:
            hi = n
        else:
            lo = n
    return hi


def envelope(units):
    """Minimize the normalized unlimited-slot finish time over all phase weights."""
    total_events, polys = sum(units), len(units)
    lines, suffix = [], 0
    for k in range(polys, 0, -1):
        suffix += units[k-1]
        intercept = k * total_events
        slope = suffix * polys - intercept
        while lines:
            m, a, start_num, start_den = lines[-1]
            n, d = a-intercept, slope-m
            assert d > 0
            if len(lines) == 1 or n * start_den > start_num * d:
                break
            lines.pop()
        else:
            n, d = 0, 1
        lines.append((slope, intercept, n, d))
    for m, a, n, d in lines:
        if m >= 0 and n <= d:
            t = Fraction(n, d)
            normalized = (a + m*t) / (polys * total_events)
            assert 0 <= t <= 1 and Fraction(1,2) <= normalized <= 1
            return t, 1 / normalized
    return Fraction(1), Fraction(1)


def experiment(idx, trace, meta):
    families = defaultdict(list)
    for ordinal, row in enumerate(trace):
        assert int(row["ordinal"]) == ordinal
        family = families[int(row["family"])]
        assert int(row["sibling"]) == len(family)
        family.append((count(row["candidates"]), count(row["visited"])))
    grouped = list(families.values())
    assert list(families) == list(range(len(families)))
    assert all(len(f)==256 for f in grouped[:-1]) and 0 < len(grouped[-1]) <= 256
    pairs = [entry for family in grouped for entry in family]
    polys = len(pairs)
    assert polys == int(meta["polys"])
    assert sum(c for c,_ in pairs) == int(meta["cands"])
    assert sum(count(row["survivors"]) for row in trace)==int(meta["surv_cands"])
    assert all(c>=v>=0 for c,v in pairs)
    n_with_candidates = sum(bool(c) for c,v in pairs)
    n_with_visits = sum(bool(v) for c,v in pairs)
    memory = dict(idx=idx,polys=polys,families=len(grouped),
                  last_family_polys=len(grouped[-1]),
                  raw=sum(c for c,v in pairs),visited=sum(v for c,v in pairs),
                  polys_with_raw=n_with_candidates,polys_with_visit=n_with_visits,
                  max_raw=max(c for c,v in pairs),max_visited=max(v for c,v in pairs),
                  score_and_roots_per_slot=int(meta["w"])+8*int(meta["f"]),
                  all_root_copy_bytes=8*int(meta["f"])*polys)
    results, optima = [], []
    for pos, mode in enumerate(("highbit_candidates","visited_survivors")):
        events = [r[pos] for r in pairs]
        t, ceiling = envelope(events)
        optima.append(dict(idx=idx,events=mode,optimal_consumer_share=str(t),
                           unlimited_ceiling_exact=str(ceiling),unlimited_ceiling=round(float(ceiling),7)))
        for numerator,denominator in ((1,3),(1,1),(3,1)):
            producer, per_event = sum(events)*denominator,polys*numerator
            serial = polys*producer+sum(events)*per_event
            ideal = lower_time(events, producer, per_event)
            assert ideal == ordered_time(events,producer,per_event,None)
            assert Fraction(serial, ideal) <= ceiling
            scales = {}
            for b in (1,2,4,8,16,32):
                result=ordered_time(events,producer,per_event,b)
                scales[b]=result
                assert result>=ideal
            assert scales[1]==serial and all(scales[b//2]>=scales[b] for b in (2,4,8,16,32))
            best_slots = least_slots(events,producer,per_event,ideal)
            if best_slots > 1: assert ordered_time(events,producer,per_event,best_slots-1)>ideal
            drained2 = sum(ordered_time([r[pos] for r in family],producer,per_event,2)
                           for family in grouped)
            assert drained2 >= scales[2]
            stats = dict(idx=idx,events=mode,consumer_to_producer=f"{numerator}/{denominator}",
                         serial_ticks=serial,unlimited_ticks=ideal,min_slots=best_slots,
                         drained_2_ticks=drained2,
                         drained_2_speed=round(serial/drained2,7),
                         unlimited_speed=round(serial/ideal,7))
            for b,duration in scales.items():
                stats[f"slot{b}_ticks"]=duration
                stats[f"slot{b}_speed"]=round(serial/duration,7)
            results.append(stats)
    return memory,results,optima


def save(name, rows):
    with (HERE/name).open("w") as f:
        wr=csv.DictWriter(f, list(rows[0]), delimiter="\t", lineterminator="\n")
        wr.writeheader()
        wr.writerows(rows)


def sanity():
    for v in ([1], [0,2], [1,4,0,3], [0,0,3,1,0], [5,0,0,0,0]):
        t, ceiling=envelope(v)
        p,b=len(v),sum(v)
        weights={Fraction(i,100) for i in range(101)} | {t}
        for x in weights:
            produce,per_event=(x.denominator-x.numerator)*b,x.numerator*p
            span=ordered_time(v,produce,per_event,None)
            assert span==lower_time(v,produce,per_event)
            assert Fraction(p*produce+b*per_event,span)<=ceiling
    assert lower_time([3,0,2],4,6)==34


if __name__=="__main__":
    sanity()
    memory,results,optima=[],[],[]
    for idx,meta in enumerate(read(TRACE/"meta.tsv")):
        assert idx == int(meta["idx"])
        m, r, o = experiment(idx,read(TRACE/f"rows-{idx}.tsv.gz"),meta)
        memory.append(m); results.extend(r); optima.extend(o)
    assert len(memory)==8 and len(results)==48 and len(optima)==16
    save("traces.tsv",memory);save("slots.tsv",results);save("envelope.tsv",optima)
    print("Verified archived schedules for eight fixtures.")
