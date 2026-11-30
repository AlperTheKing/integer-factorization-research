"""Count the exact overlap of shifted score contributions on actual stock K/L paths."""
import argparse
from collections import Counter
import ctypes as C
import gzip
import json
import os
from pathlib import Path
import random
import shlex
import subprocess

from build import HERE,DISPATCH,OUT,TIFA,BINARY,ident,substitute
from tifa_run import inputs
from bench import A4,RUST,RESIDUAL
from tifa_check import validate

DEST=OUT/"shift"
SERVICE=DEST/"count"
FIELDS="width scanned filled chunks buckets hits forward ft reverse rt filled_hits filled_forward filled_ft filled_reverse filled_rt".split()


def build():
    DEST.mkdir(exist_ok=True,parents=True)
    receipt=json.loads((DISPATCH/"tifa_build.json").read_text())
    archive=Path(receipt["archive"])
    for p in [BINARY,archive,OUT/"driver.c"]:
        assert ident(p)==receipt["paths"][str(p)]
    upstream=TIFA/"tifa_factor-0.5.2/lib/utils/src/siqs_sieve.c"
    assert ident(upstream)=="a19e5fa1bae71cfe4865d69d73f1984131683b0a1b4e40bc2e6d6000ebb2bee7"
    s=upstream.read_text()
    s=substitute(s,"#define SIEVE_SLACK 64",'#define SIEVE_SLACK 64\n#include "shift_hook.h"')
    s=substitute(s,"    siqs_sieve_t* const sieve = tifa_malloc(sizeof(siqs_sieve_t));",
                 "    struct shift_context *ctx=tifa_calloc(1,sizeof(*ctx));\n    siqs_sieve_t* const sieve=&ctx->native;")
    s=substitute(s,"    ecode = fill_sieve_chunk(sieve);","    shift_filled(sieve);\n    ecode = fill_sieve_chunk(sieve);")
    s=substitute(s,"    update_polynomial(poly);","    shift_finish(sieve);\n    update_polynomial(poly);")
    s=substitute(s,"        free_siqs_poly(sieve->poly);","        shift_finish(sieve);\n        free_siqs_poly(sieve->poly);")
    a=s.index("ecode_t scan_sieve_negative(siqs_sieve_t* const siqs_sieve,")
    tail=s[a:]
    tail=substitute(tail,"    end_of_scan(siqs_sieve, iend);", """    struct shift_context* state=(struct shift_context*)siqs_sieve;
    uint32_t reached=(uint32_t)(-chunkno-1)*sieve_length + siqs_sieve->scan_begin;
    if (reached<state->negative_scanned || reached>state->negative_filled) abort();
    state->negative_scanned = reached;
    end_of_scan(siqs_sieve, iend);""")
    src=DEST/"siqs_sieve.c"
    src.write_text(s[:a]+tail)
    flags_file=TIFA/"build/lib/CMakeFiles/tifa_objects.dir/flags.make"
    flags={x.split(" = ",1)[0]:shlex.split(x.split(" = ",1)[1]) for x in flags_file.read_text().splitlines() if x.startswith("C_")}
    obj,rs=DEST/"sieve.o",DEST/"shift.o"
    cmds=[["rustc","--edition=2021","--crate-type=lib","--emit=obj","-O","-C","target-cpu=generic",
           "-C","no-vectorize-loops","-C","no-vectorize-slp","-C","panic=abort",str(HERE/"shift.rs"),"-o",str(rs)],
          ["/usr/bin/clang",*flags["C_INCLUDES"],*flags["C_FLAGS"],"-I"+str(HERE),"-c",str(src),"-o",str(obj)],
          ["clang","-dynamiclib",str(rs),"-o",str(DEST/"oracle.dylib")]]
    cmd=receipt["command"][:]
    pos=cmd.index(str(archive))
    cmd[pos:pos]=[str(obj),str(rs)]
    cmd[-1]=str(SERVICE)
    cmds.append(cmd)
    for cmd in cmds: subprocess.run(cmd,check=True)
    p=[Path(__file__),HERE/"shift.rs",HERE/"shift_hook.h",upstream,archive,BINARY,src,flags_file,SERVICE,DEST/"oracle.dylib"]
    report=dict(policy="all entered negative polynomials of every formal K/L input, |t|<=64",sha256={str(x):ident(x) for x in p},commands=cmds)
    (HERE/"shift_build.json").write_text(json.dumps(report,indent=2)+"\n")


