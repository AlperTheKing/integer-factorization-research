"""Finite matched control, using the earlier five-arm timing driver unchanged."""
import argparse
import csv
import ctypes as ct
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"credit"))
import run_credit as common
from build import build as original_build, replace, ABI
from capture import checked, C_SHA, COUNTS, input_rows
from run import Solver, bind

common.ARMS=("stock","credit","pairs","native","msiqs")
DECL="""
typedef struct {uint32_t p,first,second,weight,reciprocal,index;} intersection_root;
extern size_t select_intersections(const uint8_t*,size_t,const intersection_root*,size_t,
                                   const uint32_t*,uint32_t*,size_t);
"""
PREP="""
    /* The published, finite 130-bit panel has W=10240 and fewer than 24 small slots. */
    if (W!=10240 || sstart>=24) abort();
    for (uint32_t j=2; j<sstart; j++) {
        for (uint32_t i=2; i<j; i++) {
            ctx->intersection_inv[i][j]=modinv32(ctx->fb_p[i],ctx->fb_p[j]);
        }
    }
"""
SELECT="""
            intersection_root roots[24];
            size_t count_roots=0;
            for (uint32_t i=2;i<sstart;i++) {
                if (ctx->fb_in_tile[i] || ctx->is_q_prime[i]) continue;
                roots[count_roots++]=(intersection_root){ctx->fb_p[i],ctx->root1[i],
                    ctx->root2[i],ctx->fb_log[i],ctx->fb_rec_ceil[i],i};
            }
            int nc=(int)select_intersections(ctx->sieve,W,roots,count_roots,
                &ctx->intersection_inv[0][0],ctx->cand_pos,MAX2_POLY_CANDS);
"""
TRACE="""
static uint64_t intersection_stats[10];
void intersection_reset(void) { memset(intersection_stats,0,sizeof(intersection_stats)); }
void intersection_read(uint64_t *a) { memcpy(a,intersection_stats,sizeof(intersection_stats)); }
"""
CHECK="""
            uint8_t dense[10240];
            memcpy(dense,ctx->sieve,W);
            paint_small(dense,W,sstart,ctx->fb_p,ctx->fb_log,ctx->fb_in_tile,
                        ctx->is_q_prime,ctx->root1,ctx->root2);
            int observed=0, all_hits=0;
            for (uint32_t i=0;i<W;i++) {
                if ((dense[i]&128)==0) continue;
                if (all_hits<MAX2_POLY_CANDS) {
                    if (observed>=nc || ctx->cand_pos[observed]!=i) abort();
                    observed++;
                }
                all_hits++;
            }
            if (observed!=nc) abort();
            intersection_stats[0]++;
            intersection_stats[1]+=nc;
            intersection_stats[2]+=(all_hits>MAX2_POLY_CANDS);
            /* Independent incidence counts, outside all timed builds. */
            uint8_t hits[10240]={0}, top[10240]={0}, next[10240]={0};
            uint32_t max_weight=0, all_weight=0;
            for (size_t j=0;j<count_roots;j++) {
                const intersection_root *r=&roots[j];
                if (r->weight>max_weight) max_weight=r->weight;
                all_weight+=r->weight;
                uint32_t starts[2]={r->first,r->second};
                int ns=1+(r->first!=r->second);
                for (int u=0;u<ns;u++) for (uint32_t i=starts[u];i<W;i+=r->p) {
                    hits[i]++;
                    if (r->weight>=top[i]) {next[i]=top[i]; top[i]=r->weight;}
                    else if (r->weight>next[i]) next[i]=r->weight;
                }
            }
            for (uint32_t i=0;i<W;i++) {
                uint32_t h=hits[i], b=ctx->sieve[i];
                int band=b+max_weight>=128;
                int low=!band && h>=2 && b+all_weight>=128;
                int certain=(band && b>=128 && b+all_weight<=255) ||
                    (low && b+top[i]+next[i]>=128 && b+all_weight<=255);
                int exact=(band||low) && !certain;
                intersection_stats[3]+=h;
                intersection_stats[4]+=(h>=2 ? h*(h-1)/2 : 0);
                intersection_stats[5]+=band;
                intersection_stats[6]+=low;
                intersection_stats[7]+=exact;
                intersection_stats[8]+=exact*count_roots;
                intersection_stats[9]+=!!certain;
            }
"""


