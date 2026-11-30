"""Cross-check exact worker deadlines by exhaustive assignments on small inputs."""
from itertools import chain, product
from random import Random

from frontier import Polynomial, Row
from parallel_prefix import feasible_prefix, fits


def oracle(families, widths, workers):
    attainable = {}
    optimal = None
    for take in product(*(range(len(f)+1) for f in families)):
        jobs = [i for i,k in enumerate(take) for _ in range(k)]
        best = sum(widths[i] for i in jobs)
        for assignment in product(range(workers),repeat=len(jobs)):
            loads = [0]*workers
            for i,j in zip(jobs,assignment):
                loads[j] += widths[i]
            best = min(best,max(loads))
        attainable[take] = best
        sums = {0}
        for family,k in zip(families,take):
            for row in chain.from_iterable(p.rows for p in family[:k]):
                sums.update({a^row.vector for a in sums})
        if 1 in sums:
            optimal = min(best,optimal) if optimal is not None else best
    return attainable,optimal


def main():
    rng = Random(317891)
    boxes = queries = mixed = 0
    for _ in range(60):
        widths = [rng.randrange(1,6) for _ in range(4)]
        families = [[Polynomial(w,[Row(rng.randrange(1,32),1,1,0) for _ in range(rng.randrange(1,4))])
                     for _ in range(rng.randrange(1,3))] for w in widths]
        for workers in (2,3):
            attainable,optimum = oracle(families,widths,workers)
            for prefix,t in attainable.items():
                assert fits(prefix,widths,workers,t)
                if t:
                    assert not fits(prefix,widths,workers,t-1)
                boxes += 1
            limit = max(attainable.values())
            for t in range(limit+1):
                found,_ = feasible_prefix(families,widths,workers,t,True)
                assert bool(found) == (optimum is not None and optimum <= t)
                if found:
                    assert attainable[found] <= t
                    mixed += sum(k>0 for k in found)>1
                queries += 1
    assert mixed > 0
    print(f"Exhaustive assignments checked {boxes} prefix packings and {queries} deadlines.")


if __name__ == "__main__":
    main()
