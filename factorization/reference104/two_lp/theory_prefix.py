"""Extend the preceding native 1LP full-position census to every admissible 2LP tail."""
import csv
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile

HERE=Path(__file__).resolve().parent
PREV=HERE.parent/"sieve_norm"
FLINT=Path("/private/tmp/asal-flint-dev/prefix")


def table(path,rows):
    buf=io.StringIO()
    w=csv.DictWriter(buf,fieldnames=rows[0],delimiter="\t",lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    data=buf.getvalue().encode()
    path.write_bytes(gzip.compress(data,mtime=0) if path.suffix==".gz" else data)


def run_graph(exe,streams):
    lines=[f"{key}\t{a}\t{b}\n" for key,edges in streams.items() for a,b in edges]
    raw=subprocess.run([exe],input="".join(lines),capture_output=True,text=True,check=True).stdout
    results=[]
    for r in csv.DictReader(io.StringIO(raw),delimiter="\t"):
        key=r.pop("stream")
        bits,n,mode=key.split("/")
        results.append(dict(bits=bits,n_hex=n,mode=mode,**r))
    return results


def main():
    command=json.loads((PREV/"profile_build.json").read_text())["builds"]["quarter"]["command"].copy()
    i=next(i for i,v in enumerate(command) if v.endswith("/siqs.c"))
    src=Path(command[i])
    assert hashlib.sha256(src.read_bytes()).hexdigest()==json.loads(
        (src.parents[2]/"native-build.json").read_text())["builds"]["quarter"]["siqs.c"]
    prof=[r for r in csv.DictReader((PREV/"profile_calls.tsv").open(),delimiter="\t")
          if r["mode"]=="quarter" and r["workers"]=="1"]
    rows=[]
    streams={}
    with tempfile.TemporaryDirectory(prefix="qs-anchor-") as tmp:
        path=Path(tmp)
        capture=(PREV/"theory_oracle.h").read_text()
        needle='        if (eligible) printf("ROW '
        assert capture.count(needle)==1
        # Classification is outside the native timing and includes positions its
        # first sieve gate never returned. Every new word factor has a FLINT proof.
        new=(HERE/"theory_prefix.inc").read_text()
        capture='#include <flint/ulong_extras.h>\n'+capture.replace(needle,new+'\n'+needle)
        (path/"theory_oracle.h").write_text(capture)
        c=src.read_text()
        intro="static void siqs_sieve_polynomial(siqs_ctx_t *ctx, siqs_poly_t *poly) {"
        pre="  siqs_find_candidates(ctx);"; post="  siqs_filter_candidates(ctx, poly);"
        assert all(c.count(v)==1 for v in (intro,pre,post))
        c=c.replace(intro,'#include "theory_oracle.h"\n'+intro).replace(pre,pre+"\n  theory_capture_initial(ctx);")
        c=c.replace(post,post+"\n  theory_audit(ctx,poly);")
        compiled=path/"siqs.c"; compiled.write_text(c)
        exe=path/"capture"
        command[i]=str(compiled);command[-1]=str(exe)
        command[1:1]=["-I"+str(FLINT/"include"),"-O1"];command.remove("-O3")
        command[-2:-2]=["-L"+str(FLINT/"lib"),"-lflint","-Wl,-rpath,"+str(FLINT/"lib")]
        subprocess.run(command,check=True)
        graph=path/"graph"
        subprocess.run(["rustc","--edition=2021","-O",HERE/"theory_graph.rs","-o",graph],check=True)
        subprocess.run([graph,"--check"],check=True)
        for r in prof:
            out=subprocess.run([exe,"1","/private/tmp/pairproof-a4-01/liba4pair.dylib"],
                  input=r["n"]+"\n",capture_output=True,text=True,check=True,
                  env={**os.environ,"THEORY_POLYS":"16"})
            for k in ("old_both","old_first","all_coords"): streams[r["bits"]+"/"+r["n"]+"/"+k]=[]
            for line in out.stdout.splitlines():
                if not line.startswith("LP "): continue
                seq,pos,p,l,a,b,first,fine=map(int,line.split()[1:])
                rows.append(dict(bits=r["bits"],n_hex=r["n"],poly=seq,position=pos,
                                 fb_max=p,L=l,a=a,b=b,first=first,fine=fine))
                for mode,yes in [("old_both",fine),("old_first",first),("all_coords",1)]:
                    if yes: streams[r["bits"]+"/"+r["n"]+"/"+mode].append((a,b))
        summary=run_graph(graph,streams)
    table(HERE/"theory_prefix_rows.tsv.gz",rows)
    table(HERE/"theory_prefix_rank.tsv",summary)
    print(len(rows),"eligible rows in",len(summary),"input/gate cells")


if __name__=="__main__":
    main()