def build_all(args):
    tmp=args.build.resolve()
    src=args.source.resolve()
    tmp.mkdir(parents=True,exist_ok=True)
    original_build(src,tmp)
    text=checked(src/"vo_siqs208.c",C_SHA).read_text()
    text=replace(text,"    uint32_t    fb_p[MAX2_FB + 8];",
                 "    uint32_t intersection_inv[24][24];\n    uint32_t    fb_p[MAX2_FB + 8];")
    text=replace(text,"    ctx->sieve_start = sstart;","    ctx->sieve_start = sstart;"+PREP)
    text=replace(text,"log2_L2 + par->thresh_slack + gap_est * 0.85","log2_L2 + par->thresh_slack")
    text=replace(text,"                    int i = (int)sstart;","                    int i = 2;",2)
    subprocess.run(["rustc","--edition=2021","--crate-type=staticlib","-D","warnings",
                    "-C","opt-level=3","-C","panic=abort","-C","target-cpu=generic",
                    "-C","no-vectorize-loops","-C","no-vectorize-slp",str(HERE/"select.rs"),
                    "-o",str(tmp/"select.a")],check=True)
    for name in ("pairs","check_pairs"):
        checked_build=name=="check_pairs"
        source=replace(text,"static __attribute__((noinline)) void evaluate_poly_candidates208(",
                       DECL+(TRACE+ABI if checked_build else "")+
                       "static __attribute__((noinline)) void evaluate_poly_candidates208(")
        start=source.index("            int nc = 0;\n            const uint64_t *S64")
        end=source.index("            ctx->n_poly_cands = nc;",start)
        source=source[:start]+SELECT+(CHECK if checked_build else "")+source[end:]
        path=tmp/(name+".c")
        path.write_text(source)
        libraries=[str(tmp/"select.a")]
        if checked_build:libraries.append(str(tmp/"paint.a"))
        subprocess.run(["clang","-O3","-DNDEBUG","-dynamiclib","-fno-vectorize",
                        "-fno-slp-vectorize",str(path),*libraries,"-Wl,-dead_strip","-lm","-o",
                        str(tmp/(name+".dylib"))],check=True)


def audited(args):
    solvers=common.open_solvers(("credit","pairs","check_pairs"),args)
    diagnostic=solvers["check_pairs"]
    reset=bind(diagnostic.lib,"intersection_reset",[],None)
    read=bind(diagnostic.lib,"intersection_read",[ct.POINTER(ct.c_uint64)],None)
    try:
        with (args.out/"work.tsv").open("w") as f:
            w=csv.writer(f,delimiter="\t",lineterminator="\n")
            w.writerow(["idx",*COUNTS,"audited_polys","selected_positions","cap_truncations",
                        "dense_writes","crt_visits","upper_band","distinct_low_pair_positions",
                        "exact_queries","prime_residue_tests","certain_positions"])
            for idx,n,p,q,_ in input_rows():
                reset()
                factor,counters=None,None
                for arm in ("credit","pairs","check_pairs"):
                    a,st=solvers[arm].factor(n,True)
                    assert a in (p,q)
                    observed=tuple(getattr(st,k) for k in COUNTS)
                    if arm=="credit":
                        factor,counters=a,observed
                    else:
                        assert a==factor and observed==counters
                buf=(ct.c_uint64*10)()
                read(buf)
                assert (buf[0],buf[1])==(counters[1],counters[2])
                w.writerow([idx,*counters,*buf])
    finally:
        for solver in solvers.values():solver.close()


if __name__=="__main__":
    if not __debug__: raise RuntimeError("use validation-enabled Python")
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("task",choices=("build","audit","time","summarize"))
    for flag in ("source","build","msiqs","a4"):ap.add_argument("--"+flag,type=Path)
    ap.add_argument("--out",type=Path,default=HERE)
    args=ap.parse_args()
    if args.task=="build":build_all(args)
    elif args.task=="audit":audited(args)
    elif args.task=="time":
        common.timed(args)
        common.summarize(args.out)
    else:common.summarize(args.out)
