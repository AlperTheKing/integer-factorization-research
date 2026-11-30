"""Build the matched trial-prime proof-reuse comparison without altering wide."""
import argparse
import json
from pathlib import Path
import subprocess
from solver_build import HERE, sha


def edit(src, before, after):
    if src.count(before)!=1:
        raise ValueError(f"Unexpected frozen source block: {before}")
    return src.replace(before, after)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for param in ("flint","pari","gmp","mpfr","openssl","out"):
        ap.add_argument(param,type=lambda s:Path(s).resolve())
    a=ap.parse_args()
    a.out.mkdir(exist_ok=True)
    frozen=json.loads((HERE/"wide-build.json").read_text())["sha256"]
    for name in ("wide.rs","wide_native.c","wide_pari.c"):
        assert any(Path(k).name==name and h==sha(HERE/name) for k,h in frozen.items())
    wrapped=(HERE/"wide_native.c").read_text()
    wrapped=edit(wrapped,"A4_EXACT, PARI };","A4_EXACT, PARI, OPENSSL_TEST, GMP_MR };")
    wrapped=edit(wrapped,"int wide_init(","extern int reuse_openssl_init(void);\n"
                 "extern int reuse_openssl(mpz_srcptr);\nextern int reuse_gmp_mr(mpz_srcptr);\n\nint wide_init(")
    wrapped=edit(wrapped,"    if (method == FLINT) return 1;",
                 "    if (method == OPENSSL_TEST) return reuse_openssl_init();\n"
                 "    if (method == FLINT || method == GMP_MR) return 1;")
    wrapped=edit(wrapped,"    if (method==FLINT) return exact_flint(x);",
                 "    if (method==OPENSSL_TEST) return reuse_openssl(x);\n"
                 "    if (method==GMP_MR) return reuse_gmp_mr(x);\n"
                 "    if (method==FLINT) return exact_flint(x);")
    wrapped=edit(wrapped,"*pv=decide(method,p);","*pv=1;  /* The Eratosthenes table certifies this divisor. */")
    wrapper=a.out/"reuse_native.c"
    wrapper.write_text(wrapped)
    driver=(HERE/"wide.rs").read_text()
    driver=edit(driver,'        "pari" => 5,','        "pari" => 5,\n        "openssl" => 6,\n        "gmp_mr128" => 7,')
    driver=edit(driver,"sqft128, flint, a4_exact, pari","sqft128, flint, a4_exact, pari, openssl, gmp_mr128")
    rs=a.out/"reuse.rs"
    rs.write_text(driver)
    cc=["clang","-std=c11","-O3","-fno-vectorize","-fno-slp-vectorize",
        *["-I"+str(prefix/"include") for prefix in (a.flint,a.pari,a.gmp,a.mpfr,a.openssl)]]
    commands=[];objects=[]
    for src in (wrapper,HERE/"wide_pari.c",HERE/"reuse_controls.c"):
        obj=a.out/(src.stem+".o")
        commands.append([*cc,"-c",str(src),"-o",str(obj)])
        objects.append(obj)
    pari=a.pari/"lib/libpari.a"
    assert any(Path(k).name==pari.name and v==sha(pari) for k,v in frozen.items())
    crypto=a.openssl/"lib/libcrypto.a"
    exe=a.out/"runner"
    cmd=["rustc","--edition=2021","-C","opt-level=3","-C","panic=abort",
         "-C","target-cpu=generic","-C","no-vectorize-loops","-C","no-vectorize-slp",
         str(rs),*["-Clink-arg="+str(o) for o in [*objects,pari,crypto]]]
    for d in (a.flint/"lib",a.gmp/"lib"):
        cmd+=["-L","native="+str(d),"-Clink-arg=-Wl,-rpath,"+str(d)]
    cmd+=["-l","dylib=flint","-l","dylib=gmp","-o",str(exe)]
    commands.append(cmd)
    for command in commands: subprocess.run(command,check=True)
    files=[HERE/p for p in ("wide.rs","wide_pari.c","wide_native.c","reuse_build.py","reuse_controls.c","solver_build.py","wide-build.json")]
    files.extend([wrapper,rs,a.flint/"lib/libflint.dylib",pari,crypto,a.gmp/"lib/libgmp.dylib",exe])
    (a.out/"reuse-build.json").write_text(json.dumps(dict(commands=commands,
        sha256={str(f):sha(f) for f in files}),indent=2)+"\n")


if __name__=="__main__":
    main()
