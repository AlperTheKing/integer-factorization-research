"""Verify the complete ordered relation streams of two fixed fixture runs."""
import argparse
import csv
from dataclasses import dataclass
from hashlib import sha256
from itertools import zip_longest
from math import gcd, isqrt
from pathlib import Path

HERE = Path(__file__).resolve().parent
PANEL = HERE.parents[1]/"family_order/transfer/inputs.tsv"
PANEL_SHA = "2226fde85f7195946867107f8497051030325d58dc560c48d9f2bb9a37563536"
TRACE_HEADER = b"family\tpoly\tpos\tx\tnegative\tlp1\tlp2\tfactors"


def read_panel():
    assert sha256(PANEL.read_bytes()).hexdigest() == PANEL_SHA
    with PANEL.open() as stream:
        panel = list(csv.DictReader(stream, delimiter="\t"))
    assert len(panel) == 24 and sum(row["group"] == "balanced" for row in panel) == 18
    return panel


def read_base(serial, coop):
    data = serial.read_bytes()
    assert data == coop.read_bytes(), (serial, coop, "base tables differ")
    lines = data.splitlines()
    assert lines[0] == b"idx\tp\tk"
    primes = []
    multiplier = None
    for line in lines[1:]:
        idx, p, k = map(int, line.split(b"\t"))
        assert idx == len(primes) and (multiplier is None or k == multiplier)
        primes.append(p)
        multiplier = k
    assert multiplier and primes[:2] == [0, 2] and primes[1:] == sorted(set(primes[1:]))
    # Verify that every numbered positive slot really names a prime.
    limit = primes[-1]
    is_prime = bytearray(b"\x01") * (limit + 1)
    is_prime[:2] = b"\x00\x00"
    for p in range(2, isqrt(limit)+1):
        if is_prime[p]:
            count = (limit-p*p)//p + 1
            is_prime[p*p::p] = bytes(count)
    assert all(is_prime[p] for p in primes[1:])
    return primes, multiplier, sha256(data).hexdigest()


@dataclass(slots=True)
class Row:
    where: tuple
    x: int
    norm: int
    parity: int
    exterior: int


def parse_row(line, primes, k, n):
    family, poly, pos, x, neg, l1, l2, vals = line.rstrip(b"\r\n").split(b"\t")
    where = tuple(map(int, (family, poly, pos)))
    x, neg, l1, l2 = map(int, (x, neg, l1, l2))
    assert min(where) >= 0 and x > 0 and gcd(x,n) == 1 and neg in (0,1)
    assert l1 > 0 and l2 == 1, "this archive compares single-exterior policies"
    product, parity = l1, neg
    if vals != b"-":
        for value in vals.split(b","):
            idx, exp = map(int,value.split(b"^"))
            assert 1 <= idx < len(primes) and 1 <= exp <= 255
            product *= primes[idx]**exp
            if exp % 2:
                parity ^= 1 << idx
    norm = -product if neg else product
    assert x*x - k*n == norm, (where, "signed norm reconstruction")
    return Row(where, x, norm, parity, l1)


def tree_product(numbers):
    while len(numbers) > 1:
        values = [a*b for a,b in zip(numbers[::2],numbers[1::2])]
        if len(numbers) % 2:
            values.append(numbers[-1])
        numbers = values
    return numbers[0]


def split_from_subset(provenance, rows, n):
    norms = []
    x = 1
    while provenance:
        low = provenance & -provenance
        r = rows[low.bit_length()-1]
        norms.append(r.norm)
        x = x*r.x % n
        provenance ^= low
    value = tree_product(norms)
    y = isqrt(value)
    assert y*y == value and (x*x-y*y) % n == 0
    g, h = gcd(x-y, n), gcd(x+y, n)
    assert g*h == n
    return sorted((g,h))


class EndPoint:
    def __init__(self):
        self.rows = []
        self.anchor = {}
        self.pivots = {}
        self.tested = 0
        self.stop = None
        self.full = 0
        self.usable = 0

    def append(self,row,n,factors):
        idx = len(self.rows)
        assert not self.rows or self.rows[-1].where < row.where, (idx,row.where)
        self.rows.append(row)
        if row.exterior == 1:
            self.full += 1
        other = None
        if row.exterior > 1:
            other = self.anchor.setdefault(row.exterior,idx)
            if other == idx:
                return
        self.usable += 1
        if self.stop is not None:
            return
        parity, source = row.parity, 1 << idx
        if other is not None:
            parity ^= self.rows[other].parity
            source ^= 1 << other
        while parity:
            col = parity.bit_length() - 1
            pair = self.pivots.get(col)
            if pair is None:
                self.pivots[col] = parity,source
                return
            q, v = pair
            parity ^= q
            source ^= v
        self.tested += 1
        pair = split_from_subset(source,self.rows,n)
        if pair[0] > 1:
            assert pair == factors
            self.stop = idx


def audit(idx, fixture, directory):
    base = lambda mode: directory/f"{idx:02d}-{mode}-base.tsv"
    stream = lambda mode: directory/f"{idx:02d}-{mode}.tsv"
    primes, k, base_sha = read_base(base("serial"),base("coop"))
    n,p,q = (int(fixture[f],16) for f in ("n_hex","p_hex","q_hex"))
    assert p*q == n and p<q and n.bit_length()==int(fixture["bits"])
    endpoint = EndPoint()
    digest = sha256()
    with stream("serial").open("rb") as a, stream("coop").open("rb") as b:
        ha,hb = a.readline(),b.readline()
        assert ha == hb and ha.rstrip(b"\r\n") == TRACE_HEADER
        digest.update(ha)
        for lineno,(s,t) in enumerate(zip_longest(a,b),2):
            assert s==t, (idx,lineno,"different emitted row or stream length")
            digest.update(s)
            endpoint.append(parse_row(s,primes,k,n),n,[p,q])
    assert endpoint.stop is not None, (idx,"trace has no productive square")
    stop = endpoint.rows[endpoint.stop].where
    last = endpoint.rows[-1].where
    assert stop[:2] == last[:2], (idx,stop,last,"later polynomial after split")
    return dict(fixture=idx,seed=fixture["seed"],group=fixture["group"],index=fixture["index"],
                bits=fixture["bits"],k=k,base_slots=len(primes),rows=len(endpoint.rows),
                full=endpoint.full,partial=len(endpoint.rows)-endpoint.full,
                exterior_labels=len(endpoint.anchor),usable=endpoint.usable,
                dependencies_to_split=endpoint.tested,first_productive_row=endpoint.stop+1,
                stop_family=stop[0],stop_poly=stop[1],stop_pos=stop[2],last_pos=last[2],
                trailing_rows=len(endpoint.rows)-endpoint.stop-1,
                base_sha256=base_sha,stream_sha256=digest.hexdigest())


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory",type=Path,help="directory holding four TSV files per fixture")
    parser.add_argument("--output",type=Path,default=HERE/"summary.tsv")
    args=parser.parse_args()
    records=[audit(i,row,args.directory) for i,row in enumerate(read_panel())]
    with args.output.open("w") as f:
        writer=csv.DictWriter(f,records[0].keys(),delimiter="\t",lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)
    print("Verified",sum(r["rows"] for r in records),"ordered signed relations per build,",
          len(records),"independent exact split endpoints")


if __name__=="__main__":
    main()
