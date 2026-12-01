"""Apply one fixed-bin diagnostic to a temporary copy of the audited source."""
import csv
from hashlib import sha256
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
PANELS = HERE.parent.parent / "measure" / "gate_inputs.tsv"
SOURCE = "ce51ed51f7675de755d9bd48952fa40f1c81b2c80da5251acee6d3d3edbc1c8b"
HEADER = "c961da9eb5388c5b49c80f01ebb80301bc3512180b1b3424d65dd4129063f04d"


def once(text, needle, subst):
    if text.count(needle)!=1:
        raise ValueError(needle)
    return text.replace(needle,subst)


def inputs():
    if sha256(PANELS.read_bytes()).hexdigest()!="1881850b9d5b2997df3642e9c1c4e6d6758a2e4eadcc8010d2632374e9ecb570":
        raise ValueError("unexpected labelled panel")
    with PANELS.open() as f:
        return [tuple(int(r[k]) for k in ("idx","n","p","q"))
                for r in csv.DictReader(f,delimiter="\t") if r["bits"]=="130"]


def finitely_scoped(text):
    permitted = []
    for _,n,_,_ in inputs():
        parts = [f"N.w[{i}]=={(n>>(64*i)) % 2**64}ULL" for i in range(3)]
        permitted.append("("+" && ".join(parts)+")")
    needle = "    if (stats) memset(stats, 0, sizeof(*stats));"
    return once(text,needle,needle+"\n    if (N.w[3] || !("+" || ".join(permitted)+")) return (u256){{0,0,0,0}};")


def transform(text, mode, audit=False):
    if mode=="stock":
        return text
    decl = """extern void geometry_bins(uint8_t*, const u128*, const i128*, const i128*,
                          uint32_t, const u128*, int32_t, uint32_t);
extern uint64_t geometry_family_mask(const u128*, const i128*, const i128*, const i128*,
                                     uint32_t, uint32_t, const u128*, uint32_t);
extern void geometry_update(uint8_t*, const u128*, const i128*, const i128*,
                            uint32_t, const u128*, int32_t, uint32_t, uint64_t);
"""
    if audit and mode=="sparse":
        decl+="""static uint64_t geom_hist[65], geom_calls, geom_updates;
void geometry_work(uint64_t *p) {
    memcpy(p, geom_hist, sizeof(geom_hist)); p[65]=geom_calls; p[66]=geom_updates;
}
"""
    text=once(text, "#define PARA_BINS",decl+"\n#define PARA_BINS")
    needle="    double log2_L2 = log2((double)L2);"
    text=once(text,needle,needle+"""
    const u128 geometry_cut = (u128)exp2(log2_maxQ - 0.5);
    int geometry_base = 0;""")
    needle="            int base_init = 128 - (int)lround(log2_maxQ - base_thresh_offset);"
    text=once(text,needle,needle+"\n            geometry_base = base_init;")
    call="geometry_bins(ctx->para_bin, &A, &B_cur, &C_cur, M, &geometry_cut, geometry_base, neg_D ? 7U : 4U);"
    check=""
    if audit:
        check="""
                for (uint32_t jg=0; jg<64; ++jg) {
                    i128 xg = (i128)(W/64U)*jg + W/128U - (i128)M;
                    i128 rawg = xg * (2*(i128)A*xg + 2*B_cur) + C_cur;
                    u128 qg = rawg<0 ? (u128)(-rawg) : (u128)rawg;
                    int delta=0;
                    while (delta < (neg_D ? 7 : 4) && qg <= (geometry_cut >> delta)) ++delta;
                    int byte=geometry_base+delta; if (byte<2) byte=2; if (byte>118) byte=118;
                    if (ctx->para_bin[jg]!=byte) abort();
                }"""
    needle="            init_sieve_swar208(ctx, W);"
    if mode=="family":
        call="if (poly == 0) {\n                "+call+check+"\n            }"
    elif mode=="sparse":
        text=once(text,"        const uint32_t n_polys =", "        uint64_t geometry_mask=0;\n        const uint32_t n_polys =")
        call="""if (poly == 0) {
                geometry_mask=geometry_family_mask(&A,&B_cur,&C_cur,Bj,q_cnt,M,&geometry_cut,neg_D ? 7U : 4U);
                """+call+("\n                geom_hist[__builtin_popcountll(geometry_mask)]++;" if audit else "")+"""
            } else if (geometry_mask) {
                geometry_update(ctx->para_bin,&A,&B_cur,&C_cur,M,&geometry_cut,geometry_base,
                                neg_D ? 7U : 4U,geometry_mask);
            }"""+check
        if audit:
            call+="\n            geom_calls++; geom_updates+=poly==0 ? 64 : __builtin_popcountll(geometry_mask);"
    elif mode=="poly": call+=check
    else: raise ValueError(mode)
    return once(text,needle,"            "+call+"\n"+needle)


def build(src, out):
    src=src.resolve()
    cfile,hfile=src/"vo_siqs208.c",src/"vo_siqs208.h"
    assert sha256(cfile.read_bytes()).hexdigest()==SOURCE
    assert sha256(hfile.read_bytes()).hexdigest()==HEADER
    (out/hfile.name).write_bytes(hfile.read_bytes())
    text=finitely_scoped(cfile.read_text())
    archive=out/"bins.a"
    subprocess.run(["rustc","--edition=2021","--crate-type=staticlib","-C","panic=abort",
                    "-C","opt-level=3","-C","no-vectorize-loops","-C","no-vectorize-slp",
                    str(HERE/"bins.rs"),"-o",str(archive)],check=True)
    for name in ("stock","family","poly","sparse","family_audit","poly_audit","sparse_audit"):
        mode=name.split("_")[0]
        c=out/(name+".c")
        c.write_text(transform(text,mode,name.endswith("audit")))
        cmd=["clang","-dynamiclib","-O3","-DNDEBUG","-fno-vectorize","-fno-slp-vectorize",str(c)]
        if mode!="stock":cmd.extend((str(archive),"-Wl,-dead_strip"))
        subprocess.run([*cmd,"-lm","-o",str(out/(name+".dylib"))],check=True)
