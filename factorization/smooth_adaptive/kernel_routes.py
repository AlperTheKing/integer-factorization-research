"""Collect differential route counters through the identical released scalar ABI."""
import csv
import ctypes as c
import gzip
import json
from collections import Counter

from kernel_check import bind
from ref_check import HERE, U, Z, PRIMES, set_z, read_z

PATHS=("word","interval","division","square","carry")

def main():
    g, lib = bind()
    n, residual = Z(), Z()
    g.__gmpz_init(c.byref(n)); g.__gmpz_init(c.byref(residual))
    exp=(U*168)()
    results=[]
    for study in ("discovery","confirmation"):
        with gzip.open(HERE/f"{study}_inputs.tsv.gz","rt") as f:
            inputs=[r for r in csv.DictReader(f,delimiter="\t") if r["role"]=="formal"]
        for mode in (2,3,4):
            ctx=lib.sa_new(mode)
            old=(0,)*5
            for row in inputs:
                value=int(row["n_hex"],16)
                set_z(g,n,value)
                assert lib.sa_extract(ctx,c.byref(n),exp,c.byref(residual),1)==1
                expected={int(p,16):int(e) for p,e in (item.split("^") for item in row["factors"].split(","))}
                assert all(int(e)==expected.get(p,0) for p,e in zip(PRIMES,exp))
                cofactor=read_z(g,c.byref(residual))
                for p,e in expected.items():
                    if p>997:
                        assert cofactor % p**e==0
                        cofactor//=p**e
                assert cofactor==1
                new=(c.c_uint64*5)();lib.sa_serial_stats(ctx,new)
                observed=[name for name,a,b in zip(PATHS,old,new) if b==a+1]
                assert len(observed)==1 and sum(new)==sum(old)+1
                results.append((study,row["id"],row["bits"],row["family"],mode,observed[0]))
                old=tuple(new)
            lib.sa_free(ctx)
    g.__gmpz_clear(c.byref(n)); g.__gmpz_clear(c.byref(residual))
    with (HERE/"kernel_routes.tsv").open("w") as f:
        writer=csv.writer(f,delimiter="\t",lineterminator="\n")
        writer.writerow(("panel","id","bits","family","method","route"))
        writer.writerows(results)
    totals=Counter((r[4],r[5]) for r in results)
    print(json.dumps({str(k):v for k,v in sorted(totals.items())}))

if __name__=="__main__":
    main()
