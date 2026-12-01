"""Build controlled variants of the original public API in a separate scratch directory."""
import argparse
from hashlib import sha256
from pathlib import Path
import shutil
import subprocess

HERE = Path(__file__).resolve().parent
SOURCE_SHA = 'ce51ed51f7675de755d9bd48952fa40f1c81b2c80da5251acee6d3d3edbc1c8b'
HEADER_SHA = 'c961da9eb5388c5b49c80f01ebb80301bc3512180b1b3424d65dd4129063f04d'
ABI = '''
typedef struct { u128 inverse, limit; } vo_rs_inv;
typedef struct { uint32_t product, p64; uint16_t lo, hi; } vo_rs_chunk;
extern void vo_rs_recip_setup(const uint32_t*, const fb2_div64_t*, vo_rs_inv*, int);
extern int vo_rs_chunked(u128*, const uint32_t*, const vo_rs_inv*, const vo_rs_chunk*, int, uint32_t*, int);
extern int vo_rs_direct(u128*, const uint32_t*, const vo_rs_inv*, int, uint32_t*, int);
extern uint32_t vo_rs_strip(u128*, uint32_t, const vo_rs_inv*);
extern void vo_rs_stage3(u128*, const uint32_t*, const vo_rs_inv*, const uint8_t*,
                         int16_t, const uint16_t*, const int16_t*, const int*, int, int,
                         uint32_t*, int*, int*);
'''

def replace_one(source, old, new):
    if source.count(old) != 1:
        raise ValueError(f'expected one source anchor: {old!r}')
    return source.replace(old,new)


def between(source, first, after, body, offset=0):
    i=source.index(first,offset)
    j=source.index(after,i+len(first))
    return source[:i]+body+source[j:]


def transform(source, mode):
    source=replace_one(source, 'typedef struct { uint64_t inv, maxq; } fb2_div64_t;',
                       'typedef struct { uint64_t inv, maxq; } fb2_div64_t;\n'+ABI)
    source=replace_one(source,'    fb2_div64_t fb_div[MAX2_FB + 8];',
                       '    fb2_div64_t fb_div[MAX2_FB + 8];\n    vo_rs_inv rust_inverse[MAX2_FB + 8];\n    vo_rs_chunk rust_chunk[32];')
    source=replace_one(source,'    ctx->fb_size = fi;', '    ctx->fb_size = fi;\n    vo_rs_recip_setup(ctx->fb_p, ctx->fb_div, ctx->rust_inverse, fi);')
    source=replace_one(source,'            ctx->chunk_hi[ctx->n_chunks] = (uint16_t)idx;',
        '            ctx->chunk_hi[ctx->n_chunks] = (uint16_t)idx;\n            ctx->rust_chunk[ctx->n_chunks] = (vo_rs_chunk){P, ctx->chunk_p64[ctx->n_chunks], lo, (uint16_t)idx};')
    if mode=='chunk':
        small='        nf = vo_rs_chunked(&Q, fb_p, ctx->rust_inverse, ctx->rust_chunk, n_chunks, ftmp, nf);\n\n'
    elif mode=='direct':
        small='        nf = vo_rs_direct(&Q, fb_p, ctx->rust_inverse, sstart, ftmp, nf);\n\n'
    else:
        raise ValueError(mode)
    source=between(source,'        for (int ch = 0; ch < n_chunks && Q > 1; ch++) {',
                   '        if (Q > 1 && approx_log1_u128(Q)',small)
    source=between(source, '        uint32_t _rem; u128 _qn = div128_by_u32',
                   '    } \\\n} while (0)', '''        uint32_t _e = vo_rs_strip(&Q, _pp, &ctx->rust_inverse[_jj]); \\
        if (_e) { \\
            if (n_fac < 150) fac_tmp[n_fac++] = ((uint32_t)_jj << 8) | _e; \\
            S_rem -= (int)fb_log[_jj]; \\
        } \\
''')
    source=between(source, '        /* 3a: Strip resieved hits first */','        /* 3c:', '''        vo_rs_stage3(&Q, fb_p, ctx->rust_inverse, fb_log,
                     resieve_start < F ? ctx->cand_head[c] : -1, ctx->hit_fbi, ctx->hit_next,
                     q_idx, q_cnt, sstart, fac_tmp, &n_fac, &S_rem);

''')
    return source


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--source',type=Path,required=True,help='original directory containing vo_siqs208.c and .h')
    ap.add_argument('--out',type=Path,required=True)
    args=ap.parse_args()
    src=args.source.resolve()
    out=args.out.resolve()
    if out==src or src in out.parents:raise SystemExit('choose a build directory outside the source tree')
    c=src/'vo_siqs208.c';h=src/'vo_siqs208.h'
    if sha256(c.read_bytes()).hexdigest()!=SOURCE_SHA or sha256(h.read_bytes()).hexdigest()!=HEADER_SHA:
        raise SystemExit('source revision differs from pinned comparison')
    out.mkdir(exist_ok=True,parents=True)
    shutil.copy2(h,out/h.name)
    subprocess.run(['rustc','--edition=2024','--crate-type=staticlib','-C','opt-level=3','-C','panic=abort',
                    '-C','target-cpu=generic','-C','no-vectorize-loops','-C','no-vectorize-slp',
                    str(HERE/'kernel.rs'),'-o',str(out/'libstrip.a')],check=True)
    flags=['clang','-dynamiclib','-O3','-DNDEBUG','-fno-vectorize','-fno-slp-vectorize']
    for mode in ('base','chunk','direct'):
        text=c.read_text() if mode=='base' else transform(c.read_text(),mode)
        variant=out/f'{mode}.c'
        variant.write_text(text)
        library=out/f'libvo208_{mode}.dylib'
        cmd=[*flags,str(variant)]
        if mode!='base':cmd.extend([str(out/'libstrip.a'),'-Wl,-dead_strip'])
        subprocess.run([*cmd,'-lm','-o',str(library)],check=True)
        print(library)

if __name__=='__main__':main()
