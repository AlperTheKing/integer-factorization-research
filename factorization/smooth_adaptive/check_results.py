"""Verify archived panels, factor labels, request coverage, calls and means."""
from collections import Counter,defaultdict
import hashlib
import json
import math
import statistics

from panel import Cert, PARI
from study import HERE, read_rows, sha


def main():
    seen, large, primes = set(), set(), set()
    totals={}
    for phase in ("discovery","confirmation","merge","end","overlap","replication"):
        tail=phase in ("end","overlap","replication")
        inputs=read_rows(HERE/f"{phase}_inputs.tsv.gz")
        labels={}
        for r in inputs:
            n=int(r["n_hex"],16)
            assert n.bit_length()==int(r["bits"]) and n not in seen
            seen.add(n)
            parts=[(int(s.split("^")[0],16),int(s.split("^")[1])) for s in r["factors"].split(",")]
            assert parts==sorted(parts) and len({p for p,_ in parts})==len(parts)
            assert min(e for _,e in parts)>0 and math.prod(p**e for p,e in parts)==n
            for p,e in parts:
                primes.add(p)
                if p>997:
                    assert e==1 and p not in large
                    large.add(p)
            labels[r["id"]]=(sha(r["factors"].encode()),len(parts),r["role"],r["family"])
        assert len(inputs)==len(labels)==200
        assert Counter(r["role"] for r in inputs)=={"formal":160,"warm":40}
        blocks=read_rows(HERE/f"{phase}_blocks.tsv")
        def key(r):
            method=(r["method"],r["policy"]) if tail else (r["arm"],)
            return (r["workers"],*method)
        expected={(key(b),int(b["rep"])) for b in blocks}
        groups=defaultdict(set); times=defaultdict(list); counts=Counter()
        for row in read_rows(HERE/f"{phase}_calls.tsv.gz"):
            k=key(row); rep=int(row["rep"]); id_=row["id"]
            assert (k,rep) in expected and id_ not in groups[k,rep]
            groups[k,rep].add(id_)
            h,lenvec,role,cl=labels[id_]
            assert h==row["output_sha256"] and row["role"]==role
            rc=int(row["composite_rejections"])
            assert rc==int(cl=="composite-tail" and k[1] not in ("FLINT","f5"))
            a=int(row["calls" if tail else "a4_calls"]);assert a==lenvec+rc
            counts[role+"_requests"]+=1; counts[role+"_A4"]+=a
            if role=="formal":times[k,id_].append(int(row["wall" if tail else "wall_ns"]))
        assert set(groups)==expected and all(group==set(labels) for group in groups.values())
        assert all(len(v)==5 for v in times.values())
        for r in read_rows(HERE/f"{phase}_summary.tsv"):
            if r["group"]!="all":continue
            values=[statistics.median(xs) for (k,_),xs in times.items() if k==key(r)]
            assert len(values)==160 and abs(statistics.mean(values)/1000-float(r["wall_us"]))<0.0001
        totals[phase]=dict(counts)
    cert=Cert(PARI)
    try:
        assert all(cert.prime(p) for p in sorted(primes))
    finally:
        cert.close()
    receipt=dict(panels=totals,unique_products=len(seen),prime_labels=len(primes),large_primes=len(large),
                 label_prover=sha(PARI.read_bytes()))
    print(json.dumps(receipt,indent=2))
    (HERE/"audit.json").write_text(json.dumps(receipt,indent=2)+"\n")


if __name__=="__main__":main()
