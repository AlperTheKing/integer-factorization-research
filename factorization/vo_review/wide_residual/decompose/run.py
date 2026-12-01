"""Decompose the high-bit candidates in the eight frozen, labelled VO traces."""
import argparse
import csv
import gzip
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
TRACE = HERE.parent / "trace"
PINS = {
    "bases.tsv.gz": "08524e78ca4ddfffb08fa27ffd846a3243e1af217b31857270a43e636955868c",
    "meta.tsv": "ba0a3c3da226e47d4a85ae05410f23d94680eed5f443f7eca311928dd5d68b0d",
    "rows-0.tsv.gz": "566aee7ee01dfcef53064b9cb1b804274f7ede11d72392a051c11fe33f8ed747",
    "rows-1.tsv.gz": "9a4296f0cbe83a09f2972dc8d8b975b77e7d77a3b89c7f8f573ab7ef43245621",
    "rows-2.tsv.gz": "96486138ae97b7aba4c8f40911ad81ffa42885b46cab82295dadb901b60fbefc",
    "rows-3.tsv.gz": "a8d6c6d37779afa13679e895065414fd0d4bc6e3c94cd1bd09092221157c31f6",
    "rows-4.tsv.gz": "9dc86b9d8790631837a47e30a07f551bd7e77708664b52011e7eee9cc8a09aba",
    "rows-5.tsv.gz": "e509583aeb170e0d8cad585ffd3397c1cfde427b6b28668f7cb6b1250ea029b2",
    "rows-6.tsv.gz": "f54b8869dffc1efcdc799e39bc44eee2441a03f041ac4fabb8d44e893fe36ad5",
    "rows-7.tsv.gz": "5d6a2223f9a2d250398a89a40782797a1348bfee16dbc76ed1f8414a657689f0",
}

def inflate(name, dest):
    with gzip.open(TRACE / name, "rb") as src, dest.open("wb") as out:
        shutil.copyfileobj(src, out)

def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("indices", type=int, choices=range(8), nargs="*")
    for lib in ("flint","gmp","mpfr"):
        cli.add_argument("--"+lib, type=Path, default=os.environ.get(lib.upper()+"_PREFIX"))
    args = cli.parse_args()
    if args.flint is None:
        cli.error("specify --flint or FLINT_PREFIX")
    for name, pin in PINS.items():
        if hashlib.sha256((TRACE/name).read_bytes()).hexdigest() != pin:
            raise ValueError("trace digest mismatch: "+name)
    with (TRACE/"meta.tsv").open() as f:
        meta = list(csv.DictReader(f,delimiter="\t"))
    with tempfile.TemporaryDirectory() as directory:
        tmp = Path(directory)
        prefixes = [p for p in (args.flint,args.gmp,args.mpfr) if p is not None]
        subprocess.run(["cc","-std=c11","-O2","-Wall","-Werror",*["-I"+str(p/"include") for p in prefixes],
                        "-c",str(HERE/"flint_bridge.c"),"-o",str(tmp/"flint.o")],check=True)
        subprocess.run(["rustc","--edition","2021","-C","opt-level=3","-C","overflow-checks=yes",
                        str(HERE/"main.rs"),"-C","link-arg="+str(tmp/"flint.o"),
                        *["-Lnative="+str(p/"lib") for p in prefixes],"-lflint","-o",str(tmp/"norms")],check=True)
        inflate("bases.tsv.gz",tmp/"bases")
        for idx in args.indices or range(8):
            name = f"rows-{idx}.tsv.gz"
            inflate(name,tmp/"trace")
            m = {k:int(v) for k,v in meta[idx].items()}
            assert m["idx"] == idx and m["m"] == 30720 and m["w"] == 2*m["m"]
            kn = m["k"] * m["n"]
            with (tmp/"trace").open() as f:
                candidates = 0
                for ordinal,r in enumerate(csv.DictReader(f,delimiter="\t")):
                    a,b,c = (int(r[s]) for s in ("a","b","c"))
                    assert b*b-2*a*c == kn
                    candidates += 0 if r["candidates"] == "-" else 1+r["candidates"].count(",")
                assert ordinal+1 == m["polys"] and candidates == m["cands"]
            out = HERE/f"factors-{idx}.tsv.gz"
            with tempfile.TemporaryDirectory(dir=HERE) as staging:
                pending = Path(staging)/out.name
                with pending.open("wb") as dest:
                    with gzip.GzipFile(filename="",mode="wb",fileobj=dest,mtime=0,compresslevel=5) as gz:
                        with subprocess.Popen([str(tmp/"norms"),str(idx),str(tmp/"bases"),str(tmp/"trace")],
                                              stdout=subprocess.PIPE) as p:
                            shutil.copyfileobj(p.stdout,gz)
                            if p.wait(): raise RuntimeError(f"fixture {idx} failed")
                pending.replace(out)
            print(idx,candidates,hashlib.sha256(out.read_bytes()).hexdigest(),flush=True)

if __name__ == "__main__":
    main()
