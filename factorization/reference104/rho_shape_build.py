"""Link the Rust walk into the same general-input service used for shape controls."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

from hybrid_shape_build import ARMS, HERE, replace

RHO = ("rho511","rho2047","rho8191")


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def build(args):
    out = args.out
    out.mkdir()
    for n in ARMS:
        (out/(n+".dylib")).symlink_to(args.source/(n+".dylib"))
    (out/"empty").mkdir()
    (out/"direct.cfg").write_text("0 0\n")
    body=(args.source/"service.c").read_text()
    names="{"+",".join('"'+s+'"' for s in ARMS)+"}"
    body=replace(body,names,"{"+",".join('"'+s+'"' for s in (*ARMS,*RHO))+"}")
    for src,dst in (("fixed=7","fixed=10"),("engine>=7","engine>=10"),("load[7]","load[10]"),
                    ("fixed>=7","fixed>=10"),("solve[7]","solve[10]")):
        body=replace(body,src,dst)
    assert body.count("i<7;")==2
    body=body.replace("i<7;","i<10;")
    body=replace(body,"factor_fn solve[10]={0};","if (load[7] || load[8] || load[9]) load[1]=1;\n    factor_fn solve[10]={0};")
    body=replace(body,"if(!load[i]) continue;","if(!load[i] || i>=7) continue;")
    body=replace(body,"int raw=solve[arm](n,p,q);", """int raw;
        if (arm < 7) raw=solve[arm](n,p,q);
        else {
            extern uint64_t rho_shape_divisor(uint64_t,uint64_t,uint32_t);
            static const uint32_t budgets[]={511,2047,8191};
            uint64_t d=0;
            if (mpz_sizeinbase(n,2)<=128)
                d=rho_shape_divisor(mpz_getlimbn(n,1),mpz_getlimbn(n,0),budgets[arm-7]);
            if(d>1 && mpz_cmp_ui(n,d)>0 && mpz_divisible_ui_p(n,d)) {
                mpz_set_ui(p,d);
                mpz_divexact_ui(q,n,d);
                raw=2;
            } else raw=solve[1](n,p,q);
        }""")
    (out/"runner.c").write_text(body)
    flags=["rustc","--edition=2021","-C","opt-level=3","-C","panic=abort","-C","target-cpu=generic",
           "-C","no-vectorize-loops","-C","no-vectorize-slp"]
    subprocess.run([*flags,"--crate-type=staticlib",HERE/"rho_shape.rs","-o",out/"rho.a"],check=True)
    subprocess.run([*flags,"--crate-type=cdylib","--cfg","rho_arithmetic_qa",HERE/"rho_shape.rs",
                    "-o",out/"check.dylib"],check=True)
    prefixes=[args.flint,args.gmp,args.mpfr]
    subprocess.run(["clang","-O3","-fno-vectorize","-fno-slp-vectorize","-DNDEBUG","-std=c11",
                    *["-I"+str(p/"include") for p in prefixes],*["-L"+str(p/"lib") for p in prefixes],
                    out/"runner.c",args.source/"libroute.a",out/"rho.a","-lflint","-lgmp","-lpthread",
                    "-ldl","-o",out/"runner"],check=True)
    files=[out/"runner",out/"check.dylib",*[out/(n+".dylib") for n in ARMS]]
    (out/"build.json").write_text(json.dumps({p.name:digest(p) for p in files},indent=2)+"\n")


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("source","flint","gmp","mpfr","out"):
        p.add_argument(key,type=lambda s:Path(s).resolve())
    build(p.parse_args())
