"""Build index-only, pinned VO variants without editing the upstream checkout."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

HERE = Path(__file__).resolve().parent
INPUT = HERE.parent/"inputs.tsv"
BRIDGE = HERE.parents[2]/"multi_leaf/reference/bridge.c"
MANIFEST = "3b746ca484849b205cef686f481ac2a1f1f956f6eb31a9c593be6026188d340b"
ARMS = ("stock","selector","selector_root")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def replace_once(s,a,b):
    if s.count(a) != 1:
        raise ValueError(f"upstream marker changed: {a}")
    return s.replace(a,b,1)


def tables(path, upstream):
    marks = bytearray([1])*16384
    primes = []
    for i in range(2,len(marks)):
        if marks[i]:
            primes.append(i)
            for j in range(i*i,len(marks),i):
                marks[j] = 0
    score_primes = primes[1:32]
    mults = list(map(int,re.search(r"static const uint32_t mults\[\] = \{([^}]+)",upstream).group(1).replace("\n","").split(",")))
    candidates = []
    for k in mults:
        zero = sum(1<<j for j,p in enumerate(score_primes) if k%p==0)
        neg = sum(1<<j for j,p in enumerate(score_primes) if pow(k,(p-1)//2,p)==p-1)
        candidates.append((k,zero,neg))
    minus = sum(1<<j for j,p in enumerate(score_primes) if p%4==3)
    residue_bits = []
    for p in score_primes:
        residues = {x*x%p for x in range(1,(p+1)//2)}
        residue_bits.append([sum(1<<(r%64) for r in residues if r//64==j) for j in range(3)])
    initial = []
    for p in primes:
        if p%4!=1:
            initial.append(0)
        else:
            q = p-1
            while not q%2: q//=2
            z = next(z for z in range(2,p) if pow(z,(p-1)//2,p)==p-1)
            initial.append(pow(z,q,p))
    path.write_text(f"static CANDIDATES:[(u32,u32,u32);{len(candidates)}]={candidates};\n"
                    f"static RESIDUES:[[u64;3];31]={residue_bits};\n"
                    f"const MINUS_NONRESIDUE:u32={minus};\n"
                    f"static INITIAL_C:[u16;{len(initial)}]={initial};\n")
    return {"candidates":len(candidates),"score_primes":len(score_primes),"root_primes":len(initial),
            "selector_table_bytes":12*len(candidates)+len(score_primes)*24+256*8,
            "root_table_bytes":2*len(initial)}


def transform(src,arm):
    if arm!="stock":
        marker="static int32_t choose_multiplier208("
        start=src.index(marker)
        end=src.index("\n}",start)+2
        body=src[start:end].replace(marker,"static int32_t reference_multiplier(")
        add='''static int32_t choose_multiplier208(u256 n,int count,int allow_neg) {
    if (count != 32) return reference_multiplier(n,count,allow_neg);
    uint32_t rem[31];
    for (unsigned i=1;i<32;++i) rem[i-1] = u256_mod_p_fast(n,g2_primes[i],g2_p64[i],g2_p128[i],g2_p192[i]);
    return character_rank(n.w[0]&7U,allow_neg,rem,g2_qm_w+1,g2_qm_d+1,rank_base,DELTA_DEF_NATS);
}'''
        src=src[:start]+body+'\n'+add+src[end:]
        src=replace_once(src,"void vo_siqs208_global_init(void) {",
            """extern int32_t character_rank(uint32_t,int,const uint32_t*,const double*,const double*,const double*,double);
