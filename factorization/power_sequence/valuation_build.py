"""Generate deterministic known-degree cosets and build the scalar GMP library."""
from itertools import product
from pathlib import Path
from math import gcd
import argparse
import hashlib
import json
import os
import platform
import subprocess
import sys

HERE = Path(__file__).resolve().parent
PRIOR = HERE.parent / "power_decomposition"
sys.path.insert(0, str(PRIOR))
from residue_oracle import best_wheel, FILTERS

LIMITS = ((1 << 28)-1, (1 << 24)-1, (1 << 20)-1, (1 << 17)-1)
DEGREES = range(2, 129)
STEPS = 4096


def plans():
    for degree in DEGREES:
        for bound in LIMITS:
            steps, h, modulus, factors = best_wheel(degree, bound)
            if steps > STEPS:
                continue
            local = [{pow(x, degree, pp) for x in range(1, pp) if x%p} for p,pp in factors]
            coeffs = [modulus//pp * pow(modulus//pp, -1, pp) for _,pp in factors]
            images = sorted({sum(x*c for x,c in zip(roots,coeffs)) % modulus for roots in product(*local)})
            primes = [p for p,_ in factors]
            assert len(images) == h and ((bound+modulus-1)//modulus)*h == steps
            filters = sorted((p for p in FILTERS if p not in primes and gcd(p-1,degree)>1),
                              key=lambda p: (-gcd(p-1,degree), p))[:3]
            yield degree, bound, steps, modulus, primes, images, filters
            break


def generate(path):
    tables=list(plans())
    keys=sorted({(q,gcd(q-1,e)) for e,_,_,_,_,_,filters in tables for q in filters})
    physical=sum(q*2 for q,_ in keys)
    with path.open("w") as out:
        for q,h in keys:
            values=[pow(x,(q-1)//h,q) for x in range(q)]
            out.write(f"static C_{q}_{h}: [u16; {q}] = {values};\n")
        out.write("static WHEELS: &[Wheel] = &[\n")
        for degree,bound,steps,modulus,primes,images,filters in tables:
            tests=",".join(f"Filter {{ q: {q}, colors: &C_{q}_{gcd(q-1,degree)} }}" for q in filters)
            physical+=4*(len(images)+len(primes))
            out.write(f"Wheel {{ e:{degree}, bound:{bound}, steps:{steps}, modulus:{modulus}, "
                      f"primes:&{primes}, images:&{images}, filters:&[{tests}] }},\n")
        out.write("];\n")
    return dict(wheels=len(tables),scalar_array_bytes=physical,wheel_source_sha=sha(path),
                bound_counts={str(x):sum(row[1]==x for row in tables) for x in LIMITS})


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,default=Path("/tmp").resolve()/"power-sequence")
    parser.add_argument("--gmp-lib",type=Path,default=Path(os.getenv("GMP_LIB","/opt/homebrew/opt/gmp/lib")))
    args=parser.parse_args()
    args.out.mkdir(exist_ok=True,parents=True)
    source=args.out/"valuation_tables.rs"
    metadata=generate(source)
    ext="dylib" if platform.system()=="Darwin" else "so"
    lib=args.out/f"libvaluation.{ext}"
    cmd=["rustc","--edition=2021","--crate-type=cdylib","-C","opt-level=3","-C","panic=abort",
         "-C","target-cpu=generic","-C","no-vectorize-loops","-C","no-vectorize-slp",
         "-L","native="+str(args.gmp_lib),str(HERE/"valuation.rs"),"-o",str(lib)]
    subprocess.run(cmd,env={**os.environ,"VALUATION_TABLES":str(source.resolve())},check=True)
    metadata.update(command=cmd,compiler=subprocess.check_output(["rustc","-V"],text=True).strip(),
                    sha256={f.name:sha(f) for f in (HERE/"valuation.rs",Path(__file__),PRIOR/"residue_oracle.py",
                                                     args.gmp_lib/f"libgmp.{ext}",lib)})
    (HERE/"valuation_build.json").write_text(json.dumps(metadata,indent=2)+"\n")
    print(metadata["bound_counts"],"table payload",metadata["scalar_array_bytes"],"binary",metadata["sha256"][lib.name])
