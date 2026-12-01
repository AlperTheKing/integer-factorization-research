from pathlib import Path
import shutil
import subprocess
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"capture"))
from capture import checked, C_SHA, H_SHA

BEFORE_PAINT = """
            int credit_saw = (credit_ord==0 || credit_ord==1 || credit_ord==32 || credit_ord==33);
            credit_active=credit_saw; credit_ord++;
            if (credit_saw) memcpy(credit_before,ctx->sieve,W);
"""
AFTER_PAINT = """
            if (credit_active) {
                for (uint32_t y=0; y<W; ++y) {
                    i128 x=(i128)y-M;
                    i128 v=x*((i128)(2*A)*x+2*B_cur)+C_cur;
                    uint32_t exact=0;
                    for (uint32_t h=2; h<ctx->sieve_start; ++h) {
                        uint32_t p=ctx->fb_p[h];
                        if (!ctx->fb_in_tile[h] && A % p!=0 && v % p==0)
                            exact+=ctx->fb_log[h];
                    }
                    if ((uint8_t)(ctx->sieve[y]-credit_before[y])!=exact) abort();
                    credit_would[y]=(uint8_t)exact;
                    credit_checks[0]++;
                    if (exact) credit_checks[1]++;
                }
            }
"""
AFTER_CHUNKS = """
        if (credit_active) {
            if (credit_removed != (int)credit_would[pos]) abort();
            int large_score=0;
            for (int j=sstart; j<F; ++j) {
                if (!ctx->is_q_prime[j] && Qs % fb_p[j]==0)
                    large_score+=fb_log[j] * (ctx->fb_t[j]==0 ? 2 : 1);
            }
            if (S_sieved!=large_score) abort();
            credit_checks[2]++;
            if (credit_removed) credit_checks[3]++;
        }
"""
ABI="""
extern void paint_small(uint8_t*,size_t,size_t,const uint32_t*,const uint8_t*,
                        const uint8_t*,const uint8_t*,const uint32_t*,const uint32_t*);
"""
STATE="""
static int credit_active;
static uint32_t credit_ord;
static uint8_t credit_before[MAX2_W],credit_would[MAX2_W];
static uint64_t credit_checks[4];
void reset_credit(void) { credit_ord=0; memset(credit_checks,0,sizeof(credit_checks)); }
void read_credit(uint64_t *out) { memcpy(out,credit_checks,sizeof(credit_checks)); }
"""


def replace(text,needle,new,count=1):
    if text.count(needle)!=count: raise ValueError(f"source anchor changed: {needle}")
    return text.replace(needle,new)


def build(src,tmp):
    c=checked(src/"vo_siqs208.c",C_SHA)
    shutil.copyfile(checked(src/"vo_siqs208.h",H_SHA),tmp/"vo_siqs208.h")
    subprocess.run(["rustc","--edition=2021","--crate-type=staticlib","-D","warnings",
                    "-C","opt-level=3","-C","panic=abort","-C","target-cpu=generic",
                    "-C","no-vectorize-loops","-C","no-vectorize-slp",str(HERE/"paint.rs"),
                    "-o",str(tmp/"paint.a")],check=True)
    for name in ("stock","native","shift","credit","audit"):
        s=c.read_text()
        if name in ("shift","credit","audit"):
            s=replace(s,"log2_L2 + par->thresh_slack + gap_est * 0.85","log2_L2 + par->thresh_slack")
        if name in ("credit","audit"):
            audited=name=="audit"
            line="static __attribute__((noinline)) void evaluate_poly_candidates208("
            s=replace(s,line,ABI+(STATE if audited else "")+line)
            s=replace(s,"                    int i = (int)sstart;","                    int i = 2;",2)
            where="            init_sieve_swar208(ctx, W);"
            s=replace(s,where,where+(BEFORE_PAINT if audited else "")+
                "\n            paint_small(ctx->sieve,W,sstart,ctx->fb_p,ctx->fb_log,ctx->fb_in_tile,"
                "ctx->is_q_prime,ctx->root1,ctx->root2);\n"+
                (AFTER_PAINT if audited else ""))
            needle="                    uint32_t p = fb_p[si];"
            update="                    if (!ctx->fb_in_tile[si] && !ctx->is_q_prime[si]) {\n"
            update+="                        S_sieved -= fb_log[si];\n"
            if audited: update+="                        credit_removed += fb_log[si];\n"
            s=replace(s,needle,update+"                    }\n"+needle)
            if audited:
                point="        uint32_t *ftmp = surv_fac[n_surv];"
                s=replace(s,point,"        int credit_removed=0;\n"+point)
                point="        if (Q > 1 && approx_log1_u128(Q) - S_sieved > max_cof_log15) continue;"
                s=replace(s,point,AFTER_CHUNKS+point)
        source=tmp/(name+".c")
        source.write_text(s)
        cmd=["clang","-O3","-DNDEBUG","-dynamiclib"]
        if name!="native": cmd.extend(["-fno-vectorize","-fno-slp-vectorize"])
        cmd.append(str(source))
        if name in ("credit","audit"): cmd.extend([str(tmp/"paint.a"),"-Wl,-dead_strip"])
        subprocess.run([*cmd,"-lm","-o",str(tmp/(name+".dylib"))],check=True)
