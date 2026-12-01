"""Capture existing sieve states on the eight fixed, labelled research inputs."""
import argparse
import contextlib
import csv
import ctypes as ct
import gzip
import hashlib
from math import isqrt
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
REVIEW = HERE.parent.parent
sys.path.insert(0, str(REVIEW / "measure"))
sys.path.insert(0, str(REVIEW / "audit"))
from run import Solver, bind, COUNTS
from audit import prove_primes

C_SHA = "ce51ed51f7675de755d9bd48952fa40f1c81b2c80da5251acee6d3d3edbc1c8b"
H_SHA = "c961da9eb5388c5b49c80f01ebb80301bc3512180b1b3424d65dd4129063f04d"
INPUT_SHA = "1881850b9d5b2997df3642e9c1c4e6d6758a2e4eadcc8010d2632374e9ecb570"
WORK_SHA = "52d70ab21b2441cb4cda832f61b58942f179136a7b58130f760d3754c4d3404f"
COLUMNS = ("idx n ordinal family poly k a b c m w pmax l1 l2 fb_size sieve_start "
           "max_cof_log use_2lp cap raw para tile status").split()
BASE_HEADER = b"idx\tindex\tp\tweight\n"


def hash_file(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda:stream.read(1024*1024), b""):
            h.update(block)
    return h.hexdigest()


def checked(path, expected):
    if hash_file(path) != expected:
        raise ValueError(f"unexpected revision of {path}")
    return path


def attach(src, anchor, extra, before=False):
    if src.count(anchor) != 1:
        raise ValueError(f"unexpected source around {anchor}")
    return src.replace(anchor, extra + anchor if before else anchor + extra)


def build(source, tmp):
    original = checked(source/"vo_siqs208.c",C_SHA)
    header = checked(source/"vo_siqs208.h",H_SHA)
    shutil.copyfile(header,tmp/header.name)
    s = original.read_text()
    s = attach(s,"static __attribute__((noinline)) void evaluate_poly_candidates208(",
               (HERE/"probe.inc").read_text()+"\n",before=True)
    s = attach(s,"            run_sieve_tiers208(ctx, W, q_sorted, q_cnt);",
               "\n            grid_start(ctx,N,fam,poly,signed_k,A,B_cur,C_cur,M,W,pmax,L1,L2,"
               "max_cof_log15,par->use_2lp);")
    s = attach(s,"            ctx->n_poly_cands = nc;",
               "\n            if (grid_record) for (int ci=0; ci<nc; ++ci) grid_status[ctx->cand_pos[ci]] |= 1;")
    s = attach(s,"        ctx->surv_pos[n_surv] = pos;",
               "\n        if (grid_record) grid_status[pos] |= 2;")
    s = attach(s,"        uint32_t pos = ctx->surv_pos[c];",
               "\n        if (grid_record) grid_status[pos] |= 32;")
    s = attach(s,"        accept_relation208(ctx, ridx, use_2lp, N, st);",
               "        grid_stored(pos,lp1,lp2);\n",
               before=True)
    s = attach(s,"#ifdef VO208_TIME_PHASES\n            if (stats) stats->ms_eval",
               "            grid_end(W);\n",before=True)
    probe = tmp/"observed.c"
    probe.write_text(s)
    for name, path in (("stock",original),("observed",probe)):
        subprocess.run(["clang","-dynamiclib","-O3","-DNDEBUG","-fno-vectorize",
                        "-fno-slp-vectorize",str(path),"-lm","-o",str(tmp/f"{name}.dylib")],check=True)


def input_rows():
    def read(name, pin):
        path = checked(REVIEW/"measure"/name, pin)
        with path.open() as f:
            return [r for r in csv.DictReader(f,delimiter="\t") if r["bits"]=="130"]
    totals = {int(r["idx"]): tuple(int(r[k]) for k in COUNTS)
              for r in read("gate_work.tsv",WORK_SHA) if r["arm"]=="base"}
    return [(int(r["idx"]),int(r["n"]),int(r["p"]),int(r["q"]),totals[int(r["idx"])])
            for r in read("gate_inputs.tsv",INPUT_SHA)]


