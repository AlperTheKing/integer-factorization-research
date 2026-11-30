"""Build exact postfilter norm reuse against the pinned Rust-scored mainline SIQS."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

HERE=Path(__file__).resolve().parent
BASE=Path('/private/tmp/qs-mainline-rust')
OUT=Path('/private/tmp/qs-norm-cache')


def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def sub(s,old,new):
    if s.count(old)!=1: raise ValueError(('unexpected native source',old[:90],s.count(old)))
    return s.replace(old,new)


def patch(s):
    s=sub(s,'  uint8_t sieve_score;\n} siqs_candidate_t;','''  uint8_t sieve_score;
  int8_t cache_words;
} siqs_candidate_t;
typedef struct { mp_limb_t limb[2]; } cache_norm_t;''')
    s=sub(s,'  siqs_candidate_t *candidates;','''  siqs_candidate_t *candidates;
  cache_norm_t *norm_cache;
  uint32_t norm_capacity;''')
    s=sub(s,'  free(ctx->candidates);','  free(ctx->norm_cache);\n  free(ctx->candidates);')
    mark='static void siqs_filter_candidates('
    s=sub(s,mark,(HERE/'cache_native.h').read_text()+'\n'+mark)
    s=sub(s,'#if SIQS_RESIDUAL_FIRST\n  uint32_t small_exponents[SIQS_POSTFILTER_MAX_SMALL];\n#endif',
          '  uint32_t small_exponents[SIQS_POSTFILTER_MAX_SMALL];')
    s=sub(s,'    int qsign, would_pass;','    int qsign, would_pass, exponents_fit=1;')
    s=sub(s,'#if SIQS_RESIDUAL_FIRST\n          small_exponents[hit_count] = (uint32_t)exponent;\n#endif',
          '          small_exponents[hit_count] = (uint32_t)exponent;\n          exponents_fit &= exponent <= 255U;')
    s=sub(s,'        for (i = 0; i < hit_count; i++)\n          siqs_add_hit(ctx, out, small_hits[i]);',
          '''        int8_t words=cache_save_norm(ctx,out,q,qsign,exponents_fit);
        ctx->candidates[out].cache_words=words;
        for (i=0; i<hit_count; i++) {
          uint32_t row=small_hits[i];
          if (words) row |= small_exponents[i]<<CACHE_INDEX_BITS;
          siqs_add_hit(ctx,out,row);
        }''')
    start=s.index('  /* q(x) = d*A*x^2 + 2*B*x + C.  Since y =')
    end=s.index('\n  {\n    uint32_t write = hit_offset + hit_count;',start)
    section=s[start:end]
    s=s[:start]+'''  if (candidate->cache_words) {
    cache_restore_norm(rest,&ctx->norm_cache[candidate_index],candidate->cache_words);
    if (candidate->cache_words<0) {
      extra[extra_count].row=0;
      extra[extra_count++].exponent=1;
    }
  } else {
'''+ '\n'.join('  '+ln if ln and not ln.startswith('#') else ln for ln in section.splitlines())+'\n  }\n'+s[end:]
    s=sub(s,'      uint32_t fb_index = ctx->hits[hit].fb_index;','''      uint32_t entry = ctx->hits[hit].fb_index;
      uint32_t fb_index = candidate->cache_words ? (entry & CACHE_INDEX_MASK) : entry;''')
    s=sub(s,'      exponent = (uint32_t)siqs_remove_ui(rest, p);',
          '''      exponent = candidate->cache_words ? entry >> CACHE_INDEX_BITS : 0;
      if (!exponent) exponent = (uint32_t)siqs_remove_ui(rest, p);''')
    return s


def add_trace(s,reuse):
    mark='static void siqs_evaluate_candidate('
    s=sub(s,mark,(HERE/'cache_trace.h').read_text()+'\n'+mark)
    start=s.index(mark)
    end=s.index('/* Return true when the rest',start)
    f=s[start:end]
    f=sub(f,'  int32_t x = candidate->x;','  int32_t x = candidate->x;\n  uint32_t audit_omitted=0;')
    f=sub(f,'      factors[write].row = fb_index + 1;',
          '      audit_omitted += (fb_index < ctx->params.sieve_start);\n      factors[write].row = fb_index + 1;')
    spot='  if (ctx->params.max_large_primes == 3) {'
    f=sub(f,spot,'  cache_audit(ctx,poly,x,y,rest,factors,count,'+
          ('candidate->cache_words' if reuse else '0')+',audit_omitted);\n'+spot)
    return s[:start]+f+s[end:]


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--base',type=Path,default=BASE)
    ap.add_argument('--out',type=Path,default=OUT)
    ap.add_argument('--qa',action='store_true',help='build additional interposed diagnostic mounts')
    a=ap.parse_args();a.out.mkdir(exist_ok=True,parents=True)
    src=a.base/'rust_quarter_sieve.c';stock=a.base/'quarter/retained.dylib';rust=stock.parent/'librust_quarter.dylib'
    pin=json.loads((a.base/'rust-build.json').read_text())
    for path in (src,stock,rust): assert sha(path)==pin['hashes'][str(path)]
    cmds={};hashes={};base=src.read_text()
    modes=['stock','reuse']+(['qa_stock','qa_reuse','qa_fallback'] if a.qa else [])
    for mode in modes:
        mount=a.out/mode;mount.mkdir(exist_ok=True)
        shutil.copyfile(rust,mount/rust.name)
        dest=mount/'retained.dylib'
        if mode=='stock':
            shutil.copyfile(stock,dest);assert sha(stock)==sha(dest)
        else:
            use=mode!='qa_stock'; s=patch(base) if use else base
            if mode.startswith('qa_'): s=add_trace(s,use)
            local=mount/'siqs.c';local.write_text(s)
            cmd=pin['commands'][1].copy();cmd[cmd.index(str(src))]=str(local);cmd[-1]=str(dest)
            if mode=='qa_fallback': cmd.insert(1,'-DCACHE_MAX_WORDS=0')
            subprocess.run(cmd,check=True);cmds[mode]=cmd
        hashes[mode]=sha(dest)
    evidence={'source':str(src),'source_sha256':sha(src),'quarter_scorer':sha(rust),'mounts':hashes,'commands':cmds,
              'patch_sha256':{p:sha(HERE/p) for p in ('cache_build.py','cache_native.h','cache_trace.h')}}
    (a.out/'cache-build.json').write_text(json.dumps(evidence,indent=2)+'\n');print('Built',', '.join(modes))

if __name__=='__main__':main()
