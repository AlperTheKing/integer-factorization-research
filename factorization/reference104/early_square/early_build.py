"""Ordinary 1LP batch, first four-excess checkpoint, and full-prefix incremental BIDS."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

HERE=Path(__file__).resolve().parent
BASE=Path('/private/tmp/qs-mainline-rust')
OUT=Path('/private/tmp/qs-early-square')
MODES=('stock','early4','bids')


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def once(src,a,b):
    if src.count(a)!=1:
        raise ValueError((src.count(a),a))
    return src.replace(a,b)


def patch(src,mode):
    if mode=='bids':
        rule='         ctx->params.fb_size <= SIQS_BIDS_MAX_FB && !ctx->buffer_relations;'
        return once(src,rule,'''         (ctx->params.fb_size <= SIQS_BIDS_MAX_FB ||
          (ctx->params.bits >= 198 && ctx->params.bits <= 218 &&
           ctx->params.max_large_primes == 1)) && !ctx->buffer_relations;''')
    if mode=='stock':
        return src
    if mode!='early4':
        raise ValueError(mode)
    marker='static int siqs_matrix_core(siqs_ctx_t *ctx,'
    src=once(src,marker,'''static unsigned early_required_surplus(const siqs_ctx_t *ctx) {
  if (ctx->params.bits >= 198 && ctx->params.bits <= 218 &&
      ctx->params.max_large_primes == 1 && ctx->matrix_last_count == 0)
    return 4U;
  return SIQS_MATRIX_EXTRA_RELS(ctx);
}

'''+marker)
    # Only the ordinary readiness decision and its own diagnostic use this
    # smaller first threshold. Matrix guards, reduction and fallback stay intact.
    marker='(uint64_t)*surviving_rows + SIQS_MATRIX_EXTRA_RELS(ctx);'
    if src.count(marker)!=2: raise ValueError('changed matrix-readiness gates')
    src=src.replace(marker,'(uint64_t)*surviving_rows + early_required_surplus(ctx);')
    return once(src,'  unsigned extra = SIQS_MATRIX_EXTRA_RELS(ctx);',
                    '  unsigned extra = early_required_surplus(ctx);')


def build():
    cfg=json.loads((BASE/'rust-build.json').read_text())
    for file,digest in cfg['hashes'].items():
        assert sha(Path(file))==digest,file
    source=BASE/'rust_quarter_sieve.c'
    selector=BASE/'quarter/librust_quarter.dylib'
    stock=BASE/'quarter/retained.dylib'
    runs={}
    for mode in MODES:
        directory=OUT/mode
        directory.mkdir(parents=True,exist_ok=True)
        local=directory/'native_main.c'
        local.write_text(patch(source.read_text(),mode))
        shutil.copyfile(selector,directory/selector.name)
        result=directory/'retained.dylib'
        cmd=cfg['commands'][1].copy()
        cmd[cmd.index(str(source))]=str(local)
        cmd[cmd.index(str(selector))]=str(directory/selector.name)
        cmd[-1]=str(result)
        if mode=='stock':
            shutil.copyfile(stock,result)
        else:
            subprocess.run(cmd,check=True)
        runs[mode]=dict(command=cmd,copied_binary=(mode=='stock'),source=sha(local),
                        solver=sha(result),selector=sha(selector))
        print(mode,sha(result),flush=True)
    (HERE/'native-build.json').write_text(json.dumps(dict(builds=runs,upstream=sha(source),
            builder=sha(Path(__file__))),indent=2)+'\n')


if __name__=='__main__':
    build()
