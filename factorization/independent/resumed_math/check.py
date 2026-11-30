"""Check the small CM orbit evaluations using prime-level tables in finite fields."""
import argparse
import ast
import csv
import ctypes
from functools import cache
from math import gcd, isqrt
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIELDS = [-3,-4,-7,-8,-11,-19,-43,-67,-163]


def table(path):
    with path.open() as f:
        return list(csv.DictReader(f, delimiter="\t"))


def gp_reader(path):
    lib = ctypes.CDLL(str(path))
    lib.pari_init.argtypes = [ctypes.c_size_t,ctypes.c_ulong]
    lib.pari_init(128_000_000,200_000)
    lib.gp_read_str.argtypes = [ctypes.c_char_p]
    lib.gp_read_str.restype = ctypes.c_void_p
    lib.GENtostr.argtypes = [ctypes.c_void_p]
    lib.GENtostr.restype = ctypes.c_char_p
    def evaluate(s):
        return lib.GENtostr(lib.gp_read_str(s.encode())).decode()
    return evaluate


class QuadraticField:
    def __init__(self, p):
        self.p = p
        self.nonres = next(i for i in range(2,p) if pow(i,(p-1)//2,p) == p-1)

    def mul(self, x, y):
        a,b = x
        c,d = y
        p = self.p
        return ((a*c+self.nonres*b*d)%p, (a*d+b*c)%p)

    def powers(self, x, degree):
        out = [(1,0)]
        for _ in range(degree):
            out.append(self.mul(out[-1],x))
        return out

    def prime_value(self, matrix, u, v):
        values = self.powers(v,len(matrix)-1)
        x, y = 0, 0
        for row, a in zip(matrix,self.powers(u,len(matrix)-1)):
            b = (sum(c*s for c,(s,_) in zip(row,values))%self.p,
                 sum(c*t for c,(_,t) in zip(row,values))%self.p)
            s,t = self.mul(a,b)
            x += s
            y += t
        return x%self.p, y%self.p

    def composite_value(self, matrix, x, y):
        a,b = x
        c,d = y
        return self.mul(self.prime_value(matrix,(a,-b),y),self.prime_value(matrix,x,(c,-d)))

    def roots(self, a, b):
        roots = []
        for x in range(self.p):
            for y in range(self.p):
                u,v = self.mul((x,y),(x+a,y))
                if (u+b)%self.p == 0 and not v:
                    roots.append((x,y))
        assert len(roots) in (1,2)
        return (roots*2)[:2]


def character(d,p):
    t = pow(d,(p-1)//2,p)
    return -1 if t==p-1 else t


def squareclass_rank(discs):
    pivots, columns = {}, {-1:0}
    for d in discs:
        bit, t = 1, abs(d)
        for q in range(2,abs(d)+1):
            while t%q == 0:
                t //= q
                bit ^= 1 << columns.setdefault(q,len(columns))
            if t == 1:
                break
        while bit:
            key = bit.bit_length()-1
            if key not in pivots:
                pivots[key] = bit
                break
            bit ^= pivots[key]
    return len(pivots)


def main(lib):
    gp = gp_reader(lib)
    forms = {int(r["D"]):(int(r["linear"]),int(r["constant"])) for r in table(HERE/"class2.tsv")}
    for d,(a,b) in forms.items():
        assert ast.literal_eval(gp(f"Vec(polclass({d}))")) == [1,a,b]
    @cache
    def matrix(q, p):
        # Generic PARI prime-level polynomial, independent of the composite coefficient source.
        expr = (f"P=polmodular({q});vector({q+2},i,vector({q+2},j,"
                f"lift(Mod(polcoef(polcoef(P,i-1,x),j-1,y),{p}))))")
        return ast.literal_eval(gp(expr))
    count = 0
    mixed = 0
    diag_misses = []
    for p,q in ((5,7),(7,11),(3,31)):
        for row in table(HERE/f"level{p*q}.tsv"):
            d = int(row["D"])
            a,b = forms[d]
            calculated = tuple(int(row[key]) for key in ("diagonal_norm_mod_n","off_diagonal_mod_n","orbit_norm_mod_n"))
            for ell,other in ((p,q),(q,p)):
                field = QuadraticField(ell)
                x,y = field.roots(a,b)
                M = matrix(other,ell)
                diag = field.mul(field.composite_value(M,x,x),field.composite_value(M,y,y))
                cross = field.composite_value(M,x,y)
                full = field.mul(diag,field.mul(cross,cross))
                assert all(value == (want%ell,0) for value,want in zip((diag,cross,full),calculated))
            cp,cq = character(d,p),character(d,q)
            if cp*cq == -1:
                mixed += 1
                inert = p if cp == -1 else q
                assert gcd(calculated[2],p*q) == inert
                if gcd(calculated[0],p*q) != inert:
                    diag_misses.append((p*q,d))
            count += 1
    both = FIELDS+list(forms)
    assert squareclass_rank(FIELDS)==9 and squareclass_rank(both)==20
    primes = [p for p in range(173,1000) if all(p%i for i in range(2,isqrt(p)+1))]
    def missed(ds):
        signatures = [tuple(character(d,p) for d in ds) for p in primes]
        return sum(a==b for i,a in enumerate(signatures) for b in signatures[:i])
    print("levels and discriminants checked:",count,"mixed-character cases:",mixed)
    print("mixed cases missed by the diagonal alone:",diag_misses)
    print("distinct prime pairs in [173,1000):", len(primes)*(len(primes)-1)//2)
    print("pairs uncovered by the 9 or all 27 fields:",missed(FIELDS),missed(both))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("libpari",type=Path)
    main(parser.parse_args().libpari)
