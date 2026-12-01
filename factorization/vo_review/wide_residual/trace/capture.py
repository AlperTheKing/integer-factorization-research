"""Capture index-only native VO rows for the eight existing 200-bit gate products."""
import argparse
import csv
import gzip
import hashlib
import io
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[1] / "measure"
PINS = {
    "vo_siqs208.c": "ce51ed51f7675de755d9bd48952fa40f1c81b2c80da5251acee6d3d3edbc1c8b",
    "vo_siqs208.h": "c961da9eb5388c5b49c80f01ebb80301bc3512180b1b3424d65dd4129063f04d",
    "gate_inputs.tsv": "1881850b9d5b2997df3642e9c1c4e6d6758a2e4eadcc8010d2632374e9ecb570",
    "gate_work.tsv": "52d70ab21b2441cb4cda832f61b58942f179136a7b58130f760d3754c4d3404f",
}
COUNTERS = "families polys cands surv_cands full_rels lp1_rels lp2_rels lp2_splits lp_cycles deps_tested".split()


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def attach(s, anchor, extra, before=False):
    if s.count(anchor) != 1:
        raise ValueError(anchor)
    return s.replace(anchor, extra+anchor if before else anchor+extra)


def observe(s):
    s = attach(s, "static __attribute__((noinline)) void evaluate_poly_candidates208(",
               (HERE/"probe.inc").read_text()+"\n", True)
    s = attach(s, "            ctx->n_poly_cands = nc;",
               "\n            wide_begin(ctx,fam,poly,signed_k,A,B_cur,C_cur,M,W,pmax,L1,L2);")
    s = attach(s, "        ctx->surv_pos[n_surv] = pos;", "\n        wide_flags[pos] |= 1;")
    s = attach(s, "        uint32_t pos = ctx->surv_pos[c];", "\n        wide_flags[pos] |= 2;")
    s = attach(s, "        if (q64 > 1) {\n            if (q64 > L2) continue;",
               "        wide_flags[pos] |= 4; wide_residue[pos] = q64 == 1 ? lp1 : q64;\n", True)
    s = attach(s, "        accept_relation208(ctx, ridx, use_2lp, N, st);",
               "        wide_flags[pos] |= 8; wide_lp1[pos] = lp1; wide_lp2[pos] = lp2;\n"
               "        wide_validate(ctx,r,A,B,C,x);\n", True)
    return attach(s,"#ifdef VO208_TIME_PHASES\n            if (stats) stats->ms_eval",
                  "            wide_end(ctx);\n",True)


def read(path):
    with path.open() as f:
        return list(csv.DictReader(f,delimiter="\t"))


def packed(data, dest):
    with dest.open("wb") as out:
        with gzip.GzipFile(filename="",fileobj=out,mode="wb",compresslevel=6,mtime=0) as gz:
            gz.write(data)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source",type=Path)
    cli.add_argument("--out",type=Path,default=HERE)
    args=cli.parse_args()
    out=args.out.resolve()
    out.mkdir(parents=True,exist_ok=True)
    source=args.source.resolve()
    for fname,h in PINS.items():
        f = (DATA if fname.endswith(".tsv") else source)/fname
        if digest(f) != h:
            raise ValueError(f)
    inputs=[r for r in read(DATA/"gate_inputs.tsv") if r["bits"]=="200"]
    assert [int(r["idx"]) for r in inputs] == list(range(8))
    prior={int(r["idx"]):[int(r[k]) for k in COUNTERS] for r in read(DATA/"gate_work.tsv")
           if r["bits"]=="200" and r["arm"]=="base"}
    meta=io.StringIO()
    w=csv.writer(meta,delimiter="\t",lineterminator="\n")
    w.writerow(["idx","n","k","m","w","pmax","l1","l2","f","divisor",*COUNTERS])
    bases=bytearray(b"idx\tindex\tp\tweight\n")
    with tempfile.TemporaryDirectory() as temp:
        tmp=Path(temp)
        (tmp/"numbers.h").write_text('static const char *const wide_moduli[] = {\n' +
            ''.join('    "'+r["n"]+'",\n' for r in inputs) + '};\n')
        shutil.copyfile(source/"vo_siqs208.h",tmp/"vo_siqs208.h")
        original=(source/"vo_siqs208.c").read_text()
        for arm,code in [("stock",original),("observed","#define WIDE_OBSERVED 1\n"+observe(original))]:
            src=tmp/f"{arm}.c"
            src.write_text(code+'\n'+(HERE/"main.inc").read_text())
            subprocess.run(["clang","-O3","-DNDEBUG","-fno-vectorize","-fno-slp-vectorize",
                            str(src),"-lm","-o",str(tmp/arm)],check=True)
        for r in inputs:
            idx=int(r["idx"])
            ctl=subprocess.run([str(tmp/"stock"),str(idx),str(tmp/"b")],capture_output=True,check=True)
            run=subprocess.run([str(tmp/"observed"),str(idx),str(tmp/"b")],capture_output=True,check=True)
            info=run.stderr.decode().splitlines()
            assert len(info)==2 and info[0].startswith("plan ") and info[1]+"\n"==ctl.stderr.decode()
            assert len(run.stdout.splitlines())==prior[idx][1]+1
            word,g,*counts=info[1].split()
            assert word=="result" and g in (r["p"],r["q"]) and list(map(int,counts))==prior[idx]
            w.writerow([idx,r["n"],*info[0].split()[1:],g,*counts])
            bases.extend((tmp/"b").read_bytes())
            packed(run.stdout,out/f"rows-{idx}.tsv.gz")
            (out/"meta.tsv").write_text(meta.getvalue())
            packed(bases,out/"bases.tsv.gz")
            print(f"checked fixture {idx}",flush=True)
    names=["meta.tsv","bases.tsv.gz",*(f"rows-{i}.tsv.gz" for i in range(8))]
    print(json.dumps({name:digest(out/name) for name in names},indent=2))


if __name__ == "__main__":
    main()
