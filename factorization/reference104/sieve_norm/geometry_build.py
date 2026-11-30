"""Build the frozen geometry gate and matched flat comparator on Rust quarter-moment SIQS."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
HERE=Path(__file__).resolve().parent

def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()

def once(s,a,b):
    if s.count(a)!=1: raise ValueError((s.count(a),a))
    return s.replace(a,b)

def patch(s,qa):
    s=once(s,'  uint32_t b_index;','  int8_t geometry_delta[32];\n  uint8_t geometry_ready;\n  uint32_t b_index;')
    s=once(s,'static void siqs_add_candidate(siqs_ctx_t *ctx, uint32_t pos) {',
           'static void siqs_add_gated_candidate(siqs_ctx_t *ctx, uint32_t pos,unsigned threshold) {')
    s=once(s,'    int threshold = SIQS_SIEVE_SCORE_TOP - (int)siqs_physical_sieve_initial(ctx);\n    if (threshold > 0 && physical_score < (uint32_t)threshold)',
           '    if (physical_score < threshold)')
    s=once(s,'    if (physical_score < 128U ||','    if (physical_score < threshold ||')
    marker='/* Keep the rare bytewise scan out of the bulk word-at-a-time loop. */'
    s=once(s,marker,'''static void siqs_add_candidate(siqs_ctx_t *ctx, uint32_t pos) {
  int base=ctx->params.sieve_raw_scores ? 128-(int)siqs_physical_sieve_initial(ctx) : 128;
  siqs_add_gated_candidate(ctx,pos,(unsigned)(base<0 ? 0 : base));
}
''' +marker)
    h=(HERE/'geometry.h').read_text()
    if qa: h=once(h,'static void geometry_find(', (HERE/'geometry_qa.h').read_text()+'\nstatic void geometry_find(')
    marker='static void siqs_add_hit(siqs_ctx_t *ctx, uint32_t candidate,'
    s=once(s,marker,h+'\n'+marker)
    return once(s,'  siqs_find_candidates(ctx);\n#ifdef SIQS_TIMING','  geometry_find(ctx,poly);\n#ifdef SIQS_TIMING')

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--base',type=Path,default=Path('/private/tmp/qs-mainline-rust'))
    ap.add_argument('--out',type=Path,default=Path('/private/tmp/qs-norm-geometry'))
    a=ap.parse_args(); a.out.mkdir(parents=True,exist_ok=True)
    pinned=json.loads((a.base/'rust-build.json').read_text());src=a.base/'rust_quarter_sieve.c'; selector=a.base/'quarter/librust_quarter.dylib'
    for p in [src,selector,a.base/'quarter/retained.dylib']: assert sha(p)==pinned['hashes'][str(p)]
    # A modest Rust static object leaves the parent pinned Rust scorer and dynamic ABI untouched.
    obj=a.out/'geometry.o'
    rustcmd=['rustc','--edition=2021','--crate-type=lib','--emit=obj','-C','opt-level=3','-C','target-cpu=generic',
             '-C','panic=abort','-C','no-vectorize-loops','-C','no-vectorize-slp',str(HERE/'geometry.rs'),'-o',str(obj)]
    subprocess.run(rustcmd,check=True)
    builds={}
    for name,shape,qa in [('flat',0,0),('shape',1,0),('qa_flat',0,1),('qa_shape',1,1)]:
        root=a.out/name;root.mkdir(exist_ok=True)
        local=root/'geometry_main.c';local.write_text(patch(src.read_text(),qa))
        shutil.copyfile(selector,root/selector.name)
        cmd=pinned['commands'][1].copy();cmd[cmd.index(str(src))]=str(local)
        cmd[cmd.index(str(selector)):cmd.index(str(selector))+1]=[str(root/selector.name),str(obj)]
        cmd[1:1]=['-DGEOMETRY_SHAPE='+str(shape)]
        if qa:cmd[1:1]=['-DGEOMETRY_QA','-Wl,-exported_symbol,_geometry_audit','-Wl,-exported_symbol,_geometry_test_word']
        dest=root/'retained.dylib';cmd[-1]=str(dest)
        subprocess.run(cmd,check=True)
        print(name,sha(dest),flush=True)
        builds[name]=dict(command=cmd,sha256=sha(dest))
    (a.out/'geometry-build.json').write_text(json.dumps(dict(rust=rustcmd,builds=builds,object=sha(obj),selector=sha(selector),
                 stock=sha(a.base/'quarter/retained.dylib'),sources={p:sha(HERE/p) for p in ['geometry.rs','geometry.h','geometry_qa.h','geometry_build.py']}),indent=2)+'\n')
if __name__=='__main__':main()