def oracle():
    limit=64
    field=C.c_uint64*129
    class Counts(C.Structure):
        _fields_=[("total",C.c_uint64),("forward",field),("reverse",field)]
    lib=C.CDLL(str(DEST/"oracle.dylib"))
    lib.shift_add.argtypes=[C.POINTER(Counts)]+[C.c_uint32]*5
    lib.shift_add.restype=C.c_bool
    iff=0
    for p in (3,5,7,11,13):
        for a in range(p):
            for b in range(a,p):
                pos=[int(j==a)+int(j==b) for j in range(p)]
                neg=[pos[-1-j] for j in range(p)]
                for w in (p-1,p,p+2):
                    for t in range(p):
                        assert all(pos[(j+t)%p]==neg[j] for j in range(p)) == ((t-1-a-b)%p==0)
                        assert all(pos[(w-1-j+t)%p]==neg[j] for j in range(p)) == ((w+t)%p==0)
                        iff+=2
    rng=random.Random(819669)
    cases=0
    for _ in range(240):
        w=rng.randrange(1,100)
        reached=rng.randrange(w+1)
        primes=(3,5,7,11,13,17,19)
        refs=[]
        counts=Counts()
        for p in primes:
            a,b=rng.randrange(p),rng.randrange(p)
            assert lib.shift_add(C.byref(counts),w,reached,p,a,b)
            pattern=[int(j==a)+int(j==b) for j in range(p)]
            neg=[pattern[-1-j] for j in range(p)]
            refs.append((p,pattern,neg))
        assert counts.total==sum(neg[j%p] for p,_,neg in refs for j in range(reached))
        for t in range(-limit,limit+1):
            for rev,out in [(False,counts.forward),(True,counts.reverse)]:
                expected=0
                for p,pos,neg in refs:
                    src=lambda j: w-1-j+t if rev else j+t
                    if all(neg[j]==pos[src(j)%p] for j in range(p)):
                        expected+=sum(neg[j%p] for j in range(reached) if 0<=src(j)<w)
                assert out[t+limit]==expected,(w,reached,t,rev)
                cases+=1
    (HERE/"shift_oracle.json").write_text(json.dumps(dict(full_period_equalities=iff,overlap_checks=cases))+"\n")


def run():
    fix=json.loads((HERE/"shift_build.json").read_text())
    assert all(ident(Path(p))==v for p,v in fix["sha256"].items())
    raw=[]; audit=[]
    env=dict(os.environ,RESIDUE_LIB=str(RESIDUAL))
    for panel in ("k","l"):
        for i,c in sorted(inputs(panel).items()):
            proc=subprocess.run([str(SERVICE),"tifafull","1",str(RUST),str(A4)],env=env,
                                input=c["n_hex"]+"\n",capture_output=True,text=True,timeout=30,check=True)
            setup,r,rss=proc.stdout.splitlines()
            assert setup.startswith("setup\t") and rss.startswith("rss\t")
            fields=r.split("\t")
            validate(fields,c["factors"],int(c["max_exponent"]),int(c["n_hex"],16),"tifa")
            assert len(fields)==15 and fields[14]=="0"
            count=unused=0
            for line in proc.stderr.splitlines():
                if line=="SHIFT0":
                    unused+=1
                    continue
                assert line.startswith("SHIFT "),line
                values=list(map(int,line.split()[1:]))
                x=dict(zip(FIELDS,values,strict=True)); count+=1
                assert 0<=x["scanned"]<=x["filled"]<=x["width"]
                for prefix in ("","filled_"):
                    assert max(x[prefix+"forward"],x[prefix+"reverse"])<=x[prefix+"hits"]
                raw.append(dict(panel=panel,id=i,ordinal=count,**x))
            audit.append(dict(id=i,negative_halves=count,positive_only=unused,a4=int(fields[7])))
    headers=["panel","id","ordinal",*FIELDS]
    with gzip.GzipFile(HERE/"shift_polynomials.tsv.gz","wb",mtime=0) as fp:
        fp.write(("\t".join(headers)+"\n").encode())
        for x in raw: fp.write(("\t".join(str(x[k]) for k in headers)+"\n").encode())
    summary={}
    for pane in ("k","l","pooled"):
        rows=[r for r in raw if pane=="pooled" or pane==r["panel"]]
        sums=Counter()
        for r in rows:
            for x in ["hits","filled_hits","forward","filled_forward","reverse","filled_reverse"]: sums[x]+=r[x]
            sums["best"]+=max(r["forward"],r["reverse"])
            sums["paid_best"]+=max(r["filled_forward"],r["filled_reverse"])
            sums["partial"]+=(r["scanned"]!=r["width"])
            sums["short_scan"]+=(r["scanned"]!=r["filled"])
            sums["multi_chunk"]+=(r["chunks"]>1)
            sums["bucketed"]+=r["buckets"]
        summary[pane]=dict(negative_polynomials=len(rows),**sums)
    result=dict(positive_only=sum(a["positive_only"] for a in audit),inputs=len(audit),a4=sum(a["a4"] for a in audit),summary=summary,
                requests=audit,sha256=ident(HERE/"shift_polynomials.tsv.gz"))
    (HERE/"shift_counts.json").write_text(json.dumps(result,indent=2)+"\n")
    print(result["positive_only"],json.dumps(summary))


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("action",choices=["build","oracle","run"])
    args=p.parse_args()
    {"build":build,"oracle":oracle,"run":run}[args.action]()
