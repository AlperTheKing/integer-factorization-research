"""Verify square and gcd certificates directly from published signed relation rows."""
from collections import Counter, defaultdict
import csv
import gzip
from math import gcd
from pathlib import Path

HERE = Path(__file__).resolve().parent


def read(path):
    with (gzip.open(path,"rt") if path.suffix==".gz" else path.open()) as stream:
        yield from csv.DictReader(stream,delimiter="\t")


def main():
    labels = {r["n_hex"]:{int(r["p_hex"],16),int(r["q_hex"],16)}
              for r in read(HERE/"capture_streams.tsv")}
    certs = list(read(HERE/"theory_certificates.tsv.gz"))
    wanted = defaultdict(set)
    for cert in certs:
        ids = list(map(int,cert["sequences"].split(",")))
        assert ids==sorted(set(ids)) and ids
        wanted[cert["n_hex"]].update(ids)
    source = {}
    for r in read(HERE/"capture_graph.tsv.gz"):
        n,seq = r["n_hex"],int(r["seq"])
        if seq in wanted[n]:
            source[n,seq] = r
    for cert in certs:
        h = cert["n_hex"]
        n = int(h,16)
        x = 1
        total = Counter()
        for seq in map(int,cert["sequences"].split(",")):
            row = source[h,seq]
            assert row["native_kept"]=="1"
            x = x*int(row["y_hex"],16)%n
            for key in ("lp1","lp2"):
                if row[key]!="1":
                    total[int(row[key])]+=1
            for code in row["factors"].split(","):
                p,e=map(int,code.split("^"))
                total[p]+=e
        assert all(e%2==0 for e in total.values())
        z=1
        for column,exponent in total.items():
            z=(z*pow(column,exponent//2,n))%n
        factor = int(cert["factor_hex"],16)
        assert x==int(cert["x_hex"],16) and z==int(cert["z_hex"],16)
        assert x*x%n==z*z%n and 1<factor<n and n%factor==0
        assert factor in {gcd(x-z,n),gcd(x+z,n)} and {factor,n//factor}==labels[h]
    print(f"{len(certs)} explicit certificates, {len(labels)} independently labelled moduli")


if __name__=="__main__":
    main()
