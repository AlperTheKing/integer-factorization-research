"""Check exact projective gcds and the complete scalar driver. No timings are scored."""
from collections import Counter, defaultdict
import json
import math
import os
from pathlib import Path
import subprocess

from carry_build import BINARY, CARRY, DEST, DISPATCH, HERE, SOURCES, ident
from tifa_check import A4, RESIDUAL, RUST, validate
from tifa_run import inputs


def exact_counts():
    counts = Counter()
    for n in range(9,200,2):
        if all(n % d for d in range(2,math.isqrt(n)+1)):
            continue
        counts["moduli"] += 1
        base = [p for p in (2,3,5,7,11,13,17,19) if n % p]
        partial = defaultdict(list)
        rows = []
        for u in range(1,65):
            w = u*u-n
            if not w:
                continue
            r = abs(w)
            for p in base:
                while r % p == 0:
                    r //= p
            if r == 1:
                rows.append((u,1,w,u))
            elif math.gcd(r,n)==1:
                for old,v in partial[r]:
                    z = u*old
                    rows.append((z,r,w*v//(r*r),z*pow(r,-1,n)%n))
                    counts["unit_matches"] += 1
                partial[r].append((u,w))
        for i,(z,r,w,u) in enumerate(rows):
            for t,h,v,b in [(1,1,1,1),*rows[:i]]:
                if r*h == 1 or w*v <= 0:
                    continue
                y = math.isqrt(w*v)
                if y*y != w*v:
                    continue
                g = tuple(math.gcd(u*b+s*y,n) for s in (-1,1))
                assert g == tuple(math.gcd(z*t+s*r*h*y,n) for s in (-1,1))
                counts["dependencies"] += 1
                counts["productive"] += any(1<a<n for a in g)
    assert counts == dict(moduli=54,unit_matches=289,dependencies=667,productive=251)
    return counts


def check():
    design = json.loads((HERE/"carry_build.json").read_text())
    assert all(ident(Path(p))==digest for p,digest in design["files"].items())
    fixture = DEST / "fixture"
    cmd = design["commands"][0]
    flags = cmd[1:cmd.index("-c")]
    archive = json.loads((DISPATCH/"tifa_build.json").read_text())["archive"]
    subprocess.run([cmd[0],*flags,"-I"+str(SOURCES/"utils/include"),str(HERE/"carry_fixture.c"),
                    str(DEST/"bernsteinisms.o"),str(DEST/"lindep.o"),str(DEST/"carry.o"),
                    archive,"-L/opt/homebrew/opt/gmp/lib","-lgmp","-lpthread","-lm",
                    "-o",str(fixture)],check=True)
    fixture_output = subprocess.check_output([fixture],text=True).strip()
    actual = Counter()
    for panel in "kl":
        cases = list(inputs(panel).values())
        data = "".join(c["n_hex"]+"\n" for c in cases)
        for name,driver in (("carry",CARRY),("stock",BINARY)):
            proc = subprocess.run([driver,"tifafull","1",str(RUST),str(A4)],input=data,
                env=dict(os.environ,RESIDUE_LIB=str(RESIDUAL)),text=True,capture_output=True,
                timeout=25,check=True)
            setup,*lines,rss = proc.stdout.splitlines()
            assert setup.startswith("setup\t") and rss.startswith("rss\t")
            for case,line in zip(cases,lines,strict=True):
                row = line.split("\t")
                validate(row,case["factors"],int(case["max_exponent"]),int(case["n_hex"],16),"tifa")
                actual[name+"_requests"] += 1
                actual[name+"_a4_calls"] += int(row[7])
                actual[name+"_fallbacks"] += int(row[14])
    receipt = dict(fixture=fixture_output, exact=exact_counts(), complete=actual,
                   sha256={p.name:ident(p) for p in (CARRY,fixture,HERE/"carry_fixture.c",Path(__file__))})
    (HERE/"carry_check.json").write_text(json.dumps(receipt,indent=2)+"\n")
    print(json.dumps(receipt))


if __name__=="__main__":
    check()
