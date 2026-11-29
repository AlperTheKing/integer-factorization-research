"""CRT verification of the first split in increasing absolute homogeneous norm."""
import argparse
import csv
from pathlib import Path
from replay import cases
from replay_crt import signatures


def priority(g,u,n):
    c,r=divmod(g.b*g.b-g.k*n,g.a)
    if r:
        raise ArithmeticError("nonintegral polynomial constant")
    q=g.a*u*u+2*g.b*u*g.v+c*g.v*g.v
    return abs(q),g.poly,g.v,u


def certify(n,groups):
    # A discarded singleton row cannot affect this or any other ordered prefix.
    witnesses=sorted((priority(g,u,n),mask) for g in groups for i,u,mask,degree in g.rows)
    basis={}
    stop=None
    for key,value in witnesses:
        while value>1:
            top=value.bit_length()-1
            if top not in basis:
                basis[top]=value
                break
            value^=basis[top]
        if value==1:
            stop=key
            break
    slots=rank=0
    for g in groups:
        for lo,size in g.intervals:
            # Count every original physical slot, including nonprimitive cells.
            slots+=size
            if stop is not None:
                rank+=sum(priority(g,u,n)<=stop for u in range(lo,lo+size))
    return slots,rank,stop


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("manifest",type=Path)
    ap.add_argument("ledger",type=Path)
    ap.add_argument("output",type=Path)
    ap.add_argument("streams",nargs="+",type=Path)
    o=ap.parse_args()
    with o.manifest.open() as src:
        labels={r["n_hex"]:(int(r["p_hex"],16),int(r["q_hex"],16)) for r in csv.DictReader(src,delimiter="\t")}
    with o.ledger.open() as src:
        records={r["n_hex"]:r for r in csv.DictReader(src,delimiter="\t") if r["max_v"]=="16"}
    with o.output.open("w") as out:
        w=csv.writer(out,delimiter="\t",lineterminator="\n")
        w.writerow("seed id bits n_hex available exact_rank abs_q poly v u".split())
        for path in o.streams:
            for hdr,groups in cases(path):
                hx=hdr[3];p,q=labels[hx];n=int(hx,16)
                if p*q!=n:raise ValueError("incorrect public factors")
                signatures(n,p,q,groups)
                slots,index,key=certify(n,groups)
                row=records.pop(hx)
                expected=None if not int(row["ordered_position"]) else tuple(int(row[k]) for k in ("abs_q","poly","v","u"))
                if (slots,index,key)!=(int(row["available"]),int(row["ordered_position"]),expected):
                    raise ArithmeticError((hx,"norm-order physical rank or CRT boundary mismatch",slots,index,key,expected))
                w.writerow([*hdr,slots,index,*(key if key else ("","","",""))])
                out.flush()
    if records: raise ValueError("unverified moduli")


if __name__=="__main__": main()
