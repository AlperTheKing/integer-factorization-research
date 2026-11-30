"""Check external factor-backend calls, submitted bases, A4 counts and complete outputs."""
import hashlib
import json
import math
from pathlib import Path
import subprocess

from driver_check import A4, HERE, RUST
from hybrid_build import NEW, OUT

METHODS = ("direct", "parifull", "hrust", "hgmp", "hpari", "hflint")
SPY = r"""
#include <stdio.h>
#include "driver.h"
#include <flint/fmpz.h>
#include <flint/fmpz_factor.h>

void traced_flint_factor(fmpz_factor_t out, const fmpz_t n)
{
    mpz_t x;
    mpz_init(x);
    fmpz_get_mpz(x, n);
    gmp_fprintf(stderr, "backend\tflint\t%Zx\n", x);
    mpz_clear(x);
    fmpz_factor(out, n);
}
long traced_pari_factor(struct entry **out, mpz_srcptr n)
{
    gmp_fprintf(stderr, "backend\tpari\t%Zx\n", n);
    return pp_pari_factor(out, n);
}
"""


def sha(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def main():
    manifest = json.loads((HERE/"hybrid_build.json").read_text())
    assert sha(NEW/"driver.c") == manifest["sha256"]["generated_driver.c"]
    assert sha(NEW/"driver") == manifest["sha256"]["driver"]
    native = json.loads((HERE/"driver_build.json").read_text())
    assert native["sha256"]["driver"] == sha(OUT/"driver")
    recipe = manifest["command"]
    tags = recipe.index(str(NEW/"driver.c"))
    spy_c, obj, exe = NEW/"hybrid_spy.c", NEW/"traced_driver.o", NEW/"traced_driver"
    spy_c.write_text(SPY)
    compile = recipe[:tags]
    subprocess.run([*compile, "-Dfmpz_factor=traced_flint_factor", "-Dpp_pari_factor=traced_pari_factor",
                    "-c", NEW/"driver.c", "-o", obj], check=True)
    link = recipe[tags+1:]; link[link.index("-o")+1] = str(exe)
    subprocess.run([*compile, obj, spy_c, *link], check=True)
    cases = [{}, {2:1}, {2:6}, {3:3,11:3}, {2:5,3:7}, {1009:36}, {1009:18,1013:12},
             {19:1,1009:12}, {2:61,1013:61}, {1009:17,1013:19}]
    ns = [math.prod(p**k for p,k in f.items()) for f in cases]
    text = "".join(f"{n:x}\n" for n in ns)
    counts={}; decisions=0
    for meth in METHODS:
        counts[meth] = {"flint":0, "pari":0}
        for cap in ("1","2"):
            proc = subprocess.run([exe,meth,cap,RUST,A4],input=text,text=True,capture_output=True,check=True)
            rows = [line.split("\t") for line in proc.stdout.splitlines() if line.startswith("row\t")]
            calls = [line.split("\t") for line in proc.stderr.splitlines() if line.startswith("backend\t")]
            assert len(rows) == len(calls) == len(cases)
            for factors, n, row, (_,name,operand) in zip(cases,ns,rows,calls):
                e = math.gcd(*factors.values()) if factors else 1
                route = ("flint" if meth=="direct" else "pari" if meth=="parifull" or e==1 else "flint")
                degree = 1 if meth in ("direct","parifull") else e
                b = math.prod(p**(k//degree) for p,k in factors.items())
                assert name==route and int(operand,16)==b and b**degree==n
                assert int(row[6])==degree and int(row[7])==len(factors)
                assert row[8]==",".join(f"{p:x}^{k}" for p,k in sorted(factors.items()))
                counts[meth][route]+=1
                decisions+=int(row[7])
    data=dict(requests=len(METHODS)*2*len(cases),decisions=decisions,backend_calls=counts,
              sha256={p.name:sha(p) for p in (Path(__file__), NEW/"driver.c", NEW/"driver", exe)})
    (HERE/"hybrid_check.json").write_text(json.dumps(data,indent=2)+"\n")
    print(json.dumps(counts))


if __name__=="__main__":
    main()