def chosen(total):
    return {j*total//4+d for j in range(4) for d in (0,1)}


def admissible_primes(discriminant, limit):
    """Independent sieve of primes for which the signed discriminant is a square."""
    flags=bytearray([1])*(limit+1)
    flags[:2]=b"\0\0"
    for p in range(2,isqrt(limit)+1):
        if flags[p]:
            for multiple in range(p*p,limit+1,p):
                flags[multiple]=0
    return [p for p in range(3,limit+1,2)
            if flags[p] and pow(discriminant%p,(p-1)//2,p) in (0,1)]


def check_rows(path, n, idx, total, all_polys, sample_out, whole_out, original, stored):
    sampled = chosen(total)
    seen = set()
    events = [0,0,0,0]
    with path.open("rb") as f:
        for line in f:
            fields=line.rstrip(b"\n").split(b"\t")
            if len(fields)!=len(COLUMNS):
                raise ValueError("bad capture record")
            data = dict(zip(COLUMNS,fields))
            meta = {k:int(data[k]) for k in COLUMNS[:-4]}
            o = meta["ordinal"]
            assert o not in seen and meta["idx"]==idx and meta["n"]==n
            seen.add(o)
            a,b,c,k,m,w = (meta[x] for x in ("a","b","c","k","m","w"))
            assert b*b-2*a*c==k*n and w==2*m and m==5120 and a>0
            assert meta["fb_size"]==500 and meta["use_2lp"]==0
            assert meta["l2"]==meta["l1"]==20*meta["pmax"]<meta["pmax"]**2
            vertex = -b//(2*a)
            positions = {-m,m-1,*[x for x in (vertex,vertex+1) if -m<=x<m]}
            assert all(abs(2*a*x*x+2*b*x+c)<2**127 for x in positions)
            raw,para,tile,status = (bytes.fromhex(data[name].decode("ascii")) for name in COLUMNS[-4:])
            assert all(len(v)==w for v in (raw,para,tile,status))
            selected = [i for i,x in enumerate(raw) if x&128][:meta["cap"]]
            assert selected==[i for i,x in enumerate(status) if x&1]
            assert set(status)<= {0,1,3,35,39,43}
            observed={(i, 4 if status[i]&4 else 8) for i in selected if status[i]&12}
            assert observed==stored.get(o,set())
            for j, bit in enumerate((1,2,4,8)):
                events[j] += sum(bool(status[i]&bit) for i in selected)
            if o in sampled: sample_out.write(line)
            if whole_out is not None: whole_out.write(line)
    assert seen==(set(range(total)) if all_polys else sampled)
    if all_polys:
        assert events==[original[j] for j in (2,3,4,5)],(idx,events,original)


def run(args,tmp):
    rows = input_rows()
    assert [r[0] for r in rows]==list(range(8))
    prove_primes({v for _,_,p,q,_ in rows for v in (p,q)},args.flint.resolve())
    sources = args.source.resolve()
    build(sources,tmp)
    stock=Solver("stock",tmp/"stock.dylib")
    probe=Solver("observed",tmp/"observed.dylib")
    start=bind(probe.lib,"grid_open",[ct.c_char_p,ct.c_char_p,ct.c_char_p,
                                      ct.c_uint32,ct.c_uint32,ct.c_int],ct.c_int)
    end=bind(probe.lib,"grid_close",[],ct.c_uint32)
    try:
        with contextlib.ExitStack() as stack:
            def compressed(path):
                stream=stack.enter_context(path.open("wb"))
                return stack.enter_context(gzip.GzipFile(filename="",fileobj=stream,mode="wb",mtime=0,compresslevel=4))
            def outputs(folder):
                folder.mkdir(parents=True,exist_ok=True)
                output=compressed(folder/"polys.tsv.gz")
                output.write(("\t".join(COLUMNS)+"\n").encode("ascii"))
                bases=stack.enter_context((folder/"bases.tsv").open("wb"))
                bases.write(BASE_HEADER)
                return output,bases
            sample,base_sample=outputs(args.output)
            full,base_full=outputs(args.full_output) if args.full_count else (None,None)
            relations=compressed(args.output/"stored.tsv.gz")
            relations.write(b"idx\tordinal\tpos\tlp1\tlp2\n")
            full_relations=compressed(args.full_output/"stored.tsv.gz") if args.full_count else None
            if full_relations:
                full_relations.write(b"idx\tordinal\tpos\tlp1\tlp2\n")
            for idx,n,p,q,expected in rows:
                assert n==p*q and n.bit_length()==130 and p!=q
                factor, stats=stock.factor(n,True)
                assert factor in (p,q) and tuple(getattr(stats,k) for k in COUNTS)==expected
                whole=args.full_first <= idx < args.full_first + args.full_count
                poly_path,base_path,rel_path=tmp/"rows.tsv",tmp/"base.tsv",tmp/"rels.tsv"
                if not start(os.fsencode(poly_path),os.fsencode(base_path),os.fsencode(rel_path),
                             idx,stats.polys,int(whole)):
                    raise OSError("could not open observation streams")
                measured, obs=probe.factor(n,True)
                actual_polys=end()
                assert actual_polys==stats.polys
                assert measured==factor and tuple(getattr(obs,k) for k in COUNTS)==expected
                stored={}
                full_n=lp_n=0
                for line in rel_path.read_bytes().splitlines(keepends=True):
                    rel_idx,ord_,pos,lp1,lp2=map(int,line.split())
                    assert rel_idx==idx and lp2==1 and 0<=ord_<stats.polys and 0<=pos<2*stats.M
                    kind = 4 if lp1==1 else 8
                    group=stored.setdefault(ord_,set())
                    assert (pos,kind) not in group
                    group.add((pos,kind))
                    full_n+=int(lp1==1)
                    lp_n+=int(lp1>1)
                    relations.write(line)
                    if whole: full_relations.write(line)
                assert full_n==obs.full_rels and lp_n==obs.lp1_rels
                check_rows(poly_path,n,idx,stats.polys,whole,sample,full if whole else None,expected,stored)
                data=base_path.read_bytes()
                table=[tuple(map(int,line.split(b"\t"))) for line in data.splitlines()]
                assert len(table)==stats.fb_size and [r[1] for r in table]==list(range(stats.fb_size))
                assert table[0]==(idx,0,0,0) and table[1]==(idx,1,2,2)
                expected_primes=admissible_primes(stats.mult_k*n,table[-1][2])
                assert [p for _,_,p,_ in table[2:]]==expected_primes
                base_sample.write(data)
                if whole: base_full.write(data)
    finally:
        probe.close()
        stock.close()


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("run without -O so the capture validations can execute")
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--source",type=Path,required=True)
    ap.add_argument("--flint",type=Path,required=True)
    ap.add_argument("--output",type=Path,required=True)
    ap.add_argument("--full-count",type=int,choices=range(9),default=0)
    ap.add_argument("--full-first",type=int,choices=range(8),default=0)
    ap.add_argument("--full-output",type=Path)
    args=ap.parse_args()
    if args.full_count and (not args.full_output or args.full_output.resolve()==args.output.resolve()):
        ap.error("supply a distinct --full-output directory for full stream capture")
    if args.full_first + args.full_count > 8:
        ap.error("selected full streams extend past the eight input labels")
    with tempfile.TemporaryDirectory() as tmp: run(args,Path(tmp))
    for folder in (args.output,args.full_output if args.full_count else None):
        if folder is not None:
            for f in ("polys.tsv.gz","bases.tsv"):
                print(hash_file(folder/f), folder/f)
