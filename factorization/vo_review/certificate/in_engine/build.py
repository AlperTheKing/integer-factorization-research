"""Build three timeable VO208 libraries and three separate diagnostics in a temp dir."""
import hashlib
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
SOURCE = "ce51ed51f7675de755d9bd48952fa40f1c81b2c80da5251acee6d3d3edbc1c8b"
HEADER = "c961da9eb5388c5b49c80f01ebb80301bc3512180b1b3424d65dd4129063f04d"
CONDITION = "Q > 1 && approx_log1_u128(Q) - S_sieved > max_cof_log15"
DECL = """
extern void cert_prepare(const uint32_t*, const uint8_t*, size_t, size_t, u128*);
extern unsigned cert_decide(uint64_t,uint64_t,uint64_t,const uint32_t*,const uint8_t*,
                            const uint8_t*,size_t,size_t,const u128*);
"""
DECIDE = """cert_decide((uint64_t)(Q >> 64), (uint64_t)Q, L2, fb_p, fb_log,
                             ctx->is_q_prime, F, sstart, ctx->cert_dp)"""
VERIFY_REJECT = """
    if (code == 0) {
        u128 remaining = Q;
        for (int z = 1; z < F; ++z) {
            while (remaining % fb_p[z] == 0) remaining /= fb_p[z];
        }
        if (remaining <= L2) abort();
    }
"""
AUDIT = """
static uint64_t cert_counts[6];
static FILE *cert_stream;
void cert_audit_open(const char *path) {
    memset(cert_counts,0,sizeof(cert_counts)); cert_stream=fopen(path,"wb");
    if (!cert_stream) abort();
}
void cert_audit_close(uint64_t *dst) {
    if (fclose(cert_stream)) abort();
    memcpy(dst,cert_counts,sizeof(cert_counts));
}
"""
STORE = """
        /* Resieve cutoffs change the order in which equivalent factors are stripped. */
        uint32_t sorted[160];
        for (int z=0; z<n_fac; ++z) {
            int j=z;
            while (j>0 && sorted[j-1]>fac_tmp[z]) {
                sorted[j]=sorted[j-1]; --j;
            }
            sorted[j]=fac_tmp[z];
        }
        if (fwrite(&r->X,sizeof(r->X),1,cert_stream)!=1 ||
            fwrite(&r->sign_neg,sizeof(r->sign_neg),1,cert_stream)!=1 ||
            fwrite(&r->lp1,sizeof(r->lp1),1,cert_stream)!=1 ||
            fwrite(&r->lp2,sizeof(r->lp2),1,cert_stream)!=1 ||
            fwrite(&r->fac_len,sizeof(r->fac_len),1,cert_stream)!=1) abort();
        for (int z=0; z<n_fac; ++z) {
            uint32_t prime=fb_p[sorted[z]>>8], exp=sorted[z]&255U;
            if (fwrite(&prime,sizeof(prime),1,cert_stream)!=1 ||
                fwrite(&exp,sizeof(exp),1,cert_stream)!=1) abort();
        }
"""


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def replace(source, old, new):
    if source.count(old) != 1:
        raise ValueError(f"unexpected selector {old}")
    return source.replace(old, new)


def build(src, tmp):
    cfile, header = src / "vo_siqs208.c", src / "vo_siqs208.h"
    if digest(cfile) != SOURCE or digest(header) != HEADER:
        raise ValueError("unrecognized engine")
    archive = tmp / "gate.a"
    subprocess.run(["rustc", "--edition=2021", "--crate-type=staticlib",
                    "-Copt-level=3", "-Cpanic=abort", "-Cno-vectorize-loops",
                    "-Cno-vectorize-slp", str(HERE / "gate.rs"), "-o", str(archive)], check=True)
    for arm in ("stock", "retain", "certificate"):
        for audit in (False, True):
            text = cfile.read_text()
            if arm == "certificate":
                text = replace(text, "struct vo_ctx208 {",
                               DECL + "\nstruct vo_ctx208 {\n    u128 cert_dp[255];")
                marker = "ctx->sieve_start = sstart;"
                text = replace(text, marker, marker +
                               "\n    cert_prepare(ctx->fb_p, ctx->fb_log, fi, sstart, ctx->cert_dp);")
            if audit:
                text = replace(text, "struct vo_ctx208 {", AUDIT + "\nstruct vo_ctx208 {")
                marker = "accept_relation208(ctx, ridx, use_2lp, N, st);"
                text = replace(text, marker, STORE + marker)
            guard = f"if ({CONDITION}) continue;"
            count = "++cert_counts[5]; " if audit else ""
            if arm == "certificate":
                record = "++cert_counts[code]; " + VERIFY_REJECT if audit else ""
                new = f"if ({CONDITION}) {{ {count}unsigned code={DECIDE}; {record}if(code==0) continue; }}"
            elif arm == "stock":
                new = f"if ({CONDITION}) {{ {count}continue; }}"
            else:
                new = f"if ({CONDITION}) {{ {count} }}" if audit else ""
            text = replace(text, guard, new)
            name = arm + ("_audit" if audit else "")
            path = tmp / (name + ".c")
            path.write_text(text)
            subprocess.run(["clang", "-dynamiclib", "-O3", "-DNDEBUG", "-fno-vectorize",
                            "-fno-slp-vectorize", "-I", str(src), str(path),
                            *([str(archive)] if arm == "certificate" else []),
                            "-lm", "-o", str(tmp / (name + ".dylib"))], check=True)
