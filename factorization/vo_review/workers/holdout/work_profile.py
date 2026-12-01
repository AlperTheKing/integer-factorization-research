"""Pair the public upstream diagnostic counters with the audited VO polynomial counts."""
import csv
import gzip
import json
import re
import subprocess
import tempfile
from pathlib import Path

from build import HERE, PANEL, PANEL_SHA, source_check

PROGRAM = r'''
#include <stdio.h>
#include <gmp.h>
#include "siqs.h"
#include "products.h"

int main(void) {
    for (size_t i=0; i<sizeof(products)/sizeof(products[0]); i++) {
        mpz_t n;
        mpz_init_set_str(n,products[i],16);
        printf("BEGIN %zu\n",i);
        uint32_t count=0;
        mpz_t *f=gmp_siqs(n,&count,0,1,1,0);
        if (!f || count!=2) return 1;
        gmp_printf("END %zu %Zx %Zx\n",i,f[0],f[1]);
        gmp_siqs_free(f,count);
        mpz_clear(n);
    }
    return 0;
}
'''


def table(path):
    with path.open() as f:
        return list(csv.DictReader(f,delimiter="\t"))


def capture(rows):
    refs=json.loads((HERE/"references/pins.json").read_text())
    upstream=Path("/private/tmp/vo-first-factor-refs/msiqs.dylib")
    src=Path("/private/tmp/asal-reference104-msiqs")
    gmp=Path("/opt/homebrew/Cellar/gmp/6.3.0")
    source_check(upstream,refs["sha256"][str(upstream)])
    source_check(src/"siqs.h",refs["upstream_sources"]["siqs.h"])
    with tempfile.TemporaryDirectory() as d:
        tmp=Path(d)
        (tmp/"products.h").write_text("static const char *products[]={\n"+
            "".join(f'\"{r["n_hex"]}\",\n' for r in rows)+"};\n")
        (tmp/"profile.c").write_text(PROGRAM)
        binary=tmp/"profile"
        subprocess.run(["clang","-O2",f"-I{src}",f"-I{gmp/'include'}",tmp/"profile.c",
                        upstream,gmp/"lib/libgmp.dylib","-o",binary],check=True)
        run=subprocess.run([binary],cwd=tmp,text=True,capture_output=True,check=True,timeout=120)
    assert not run.stderr,run.stderr
    (HERE/"upstream_counters.txt.gz").write_bytes(gzip.compress(run.stdout.encode(),mtime=0))


def main():
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture",action="store_true")
    parser.add_argument("--capture-only",action="store_true",help="collect the independent upstream observer first")
    args=parser.parse_args()
    source_check(PANEL,PANEL_SHA)
    rows=table(PANEL)
    if args.capture or args.capture_only:
        capture(rows)
    if args.capture_only:
        return
    text=gzip.decompress((HERE/"upstream_counters.txt.gz").read_bytes()).decode()
    endpoints=table(HERE/"endpoints.tsv")
    assert len(endpoints)==len(rows)==24
    output=[]
    for i,(r,ep) in enumerate(zip(rows,endpoints)):
        block=re.search(rf"^BEGIN {i}\n(.*?)^END {i} ([a-f0-9]+) ([a-f0-9]+)$",text,re.M|re.S)
        assert block and sorted(map(lambda x:int(x,16),block.groups()[1:]))==[int(r[k],16) for k in ("p_hex","q_hex")]
        assert ep["fixture"]==str(i) and all(ep[k]==r[k] for k in ("bits","seed","group","index"))
        data=block[1]
        q,fb,m=map(int,re.search(r"q (\d+), FB (\d+), M (\d+)",data).groups())
        k=int(re.search(r"siqs mult (\d+),",data)[1])
        fam,polys,candidates,free=map(int,re.search(r"used (\d+) families, (\d+) polynomials, (\d+) candidates, (\d+) LP-free",data).groups())
        output.append(dict(fixture=i,n_hex=r["n_hex"],bits=r["bits"],group=r["group"],seed=r["seed"],index=r["index"],
                           vo_k=ep["k"],vo_polys=ep["serial_polys"],vo_accepted=ep["rows"],upstream_k=k,
                           upstream_degree=q,upstream_base=fb,upstream_half_interval=m,upstream_families=fam,
                           upstream_polys=polys,upstream_candidates=candidates,upstream_lp_free=free))
    with (HERE/"work_profile.tsv").open("w") as f:
        writer=csv.DictWriter(f,output[0],delimiter="\t",lineterminator="\n")
        writer.writeheader()
        writer.writerows(output)
    print("Checked upstream public diagnostics and labelled factor pairs for",len(rows),"products")


if __name__=="__main__":
    main()
