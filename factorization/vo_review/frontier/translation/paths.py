"""Certify attainable and upper bounds for whole-row reuse in any sibling order."""
import csv
import gzip
from collections import defaultdict
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent


class Components:
    def __init__(self, n):
        self.parent = list(range(n))

    def find(self, node):
        while self.parent[node] != node:
            self.parent[node] = self.parent[self.parent[node]]
            node = self.parent[node]
        return node

    def link(self, i, j):
        i, j = self.find(i), self.find(j)
        if i == j:
            return False
        self.parent[j] = i
        return True


def constructive(n, weights, edges):
    group = Components(n)
    nbr = [[] for _ in range(n)]
    for _, i, j in edges:
        if len(nbr[i]) < 2 and len(nbr[j]) < 2 and group.link(i, j):
            nbr[i].append(j)
            nbr[j].append(i)
    path = [next(i for i, v in enumerate(nbr) if len(v) == 1)]
    while len(path) < n:
        last = path[-2] if len(path) > 1 else None
        path.append(next(i for i in nbr[path[-1]] if i != last))
    def edge(i, j):
        return 0 if i is None or j is None else weights[i][j]
    # Reverse a contiguous segment, including a prefix or suffix when useful.
    while True:
        gain, best = 0, None
        for a in range(n-1):
            for b in range(a+1,n):
                left = path[a-1] if a else None
                right = path[b+1] if b+1<n else None
                delta = (edge(left,path[b])+edge(path[a],right)
                         -edge(left,path[a])-edge(path[b],right))
                if delta > gain:
                    gain, best = delta, (a,b)
        if best is None:
            return path
        a,b = best
        path[a:b+1] = reversed(path[a:b+1])


def tree_bound(n, edges, potentials):
    # Remove an auxiliary vertex from any Hamilton cycle. The remainder must
    # be a spanning tree, with two distinct vertices joined to the auxiliary.
    tree = Components(n)
    degree = [0]*n
    value = -2*sum(potentials)
    modified = sorted(((w+potentials[i]+potentials[j],i,j) for w,i,j in edges),reverse=True)
    count = 0
    for w,i,j in modified:
        if tree.link(i,j):
            value += w
            degree[i] += 1
            degree[j] += 1
            count += 1
            if count == n-1:
                break
    for i in sorted(range(n),key=potentials.__getitem__,reverse=True)[:2]:
        value += potentials[i]
        degree[i] += 1
    return value, [d-2 for d in degree]


def verify_tree_potential(weights, potentials):
    # Independent maximum spanning tree calculation by Prim's algorithm.
    n = len(weights)
    joined = {0}
    distance = [weights[0][j]+potentials[0]+potentials[j] for j in range(n)]
    tree_weight = 0
    for _ in range(n-1):
        j = max((v for v in range(n) if v not in joined),key=distance.__getitem__)
        tree_weight += distance[j]
        joined.add(j)
        for v in range(n):
            if v not in joined:
                distance[v] = max(distance[v],weights[j][v]+potentials[j]+potentials[v])
    return tree_weight + sum(sorted(potentials)[-2:]) - 2*sum(potentials)


def solve(identities, pairs):
    n = len(identities)
    if n == 1:
        assert not pairs
        return 0,0,0,identities,[0]
    local = {s:i for i,s in enumerate(identities)}
    assert len(pairs) == n*(n-1)//2
    weights = [[0]*n for _ in range(n)]
    for (a,b), (t,r) in pairs.items():
        i,j = local[a],local[b]
        weights[i][j] = weights[j][i] = max(t,r)
    edges = sorted(((weights[i][j],i,j) for i in range(n) for j in range(i+1,n)),reverse=True)
    path = constructive(n,weights,edges)
    value = lambda order: sum(weights[i][j] for i,j in zip(order,order[1:]))
    best = max((list(range(n)),path),key=value)
    lower = value(best)
    potentials = [0]*n
    upper, _ = tree_bound(n,edges,potentials)
    witness = potentials.copy()
    for _ in range(48):
        bound, grad = tree_bound(n,edges,potentials)
        assert bound >= lower
        if bound < upper:
            upper, witness = bound, potentials.copy()
        if upper == lower or not any(grad):
            break
        step = max(1,(bound-lower)//sum(g*g for g in grad))
        potentials = [v-step*g for v,g in zip(potentials,grad)]
    assert verify_tree_potential(weights,witness) == upper and sorted(best) == list(range(n))
    return value(list(range(n))),lower,upper,[identities[i] for i in best],witness


def read(name):
    with gzip.open(HERE/"oracle"/name,"rt") as f:
        for row in csv.DictReader(f,delimiter="\t"):
            yield {k:int(v) for k,v in row.items()}


def main():
    polys = defaultdict(dict)
    for row in read("polynomials.tsv.gz"):
        key = row["idx"],row["family"]
        polys[key][row["ordinal"]] = row
    groups = defaultdict(dict)
    for row in read("siblings.tsv.gz"):
        group = groups[row["idx"],row["family"]]
        key = row["source"],row["target"]
        assert key[0]<key[1] and key not in group
        group[key] = row["best_translation"],row["best_reflection"]
    out = csv.writer(sys.stdout,delimiter="\t",lineterminator="\n")
    out.writerow(["idx","family","polynomials","marks","published_order_with_reflection",
                  "feasible_marks","upper_marks","path_ordinals","vertex_potentials"])
    for key,family in sorted(polys.items()):
        ids = sorted(family)
        assert len(ids)==ids[-1]-ids[0]+1
        pairs = groups.pop(key,{})
        for a,b in zip(ids,ids[1:]):
            assert pairs[a,b][0] == family[b]["shared_full"]
        gray,lo,hi,path,pi = solve(ids,pairs)
        marks = sum(r["all_marks"] for r in family.values())
        assert 0 <= gray <= lo <= hi <= marks
        out.writerow([*key,len(ids),marks,gray,lo,hi,",".join(map(str,path)),",".join(map(str,pi))])
    assert not groups


if __name__ == "__main__":
    main()
