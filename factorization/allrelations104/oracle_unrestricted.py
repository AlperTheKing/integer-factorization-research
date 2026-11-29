"""Exact earliest square dependency from consecutive, completely factored MPQS positions."""
import argparse
import csv
from collections import deque
from dataclasses import dataclass
from math import gcd, isqrt
from pathlib import Path

from oracle_replay import Relation


@dataclass
class Polynomial:
    start: int
    length: int
    displacement: int
    a: int
    b: int
    k: int

    def y(self, i):
        return self.a*(i-self.displacement)+self.b


def peel(outside):
    """A singleton in the full supplied prefix cannot contribute to any shorter prefix."""
    incidence = {}
    for idx,atoms in enumerate(outside):
        for p in atoms:
            entry = incidence.get(p)
            if entry is None:
                incidence[p] = [1,idx]
            else:
                entry[0] += 1
                entry[1] ^= idx
    queue = deque(val[1] for val in incidence.values() if val[0]==1)
    alive = bytearray([1])*len(outside)
    while queue:
        idx = queue.popleft()
        if not alive[idx]:
            continue
        alive[idx] = 0
        for p in outside[idx]:
            val = incidence[p]
            val[0] -= 1
            val[1] ^= idx
            if val[0]==1:
                queue.append(val[1])
    return alive


def recover(n, core, source):
    y = product = 1
    support = []
    while source:
        bit = source & -source
        poly,i,row = core[bit.bit_length()-1]
        support.append((poly,i))
        y = y*row.y % n
        product *= row.rhs
        source ^= bit
    if product <= 0:
        raise ArithmeticError("nonpositive alleged square")
    z = isqrt(product)
    if z*z != product or (y*y-z*z) % n:
        raise ArithmeticError("invalid fully factored square dependency")
    for diff in (y-z,y+z):
        f = gcd(diff,n)
        if 1 < f < n:
            return f,support
    return 0,None


def solve(n, shapes, base, residues, outside, direct):
    alive = peel(outside)
    core = []
    basis = {}
    cols = {p:j+1 for j,p in enumerate(base)}
    nullity = 0
    for poly,g in enumerate(shapes,1):
        for i in range(min(g.length,len(alive)-g.start)):
            idx = g.start+i
            if direct and idx==direct[0]:
                return poly,i,direct[1],index_summary(alive,idx,core,basis,nullity),[(poly,i)],"left-gcd"
            if not alive[idx]:
                continue
            y = g.y(i)
            row = Relation(y,y*y-g.k*n,residues[idx],base)
            mask = row.parity(cols)
            for p in outside[idx]:
                mask ^= 1 << cols.setdefault(p,len(cols)+1)
            src = 1 << len(core)
            core.append((poly,i,row))
            while mask:
                top = mask.bit_length()-1
                pivot = basis.get(top)
                if pivot is None:
                    basis[top] = mask,src
                    break
                mask ^= pivot[0]
                src ^= pivot[1]
            else:
                nullity += 1
                f,support = recover(n,core,src)
                if f:
                    return poly,i,f,index_summary(alive,idx,core,basis,nullity),support,"dependency"
    raise ArithmeticError("bounded witness not recovered in unrestricted superset")


def index_summary(alive, idx, core, basis, nullity):
    return idx+1,len(alive),sum(alive),len(core),len(basis),nullity


def inputs(stream, cutoffs, labels):
    encountered = set()
    for line in stream:
        t,*v = line.split()
        if t=="I":
            if v[3] in encountered:
                raise ValueError("duplicate modulus")
            seed,ident,bits=map(int,v[:3]); hx=v[3]; n=int(hx,16)
            expected = cutoffs[hx]
            shapes = []
            residues,outside = [],[]
            direct = None
            encountered.add(hx)
        elif t=="P":
            length,disp,a,b,k,ev,pmax,*fb=map(int,v)
            if shapes and len(residues)!=shapes[-1].start+shapes[-1].length:
                raise ValueError("omitted positions before another polynomial")
            base = tuple(sorted(fb))
            if not shapes:
                base0=base
                base_set=set(base)
            elif base!=base0:
                raise ValueError("varying base within input")
            g=Polynomial(len(residues),length,disp,a,b,k)
            shapes.append(g)
        elif t=="U":
            i,*pairs=map(int,v)
            if i!=len(residues)-g.start or i>=g.length or len(pairs)%2:
                raise ValueError("nonconsecutive lattice index or invalid atom list")
            residual=1
            odd=[]
            last=1
            for p,e in zip(pairs[::2],pairs[1::2]):
                if p<=last or e<=0 or p in base_set:
                    raise ValueError("invalid large-prime exponent or ordering")
                residual *= p**e
                if e%2:
                    odd.append(p)
                last=p
            y=g.y(i)
            if (y*y-g.k*n)%(g.a*residual):
                raise ValueError("residual does not divide unscaled Q")
            d=gcd(y,n)
            if d!=1:
                if d==n:
                    raise ArithmeticError("zero left side modulo the synthetic modulus")
                if direct is None:
                    direct=len(residues),d
            residues.append(residual)
            outside.append(tuple(odd))
        elif t=="Z":
            last_i=len(residues)-1-g.start
            if (len(shapes),last_i,len(residues))!=expected:
                raise ValueError("unrestricted source does not end at prescribed bounded witness")
            poly,i,f,stats,support,reason=solve(n,shapes,base,residues,outside,direct)
            other,r=divmod(n,f)
            if r or sorted((f,other))!=labels[hx]:
                raise ValueError("recovered factor pair disagrees with public manifest")
            yield [seed,ident,bits,hx,expected[0],expected[1],poly,i,min(f,other),max(f,other),
                   *stats,len(support),reason,",".join(f"{p}:{j}" for p,j in support)]
        else:
            raise ValueError(t)
    if encountered!=set(cutoffs):
        raise ValueError("missing input")


FIELDS = ("seed id bits n_hex bounded_poly bounded_index first_factor_poly first_factor_index factor "
          "cofactor positions_to_factor checked_positions core_at_cutoff core_through_factor "
          "rank_through_factor nullity_through_factor witness_size reason witness").split()


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ("stream","bounded_ledger","manifest","output"):
        ap.add_argument(name,type=Path)
    o=ap.parse_args()
    with o.bounded_ledger.open() as f:
        cuts={r["n_hex"]:(int(r["first_factor_poly"]),int(r["first_factor_index"]),int(r["positions_to_factor"]))
              for r in csv.DictReader(f,delimiter="\t") if r["method"]=="two"}
    with o.manifest.open() as f:
        labels={r["n_hex"]:sorted((int(r["p_hex"],16),int(r["q_hex"],16)))
                for r in csv.DictReader(f,delimiter="\t")}
    with o.stream.open() as f, o.output.open("w") as dest:
        w=csv.writer(dest,delimiter="\t",lineterminator="\n")
        w.writerow(FIELDS)
        for row in inputs(f,cuts,labels):
            w.writerow(row)
            dest.flush()
