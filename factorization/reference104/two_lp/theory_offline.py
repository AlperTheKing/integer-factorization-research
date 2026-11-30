"""Verify each offline GMP wave against shortest-path labels on the classified native graph."""
import argparse
from collections import defaultdict, deque
import csv
import gzip
import hashlib
import io
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from theory_capture import HERE,read
from theory_prefix import table


def wave_oracle(edges):
    anchors={b for a,b in edges.values() if a==1 and b>1}
    neighbors=defaultdict(set)
    for a,b in edges.values():
        if 1<a<b:
            neighbors[a].add(b)
            neighbors[b].add(a)
    q=deque(anchors)
    dist=dict.fromkeys(anchors,0)
    while q:
        p=q.popleft()
        if dist[p]>=4: continue
        for v in neighbors[p]:
            if v not in dist:
                dist[v]=dist[p]+1
                q.append(v)
    levels={}
    for seq,(a,b) in edges.items():
        w=0 if a==1 or a==b else 1+min(dist.get(a,100),dist.get(b,100))
        if w<=4: levels[seq]=(a,b,w)
    return levels


def fingerprint(arr,w):
    rows=[(s,a,b) for s,(a,b,layer) in arr.items() if layer==w]
    h=hashlib.sha256()
    for s,a,b in sorted(rows): h.update(f"{s}\t{a}\t{b}\n".encode())
    return len(rows),h.hexdigest()


def fixture(exe):
    p,l,r=97,970,97*970
    edges=[(109,113),(127,131),(101,103),(101,107),(113,127),(107,109),(107,109),
           (149,151),(151,157),(149,157),(109,109),(1,101),(1,103),(1,1)]
    # The first 2LPs precede the anchor rows. Include non-label prime rejects.
    raw=[a*b for a,b in edges]+[12289,32749]
    txt="".join(f"f\t{s}\t{p}\t{l}\t{r}\t{v:x}\n" for s,v in enumerate(raw,1))
    expected=wave_oracle(dict(enumerate(edges,1)))
    assert {r[2] for r in expected.values()}=={0,1,2,3,4}
    for chunk in (1,2,10):
        result=subprocess.run([exe,"--offline4",str(chunk)],input=txt,text=True,capture_output=True,check=True)
        actual={int(row["seq"]):(int(row["lp1"]),int(row["lp2"]),int(row["wave"]))
                for row in csv.DictReader(io.StringIO(result.stdout),delimiter="\t")}
        assert actual==expected


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--raw",type=Path,default=Path("/private/tmp/qs-twolp-capture/final20/capture_rows.tsv.gz"))
    ap.add_argument("--out",type=Path,default=HERE)
    ap.add_argument("--fixture-only",action="store_true")
    args=ap.parse_args()
    with tempfile.TemporaryDirectory(prefix="qs-anchor-waves-") as tmp:
        work=Path(tmp)
        exe=work/"waves"
        subprocess.run(["rustc","--edition=2021","-C","opt-level=2","-L","native=/opt/homebrew/opt/gmp/lib",
                         HERE/"theory_batch.rs","-o",exe],check=True)
        fixture(exe)
        if args.fixture_only:
            print("Four-wave fixture passed with three query chunk sizes")
            return
        inputs=work/"blind.tsv"
        with gzip.open(args.raw,"rb") as source,inputs.open("wb") as dest:
            fields=source.readline().decode().rstrip().split("\t")
            ids=[fields.index(k) for k in ("n_hex","seq","fb_max","L","R","rest_hex")]
            for line in source:
                t=line.split(b"\t");dest.write(b"\t".join(t[i] for i in ids)+b"\n")
        out=work/"matches.tsv";log=work/"diagnostic.tsv"
        with inputs.open("rb") as f,out.open("wb") as a,log.open("wb") as b:
            child=subprocess.Popen([exe,"--offline4","512"],stdin=f,stdout=a,stderr=b)
            _,status,usage=os.wait4(child.pid,0);child.returncode=os.waitstatus_to_exitcode(status)
            if child.returncode: raise RuntimeError("offline engine failed")
        rss=usage.ru_maxrss*(1 if sys.platform=="darwin" else 1024)
        truth=defaultdict(dict)
        with gzip.open(HERE/"capture_graph.tsv.gz","rt") as f:
            for r in csv.DictReader(f,delimiter="\t"):
                if r["native_kept"]=="1":
                    truth[r["n_hex"]][int(r["seq"])]=(int(r["lp1"]),int(r["lp2"]))
        actual=defaultdict(dict)
        with out.open() as f:
            for r in csv.DictReader(f,delimiter="\t"):
                arr=actual[r["n_hex"]];s=int(r["seq"]);assert s not in arr
                arr[s]=(int(r["lp1"]),int(r["lp2"]),int(r["wave"]))
        assert len(truth)==20 and set(actual)==set(truth)
        meta={r["n_hex"]:r for r in read(HERE/"capture_streams.tsv")}
        hashes=[]
        for n,edges in truth.items():
            want=wave_oracle(edges)
            assert actual[n]==want
            for w in range(5):
                count,test=fingerprint(actual[n],w);k,oracle=fingerprint(want,w)
                assert count==k and test==oracle
                hashes.append(dict(bits=meta[n]["bits"],n_hex=n,wave=w,rows=count,
                                   blinded_sha256=test,graph_oracle_sha256=oracle))
        stats=[dict(bits=meta[r["n_hex"]]["bits"],**r,peak_process_rss_bytes=rss) for r in read(log)]
        assert len(stats)==80 and all(int(r["invalid_partner"])==0 for r in stats)
        args.out.mkdir(exist_ok=True,parents=True)
        table(args.out/"theory_offline_hashes.tsv",hashes)
        table(args.out/"theory_offline_stats.tsv",stats)
        print("Every endpoint and discovery wave matched across 20 streams;",len(hashes),"hashes; RSS",rss)


if __name__=="__main__":
    main()
