"""Produce three clean single-thread scalar binaries from pinned YAFU; put all objects in scratch space."""
import hashlib
import os
from pathlib import Path
import subprocess
import sys

here=Path(__file__).resolve().parent
src=Path(sys.argv[1]).resolve()
out=Path(sys.argv[2]).resolve()
out.mkdir(exist_ok=True,parents=True)
gmp=Path(os.environ.get("GMP_PREFIX","/opt/homebrew/opt/gmp"))
a4=Path(os.environ.get("A4_LIB","/tmp/pairproof-a4-01"))
ec=src/"factor/gmp-ecm"
original=(ec/"microecm_edw.c").read_text()
assert hashlib.sha256(original.encode()).hexdigest()=="0d4c1c4097c247f589002df0bf4ed3e57b7b6b01cdc915c35de1bcebdb8c5dd1"
start=original.index("static uint64_t uedw_stage2_gen(")
end=original.index("/* the B2 = 25 B1 pair tables",start)
flags=["cc","-std=gnu11","-O3","-DNDEBUG","-fno-vectorize","-fno-slp-vectorize"]
flags+=["-I"+str(x) for x in [ec,src/"arith/limb",src/"ytools",src/"include",gmp/"include"]]
subprocess.run(flags+["-c",str(ec/"micropm1.c"),"-o",str(out/"pm.o")],check=True)
for method in ["pristine","skip","orient"]:
    source=ec/"microecm_edw.c"
    if method!="pristine":
        zero="""if (tmp == 0) {
            if (P->Z==0 || uedw_bingcd64(c->n,acc)!=1) break;
            ORIENT
            continue;
        }"""
        defs=""
        piece=original[start:end]
        if method=="orient":
            defs=(here/"probe_fragment.c").read_text().split("static uedw_pt sw_mulsmall",1)[1]
            defs="static uedw_pt sw_mulsmall"+defs
            # Compute giant index only on the saturation branch. Count prior separators.
            extra="""int k, A=30;
            for (k=0;k<i;k++) if (!s2[k]) A+=120;
            uedw_pt s=sw_mulsmall(P,A+1,cv,c), t=sw_mulsmall(P,b+1,cv,c);
            if (!sw_valid(cur,c) || !sw_valid(Pb[uedw_map[b]],c) || !sw_valid(s,c) || !sw_valid(t,c)) break;
            uint64_t v=SUB(MUL(s.X,t.Z),MUL(t.X,s.Z)), g=uedw_bingcd64(c->n,v);
            if (g>1 && g<c->n) return v;"""
        else: extra=""
        test="if (tmp == 0)\n            break;"
        assert piece.count(test)==1
        piece=piece.replace(test,zero.replace("ORIENT",extra))
        source=out/(method+".c")
        source.write_text(original[:start]+defs+"\n"+piece+original[end:])
        assert "sw_counts" not in source.read_text()
    obj=out/(method+".o")
    subprocess.run(flags+["-c",str(source),"-o",str(obj)],check=True)
    subprocess.run(["rustc","--edition=2021","-C","opt-level=3","-C","target-cpu=generic",
                    "-C","no-vectorize-loops","-C","no-vectorize-slp","-D","warnings",str(here/"worker.rs"),
                    "-L","native="+str(a4),"-l","a4pair","-L","native="+str(gmp/"lib"),"-l","gmp",
                    "-C","link-arg=-Wl,-rpath,"+str(a4),"-C","link-arg="+str(obj),"-C","link-arg="+str(out/"pm.o"),
                    "-o",str(out/method)],check=True)
