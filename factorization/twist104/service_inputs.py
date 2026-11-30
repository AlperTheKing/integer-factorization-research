"""Generate this public panel and independently certify both labels using PARI."""
import argparse
import csv
import ctypes
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"adic104"))
from bench_inputs import generate


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("pari",type=Path)
    args=ap.parse_args()
    pari=ctypes.CDLL(str(args.pari))
    pari.pari_init.argtypes=[ctypes.c_size_t,ctypes.c_ulong]
    pari.strtoi.argtypes=[ctypes.c_char_p]
    pari.strtoi.restype=ctypes.c_void_p
    pari.isprime.argtypes=[ctypes.c_void_p]
    pari.isprime.restype=ctypes.c_long
    pari.pari_init(16_000_000,100_000)
    data=generate((105811,105823))
    incoming={n for _,_,_,n,_,_ in data}
    assert len(incoming)==132
    public_manifests=[*(HERE.parent/"results").glob("*inputs*.tsv"),HERE.parent/"allrelations104/service_inputs.tsv",HERE.parent/"multimult104/service_inputs.tsv",HERE.parent/"homogeneous104/service_inputs.tsv"]
    for path in public_manifests:
        with path.open() as fp:
            rows=csv.DictReader((r for r in fp if not r.startswith("#")),delimiter="\t")
            if rows.fieldnames and "n_hex" in rows.fieldnames:
                assert all(int(r["n_hex"],16) not in incoming for r in rows),path
    print("seed","id","bits","n_hex","p_hex","q_hex",sep="\t")
    for seed,i,bits,n,p,q in data:
        assert p*q==n and all(pari.isprime(pari.strtoi(str(z).encode()))==1 for z in (p,q))
        print(seed,i,bits,f"{n:x}",f"{p:x}",f"{q:x}",sep="\t")
    pari.pari_close()


if __name__=="__main__": main()
