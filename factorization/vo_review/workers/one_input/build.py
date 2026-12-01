"""Instrument the pinned numerical trace for the published 24 known products only."""
import csv
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
VO=HERE.parents[1]
TRANSFER=VO/"family_order/transfer"
BASE=VO/"family_order/bench"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def replace(s,old,new):
    assert s.count(old)==1,old
    return s.replace(old,new)

def stock_observer(src):
    """Leave the original row collector in place and observe its inputs."""
    at="static __attribute__((noinline)) void evaluate_poly_candidates208("
    src=replace(src,at,(HERE/"hooks.inc").read_text()+at)
    at="    if (stats) memset(stats, 0, sizeof(*stats));"
    src=replace(src,at,"    if (fixture_id<0 || u256_cmp(N,fixture_n[fixture_id]) != 0) return u256_zero();\n"+at)
    at="    int target_lpfree = fi + 64;"
    src=replace(src,at,"    trace_base(ctx,signed_k);\n"+at)
    at="        used_A208_check_or_add(ctx, best_A, 1);"
    src=replace(src,at,at+"\n        current_family=fam;")
    at="        for (uint32_t poly = 0; poly < n_polys; poly++) {"
    src=replace(src,at,at+"\n            current_sibling=poly;")
    at="        int ridx = ctx->n_rels++;"
    src=replace(src,at,"        trace_row(X_abs,lp1,lp2,sign_neg,fac_tmp,n_fac,pos);\n"+at)
    return src+"\n"+(HERE/"entry.inc").read_text()


def count_work(src):
    at="            if (!u256_is_zero(ctx->found_factor) || ctx->n_lpfree >= target_lpfree) break;"
    return replace(src,at,at+"\n#ifdef FIXTURE_AUDIT\n            work_polys++; if (!poly) work_families++;\n#endif")


def instrument(src):
    start=src.index("        int ridx = ctx->n_rels++;",src.index("/* Stage 3: Exact Factor Extraction */"))
    last="        accept_relation208(ctx, ridx, use_2lp, N, st);"
    end=src.index(last,start)+len(last)
    original=src[start:end]
    helper="""
static void submit_fixed_row(vo_ctx208_t *ctx,u128 X_abs,uint32_t lp1,uint32_t lp2,
                             uint8_t sign_neg,const uint32_t *fac_tmp,int n_fac,
                             uint32_t pos,int use_2lp,u256 N,vo208_stats_t *st) {
    if (family_role==2) {
        packet_row r={(uint64_t)X_abs,(uint64_t)(X_abs>>64),lp1,lp2,current_sibling,pos,sign_neg,0,(uint32_t)n_fac};
        family_emit(exchange,&r,fac_tmp);
        return;
    }
#ifdef FIXTURE_AUDIT
    trace_row(X_abs,lp1,lp2,sign_neg,fac_tmp,n_fac,pos);
#endif
"""+original+"\n}\n"
    src=src[:start]+"        submit_fixed_row(ctx,X_abs,lp1,lp2,sign_neg,fac_tmp,n_fac,pos,use_2lp,N,st);"+src[end:]
    at="static __attribute__((noinline)) void evaluate_poly_candidates208("
    src=replace(src,at,(HERE/"hooks.inc").read_text()+helper+at)
    at="    if (stats) memset(stats, 0, sizeof(*stats));"
    src=replace(src,at,"    if (fixture_id < 0 || u256_cmp(N,fixture_n[fixture_id]) != 0) return u256_zero();\n"+at)
    at="    int target_lpfree = fi + 64;"
    src=replace(src,at,"#ifdef FIXTURE_AUDIT\n    trace_base(ctx,signed_k);\n#endif\n"+at)
    at="        used_A208_check_or_add(ctx, best_A, 1);"
    # Prior to the first accepted family both roles must calculate the identical initial gate.
    skip="""
        current_family=fam;
        if (family_role==2 && family_cancelled(exchange)) return u256_zero();
        int partner_family=fam & 1;
        int skip_setup=para_built && ((family_role==2 && !partner_family) ||
                                      (family_role==1 && partner_family));
        if (skip_setup && family_role==2) continue;
        if (skip_setup && family_role==1) {
            const packet_row *rows=NULL; const uint32_t *factors=NULL;
            int count=family_receive(exchange,fam,&rows,&factors);
            if (count<0) return u256_zero();
            for(int i=0;i<count;i++) {
                if (!u256_is_zero(ctx->found_factor) || ctx->n_rels>=MAX2_RELS || ctx->n_lpfree>=target_lpfree) break;
                const packet_row *r=&rows[i];
                current_sibling=r->poly;
                submit_fixed_row(ctx,((u128)r->hi<<64)|r->lo,r->lp1,r->lp2,r->neg,
                                 factors+r->offset,r->len,r->pos,par->use_2lp,N,stats);
            }
            continue;
        }
"""
    src=replace(src,at,at+skip)
    at="        for (uint32_t poly = 0; poly < n_polys; poly++) {"
    src=replace(src,at,"        if (family_role==2 && !partner_family) continue;\n"
                "        if (family_role==1 && partner_family) abort(); /* first fixture family is even */\n"+at+"\n            current_sibling=poly;")
    at="        }\n    }\n\n    return ctx->found_factor;"
    src=replace(src,at,"        }\n        if (family_role==2 && !family_finish(exchange,fam)) return u256_zero();\n    }\n\n    return ctx->found_factor;")
    return src+"\n"+(HERE/"entry.inc").read_text()