static double rank_base[256];
void vo_siqs208_global_init(void) {""")
        src=replace_once(src,"    g2_init_done = 1;",
           "    for (unsigned k=1;k<256;k+=2) rank_base[k]=QM_DYADIC_D2-0.5*log((double)k);\n    g2_init_done = 1;")
    if arm=="selector_root":
        src=replace_once(src,'#include <math.h>',"""#include <math.h>
#include <stddef.h>
#define CHARACTER_ROOT 1
extern uint32_t character_root(uint32_t,uint32_t,size_t,uint32_t);""")
        src=replace_once(src,"if (powmod64_u32(d_rem, (p - 1) >> 1, p) == 1) {",
            """uint32_t troot = 0;
            if (p < 16384) troot = character_root(d_rem,p,(size_t)gi,g2_recip[gi]);
            else if (powmod64_u32(d_rem,(p-1)>>1,p)==1) troot = tonelli_shanks32(d_rem,p);
            if (troot) {""")
        src=replace_once(src,"ctx->fb_t[fi] = tonelli_shanks32(d_rem, p);","ctx->fb_t[fi] = troot;")
    return src+'\n'+(HERE/"fixed.inc").read_text()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--vo",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    a=parser.parse_args()
    vo=a.vo.resolve(); out=a.out.resolve(); out.mkdir(parents=True,exist_ok=True)
    pins=json.loads((HERE.parents[2]/"first_factor/reference/build.json").read_text())["sha256"]
    for f in [BRIDGE,*[vo/x for x in ("vo_siqs128.c","vo_siqs208.c","vo_factor.c")]]:
        if digest(f)!=pins[f.name]: raise ValueError(f"unexpected dependency {f}")
    if digest(INPUT)!=MANIFEST: raise ValueError("unexpected corpus")
    with INPUT.open() as f: rows=list(csv.DictReader(f,delimiter="\t"))
    if [int(r["idx"]) for r in rows]!=list(range(61)): raise ValueError("unexpected indices")
    words=[[f"UINT64_C({int(r['n'])>>(64*j)&(2**64-1)})" for j in range(4)] for r in rows]
    (out/"fixtures.h").write_text("#define FIXTURE_COUNT 61\nstatic const uint64_t fixtures[61][4]={\n" +
                                 "".join("{"+",".join(v)+"},\n" for v in words)+"};\n")
    src=(vo/"vo_siqs208.c").read_text()
    tab=out/"char_tables.rs"; info=tables(tab,src)
    for name in ARMS: (out/(name+".c")).write_text(transform(src,name))
    libs={}
    for mode,cc_flags,rs_flags in (("default",[],[]),("scalar",["-fno-vectorize","-fno-slp-vectorize"],
                                                 ["-C","no-vectorize-loops","-C","no-vectorize-slp"])):
        lib=out/f"libkernel_{mode}.a"
        subprocess.run(["rustc","--edition=2021","--crate-type","staticlib","-C","opt-level=3","-C","panic=abort",
                        "-C","target-cpu=generic",*rs_flags,str(HERE/"kernel.rs"),"-o",str(lib)],
                       env=dict(os.environ,CHAR_TABLES=str(tab)),check=True)
        for arm in ARMS:
            name=f"{arm}_{mode}"; dst=out/(name+".dylib")
            cmd=["clang","-dynamiclib","-O3","-DNDEBUG",*cc_flags,"-DREF_VO",f"-I{vo}",f"-I{out}",str(BRIDGE),
                 str(vo/"vo_siqs128.c"),str(out/(arm+".c"))]
            if arm!="stock": cmd.append(str(lib))
            symbols=["fixture_init","fixture_call","fixture_close","fixture_rank","fixture_base_hash","fixture_work"]
            cmd += [f"-Wl,-exported_symbol,_{s}" for s in symbols]
            subprocess.run([*cmd,"-lm","-o",str(dst)],check=True)
            libs[dst.name]=digest(dst)
    print(json.dumps(dict(libraries=libs,manifest=MANIFEST,counts=info,generated_tables=digest(tab),
           native={p.name:digest(p) for p in (vo/"vo_siqs208.c",vo/"vo_siqs208.h",vo/"vo_siqs128.c",vo/"vo_siqs128.h",vo/"vo_factor.c",BRIDGE)},
           compiler=subprocess.check_output(["clang","--version"],text=True).splitlines()[0],
           rustc=subprocess.check_output(["rustc","--version"],text=True).strip()),indent=2))


if __name__=="__main__":
    main()
