"""Recover exact signed squares from the chronological all-position relation graph."""
import argparse
import csv
from collections import Counter
from functools import cache
from math import gcd, isqrt
from pathlib import Path

LIMIT = 1 << 20
METHODS = ("opaque", "one", "two", "anchor4", "anchor16", "native_two",
           "retained_anchor4", "retained_anchor16")
FIELDS = ("seed id bits n_hex method first_factor_poly first_factor_index factor cofactor "
          "positions_to_factor admitted_to_factor cycles_to_factor nullity_to_factor "
          "polynomials positions admitted full single square double opaque_only").split()


@cache
def anchors(nk, largest):
    found = []
    t = largest + 1
    while len(found) < 16:
        if all(t % p for p in range(2, isqrt(t)+1)) and pow(nk % t, (t-1)//2, t) == 1:
            found.append(t)
        t += 1
    return tuple(found)


class Relation:
    __slots__ = ("y", "rhs", "r", "base", "mask")

    def __init__(self, y, rhs, r, base):
        self.y, self.rhs, self.r, self.base = y, rhs, r, base
        self.mask = None

    def parity(self, columns):
        if self.mask is not None:
            return self.mask
        v, rest = divmod(abs(self.rhs), self.r)
        if rest:
            raise ArithmeticError("residual does not divide signed norm")
        mask = int(self.rhs < 0)
        for p in self.base:
            if v == 1:
                break
            if not v % p:
                bit = 1 << columns[p]
                while not v % p:
                    mask ^= bit
                    v //= p
        if v != 1:
            raise ArithmeticError("base does not fully explain the remaining norm")
        self.mask = mask
        return mask


class Forest:
    """Union by size. A potential stores source edge indices modulo two."""
    def __init__(self):
        self.parent = {}
        self.size = {}
        self.path = {}

    def root_path(self, v):
        if v not in self.parent:
            self.parent[v] = v
            self.size[v] = 1
            self.path[v] = frozenset()
        root = v
        path = self.path[v]
        while self.parent[root] != root:
            root = self.parent[root]
            path = path ^ self.path[root]
        self.parent[v], self.path[v] = root, path
        return root, path

    def cycle(self, p, q, edge):
        if p == q:
            return (edge,)
        u, a = self.root_path(p)
        v, b = self.root_path(q)
        path = a ^ b ^ {edge}
        if u == v:
            return path
        if self.size[u] < self.size[v]:
            u, v = v, u
        self.parent[v] = u
        self.path[v] = path
        self.size[u] += self.size[v]
        return ()


class FactorGraph:
    def __init__(self, n):
        self.n = n
        self.forest = Forest()
        self.pivots = {}
        self.rows = []
        self.cycles = []
        self.nullity = 0
        self.counts = Counter()
        self.solution = None

    def add(self, row, p, q, kind, poly, index, position, columns):
        self.counts[kind] += 1
        if self.solution is not None:
            return
        edge = len(self.rows)
        self.rows.append(row)
        d = gcd(row.y, self.n)
        if d != 1:
            if d == self.n:
                raise ArithmeticError("zero residue y encountered")
            self.save(poly,index,position,d)
            return
        cycle = self.forest.cycle(p,q,edge)
        if not cycle:
            return
        mask = 0
        for j in cycle:
            mask ^= self.rows[j].parity(columns)
        source = 1 << len(self.cycles)
        self.cycles.append(cycle)
        while mask:
            top = mask.bit_length()-1
            pivot = self.pivots.get(top)
            if pivot is None:
                self.pivots[top] = mask, source
                return
            mask ^= pivot[0]
            source ^= pivot[1]
        self.nullity += 1
        edges = set()
        while source:
            bit = source & -source
            edges.symmetric_difference_update(self.cycles[bit.bit_length()-1])
            source ^= bit
        x = v = 1
        for j in edges:
            r = self.rows[j]
            x = x*r.y % self.n
            v *= r.rhs
        if v <= 0:
            raise ArithmeticError("nonpositive square")
        z = isqrt(v)
        if z*z != v or (x*x-z*z) % self.n:
            raise ArithmeticError("invalid square congruence")
        for s in (x-z,x+z):
            d = gcd(s, self.n)
            if 1 < d < self.n:
                self.save(poly,index,position,d)
                return

    def save(self, poly, index, position, d):
        q,r = divmod(self.n,d)
        if r or min(d,q)<=1:
            raise ArithmeticError("bad recovered factors")
        self.solution = poly,index,min(d,q),max(d,q),position,len(self.rows),len(self.cycles),self.nullity
        self.forest = None
        self.rows.clear()
        self.pivots.clear()
        self.cycles.clear()


def native_retained(raw):
    current = None
    for line in raw:
        tag,*v = line.split()
        if tag == "P":
            if current is not None:
                yield current
            current = {}
        elif tag == "K":
            i,r = map(int,v)
            if i in current:
                raise ValueError("duplicate retained position")
            current[i] = r
        elif tag == "Z":
            if current is not None:
                yield current
            current = None


def run(stream, geometry, retained_stream, dest):
    w = csv.writer(dest, delimiter="\t", lineterminator="\n")
    w.writerow(FIELDS)
    selected_rows = iter(csv.DictReader(geometry,delimiter="\t")) if geometry else None
    retained_rows = native_retained(retained_stream) if retained_stream else None
    methods = METHODS if geometry else METHODS[:5]
    for line in stream:
        t,*v = line.split()
        if t == "I":
            seed, ident, bits = map(int,v[:3])
            hx = v[3]
            n = int(hx,16)
            graphs = {name:FactorGraph(n) for name in methods}
            cols = {}
            poly = pos = length = 0
            previous_base = None
        elif t == "P":
            pos += length
            poly += 1
            length,disp,a,b,k,ev,pmax,*base = map(int,v)
            base = tuple(sorted(base))
            if previous_base is None:
                cols.update({p:j+1 for j,p in enumerate(base)})
                previous_base = base
            if previous_base != base:
                raise ValueError("graph assumes a fixed base per input")
            sel,retained = set(),{}
            if selected_rows is not None:
                g = next(selected_rows)
                if (int(g["seed"]),int(g["id"]),int(g["poly"]),int(g["length"]),
                    int(g["a"]),int(g["b"]),int(g["k"])) != (seed,ident,poly,length,a,b,k):
                    raise ValueError("unaligned native-selected geometry")
                sel = {int(i) for i in g["selected"].split(",") if i}
                if len(sel) != ev:
                    raise ValueError("native survivor count disagreement")
                retained = next(retained_rows)
                if not set(retained) <= sel:
                    raise ValueError("retained outside native selected positions")
            anc = anchors(k*n,max(base))
            a4,a16 = set(anc[:4]),set(anc)
            last = -1
            old = count = 0
        elif t == "R":
            i,r,p,q = map(int,v)
            if i <= last or i >= length or (p and (p*q!=r or not 1<=p<=q<LIMIT)):
                raise ValueError("invalid chronological relation")
            last = i
            count += 1
            opaque = r==1 or pmax<r<LIMIT
            old += opaque
            y = a*(i-disp)+b
            row = Relation(y, y*y-k*n, r, base)
            kind = "opaque_only" if not p else ("full" if q==1 else "single" if p==1
                    else "square" if p==q else "double")
            args = (kind,poly,i,pos+i+1,cols)
            if opaque:
                graphs["opaque"].add(row,1,r,*args)
            is_retained = i in retained
            if is_retained and (retained.pop(i) != r or p != 1):
                raise ArithmeticError("native retained residual is not the same full/prime label")
            if p:
                if geometry and (is_retained or p in a4 or q in a4):
                    graphs["retained_anchor4"].add(row,p,q,*args)
                if geometry and (is_retained or p in a16 or q in a16):
                    graphs["retained_anchor16"].add(row,p,q,*args)
                graphs["two"].add(row,p,q,*args)
                if i in sel:
                    graphs["native_two"].add(row,p,q,*args)
                if p==1:
                    graphs["one"].add(row,p,q,*args)
                if p==1 or p in a4 or q in a4:
                    graphs["anchor4"].add(row,p,q,*args)
                if p==1 or p in a16 or q in a16:
                    graphs["anchor16"].add(row,p,q,*args)
        elif t == "C":
            if retained or tuple(map(int,v)) != (length,old,count):
                raise ValueError("per-polynomial count disagreement")
        elif t == "Z":
            total = pos+length
            for name, graph in graphs.items():
                result = graph.solution or (0,-1,0,0,0,0,0,0)
                kinds = ("full","single","square","double","opaque_only")
                w.writerow([seed,ident,bits,hx,name,*result,poly,total,
                            sum(graph.counts.values()),*[graph.counts[c] for c in kinds]])
        else:
            raise ValueError(t)
    if selected_rows is not None and (next(selected_rows,None) is not None or next(retained_rows,None) is not None):
        raise ValueError("unconsumed native geometry")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("relations",type=Path)
    ap.add_argument("output",type=Path)
    ap.add_argument("--native",type=Path,nargs=2,metavar=("GEOMETRY","TRACE"),
                    help="also replay policies using native selected/retained positions")
    o = ap.parse_args()
    with o.relations.open() as src, o.output.open("w") as dest:
        if o.native:
            with o.native[0].open() as geo, o.native[1].open() as kept:
                run(src,geo,kept,dest)
        else:
            run(src,None,None,dest)