def main():
    vo,out,gmp=(Path(p).resolve() for p in sys.argv[1:])
    out.mkdir(parents=True,exist_ok=True)
    prior=json.loads((TRANSFER/"build.json").read_text())
    assert sha(vo/"vo_siqs208.c")==prior["source"] and sha(vo/"vo_siqs208.h")==prior["header"]
    assert sha(TRANSFER/"inputs.tsv")==prior["panel"] and sha(gmp/"lib/libgmp.dylib")==prior["gmp"]
    with (TRANSFER/"inputs.tsv").open() as f:
        ns=[int(r["n_hex"],16) for r in csv.DictReader(f,delimiter="\t")]
    assert len(ns)==len(set(ns))==24 and {n.bit_length() for n in ns}=={198,200,206}
    words=[[n>>(64*i) & ((1<<64)-1) for i in range(4)] for n in ns]
    hdr="#define FIXTURE_COUNT 24\nstatic const u256 fixture_n[FIXTURE_COUNT]={\n"
    hdr+="".join("{{"+",".join(str(w)+"ULL" for w in n)+"}},\n" for n in words)+"};\n"
    (out/"panel.inc").write_text(hdr)
    (out/"panel.rs").write_text(f"const FIXTURES:[[u64;4];24]={words!r};\n")
    source=(vo/"vo_siqs208.c").read_text()
    (out/"observed.c").write_text(count_work(instrument(source)))
    (out/"stock_observer.c").write_text(count_work(stock_observer(source)))
    # Reuse the checked original GMP adapter and its product guards.
    rs=(BASE/"bridge.rs").read_text()
    assert sha(BASE/"bridge.rs")==prior["adapter_base"]
    a=rs.index("    let mut par = vo_siqs208_default_params(200);")
    b=rs.index("    if f == input || f.0 ==",a)
    rs=rs[:a]+"""    let idx=FIXTURES.iter().position(|v| v==&input.0).unwrap() as i32;
    let trial=compute(idx,cap,ctx);
    let f=if trial==input || trial.0==[0;4] || trial.0==[1,0,0,0] {
        eprintln!("paid stock fallback");
        fixture_retry(idx,ctx)
    } else { trial };
"""+rs[b:]
    rs=replace(rs,"if cap != 1 || __gmpz_sizeinbase(n,2) != 200",
               "if !(cap==1 || cap==2) || !matches!(__gmpz_sizeinbase(n,2),198|200|206)")
    rs=rs[:rs.index("#[repr(C)]\nstruct Params")]+rs[rs.index('extern "C" {'):]
    a=rs.index("    fn vo_siqs208_factor(")
    rs=rs[:a]+rs[rs.index("    fn __gmpz_sizeinbase(",a):]
    rs=replace(rs,"    fn vo_siqs208_default_params(bits: i32) -> Params;","")
    (out/"worker.rs").write_text(rs+(HERE/"channel.rs").read_text())
    pins={}
    for mode in ("native","scalar","audit","stock-audit"):
        flags=["-fno-vectorize","-fno-slp-vectorize"] if mode=="scalar" else []
        if mode.endswith("audit"): flags+=["-DFIXTURE_AUDIT"]
        dest=out/mode
        dest.mkdir(exist_ok=True)
        obj=dest/"observed.o"
        source_file=out/("stock_observer.c" if mode=="stock-audit" else "observed.c")
        subprocess.run(["clang","-O3","-DNDEBUG","-fvisibility=hidden",*flags,"-I"+str(vo),"-c",source_file,"-o",obj],check=True)
        lib=dest/"retained.dylib"
        subprocess.run(["rustc","--edition=2021","--crate-type","cdylib","-O","-C","target-cpu=generic",
                        "-C","no-vectorize-loops","-C","no-vectorize-slp",out/"worker.rs",
                        "-C","link-arg="+str(obj),"-C","link-arg="+str(gmp/"lib/libgmp.dylib"),"-o",lib],
                       env={**os.environ,"FAMILY_PANEL":str(out/"panel.rs")},check=True)
        pins[mode]=sha(lib)
    print(json.dumps(dict(inputs=prior["panel"],base=prior["source"],builds=pins,
                          generated_c=sha(out/"observed.c"),stock_observer=sha(out/"stock_observer.c"),
                          generated_rust=sha(out/"worker.rs")),indent=2))


if __name__=="__main__":
    main()
