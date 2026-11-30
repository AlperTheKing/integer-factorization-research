"""Replay a fixed delayed GMP anchor probe and audit its results against the native trace."""
import argparse
from collections import defaultdict
import csv
import gzip
import hashlib
import io
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from theory_prefix import HERE, run_graph, table

BLOCK=512


def read(path):
    with (gzip.open(path,"rt") if path.suffix==".gz" else path.open()) as f:
        return list(csv.DictReader(f,delimiter="\t"))


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--raw",type=Path,default=Path("/private/tmp/qs-twolp-capture/final20/capture_rows.tsv.gz"))
    ap.add_argument("--outer",type=Path,default=Path("/private/tmp/qs-twolp-capture/final20/capture_extension.tsv.gz"))
    ap.add_argument("--out",type=Path,default=HERE)
    ap.add_argument("--block",type=int,default=BLOCK)
    args=ap.parse_args()
    assert args.block>0
    args.out.mkdir(exist_ok=True,parents=True)
    streams={r["n_hex"]:r for r in read(HERE/"capture_streams.tsv")}
    assert len(streams)==20
    native=defaultdict(dict)
    extra=defaultdict(dict)
    if args.outer.exists():
        for r in read(args.outer):
            extra[r["n_hex"]][int(r["seq"])]=int(r["lp1"]),int(r["lp2"])
    rank_inputs={}
    with tempfile.TemporaryDirectory(prefix="qs-anchor-batch-") as tmp:
        work=Path(tmp)
        graph,batch=work/"graph",work/"batch"
        for name,exe,options in [("graph",graph,[]),("batch",batch,["-L","native=/opt/homebrew/opt/gmp/lib"])]:
            subprocess.run(["rustc","--edition=2021","-O",*options,HERE/("theory_"+name+".rs"),"-o",exe],check=True)
        subprocess.run([graph,"--check"],check=True)
        # The solving process receives the modulus identifier, cost coordinate,
        # P,L,R, and rough residue only. The native classifications stay outside it.
        source=work/"input.tsv"
        last=defaultdict(int)
        with source.open("wb") as dest,gzip.open(args.raw,"rb") as f:
            fields=f.readline().decode().rstrip().split("\t")
            index={k:fields.index(k) for k in ("n_hex","seq","fb_max","L","R","rest_hex","lp1","lp2","native_kept")}
            for line in f:
                v=line.split(b"\t")
                n=v[index["n_hex"]].decode()
                s=int(v[index["seq"]])
                assert last[n]+1==s;last[n]=s
                dest.write(b"\t".join(v[index[k]] for k in ("n_hex","seq","fb_max","L","R","rest_hex"))+b"\n")
                if v[index["native_kept"]]==b"1":
                    native[n][s]=(int(v[index["lp1"]]),int(v[index["lp2"]]))
        assert all(last[n]==int(r["eval_rows"]) for n,r in streams.items())
        out,log=work/"found.tsv",work/"stats.tsv"
        with source.open("rb") as f,out.open("wb") as records,log.open("wb") as diagnostics:
            p=subprocess.Popen([batch,str(args.block)],stdin=f,stdout=records,stderr=diagnostics)
            _,status,usage=os.wait4(p.pid,0)
            p.returncode=os.waitstatus_to_exitcode(status)
            if p.returncode: raise RuntimeError(diagnostics.name+" "+str(p.returncode))
        # macOS reports bytes and Linux KiB.
        rss=usage.ru_maxrss*(1 if sys.platform=="darwin" else 1024)
        stats=read(log)
        actual=defaultdict(dict)
        lag=defaultdict(list)
        for r in read(out):
            n,s,release=r["n_hex"],int(r["seq"]),int(r["released_at"])
            e=int(r["lp1"]),int(r["lp2"])
            assert e==native[n][s] and s not in actual[n]
            assert release==min(((s-1)//args.block+1)*args.block,last[n])
            actual[n][s]=e
            if 1<e[0]<e[1]: lag[n].append(release-s)
        summary=[]
        for n,r in streams.items():
            known={}
            for s,(a,b) in native[n].items():
                if a==1 and b>1: known.setdefault(b,(s-1)//args.block)
            expected={s:(a,b) for s,(a,b) in native[n].items() if a==1 or a==b or
                      min(known.get(a,last[n]),known.get(b,last[n])) < (s-1)//args.block}
            assert actual[n]==expected
            for mode,edges in [("native",native[n]),("block",actual[n])]:
                rank_inputs[r["bits"]+"/"+n+"/"+mode]=list(edges.values())
            if extra:
                assert not extra[n].keys()&native[n].keys()
                ext={**native[n],**extra[n]}
                rank_inputs[r["bits"]+"/"+n+"/outer"]= [ext[s] for s in sorted(ext)]
            row=next(s for s in stats if s["n_hex"]==n)
            summary.append(dict(bits=r["bits"],block=args.block,**row,
                                found_doubles=len(lag[n]),peak_process_rss_bytes=rss,
                                mean_double_delay=f"{sum(lag[n])/len(lag[n]):.3f}" if lag[n] else ""))
        table(args.out/"theory_batch_stats.tsv",summary)
        ranks=run_graph(graph,rank_inputs)
        table(args.out/"theory_capture_rank.tsv",ranks)
        key=hashlib.sha256(args.raw.read_bytes()).hexdigest()
        extra_key=hashlib.sha256(args.outer.read_bytes()).hexdigest() if extra else ""
        table(args.out/"theory_capture_inputs.tsv",[dict(raw_sha256=key,outer_sha256=extra_key,
                streams=len(streams),evaluated=sum(last.values()),block=args.block)])
        print("Factor-blind matches",sum(map(len,actual.values())),"verified; RSS",rss,"bytes")


if __name__=="__main__":
    main()
