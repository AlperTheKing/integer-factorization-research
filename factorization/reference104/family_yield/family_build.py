"""Build one SIQS family architecture over the exact pinned deferred-provenance solver."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

HERE = Path(__file__).resolve().parent
BASE = Path('/private/tmp/qs-early-square/deferred')
OUT = Path('/private/tmp/qs-family-yield')
Q_VALUES = (6,7,8,9,10)
PARENT = BASE/'deferred_main.c'


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def once(text,old,new):
    if text.count(old)!=1:
        raise ValueError(f'unexpected source count for {old!r}')
    return text.replace(old,new)


def build(q,dest,chooser=None,diagnostics=True,objects=(),qa_only=False):
    if q not in Q_VALUES:
        raise ValueError(q)
    pin=json.loads((BASE/'release.json').read_text())
    for path,hash_ in pin['sha256'].items():
        assert sha(Path(path)) == hash_
    dest.mkdir(parents=True,exist_ok=True)
    core=PARENT.read_text()
    if q!=9:
        core=once(core,'  p->q_count = policy.q_count;',
                  f'  p->q_count = (p->bits >= 198U && p->bits <= 206U && policy.q_count == 9U) ? {q}U : policy.q_count;')
    if chooser:
        local=dest/'siqs_choose_inc.c'
        if chooser.resolve()!=local.resolve():
            shutil.copyfile(chooser,local)
    else:
        assert not (dest/'siqs_choose_inc.c').exists(),'stale local chooser'
    src=dest/'native_main.c'
    src.write_text(core)
    command=pin['commands'][-1].copy()
    command[command.index(str(PARENT))]=str(src)
    for name in ('libdeferred.dylib','librust_quarter.dylib'):
        shutil.copyfile(BASE/name,dest/name)
        command[command.index(str(BASE/name))]=str(dest/name)
    output=dest/'retained.dylib'
    command[-1]=str(output)
    for obj in objects:
        command.insert(command.index('-lgmp'),str(obj.resolve()))
    if qa_only:
        prior=json.loads((dest/"native-build.json").read_text())
        assert prior["source"]==sha(src) and prior["provider"]==sha(output) and prior["release_command"]==command
    elif q==9 and not chooser and not objects:
        shutil.copyfile(BASE/'retained.dylib',output)
    else:
        subprocess.run(command,check=True)
    obj=dict(q=q,stock_control=q==9 and not chooser and not objects,source=sha(src),provider=sha(output),
             chooser=sha(chooser) if chooser else None,parent=sha(PARENT),release_command=command,
             objects={str(obj.resolve()):sha(obj) for obj in objects})
    (dest/'native-build.json').write_text(json.dumps(obj,indent=2)+'\n')
    print(dest.name,sha(output),flush=True)
    if diagnostics:
        audit=dest/'native_diagnostic.c'
        core=once(core,'#include "siqs_choose_inc.c"', '#include "siqs_choose_inc.c"\n'+(HERE/'native_family.h').read_text())
        anchor='static void siqs_sieve_polynomial(siqs_ctx_t *ctx, siqs_poly_t *poly) {'
        core=once(core,anchor,anchor+'\n  native_check_polynomial(ctx, poly);')
        anchor='  siqs_solve_final_batch(ctx);'
        core=once(core,anchor,anchor+'''
  fprintf(stderr,"NATIVE_TOTAL %llu %llu %llu %u %llu %llu %llu %u %u\\n",
      (unsigned long long)family_count,(unsigned long long)poly_count,
      (unsigned long long)ctx->total_candidates,ctx->full_count,
      (unsigned long long)ctx->accepted_smooth,(unsigned long long)ctx->accepted_one_lp,
      (unsigned long long)(poly_count*2ULL*ctx->params.half_interval),
      ctx->factor_found,ctx->bids ? ctx->bids->processed : 0U);
''')
        audit.write_text(core)
        driver=dest/'native_driver.c'
        template=(HERE.parent/'sieve_norm/profile_driver.c').read_text()
        driver.write_text(once(template,'gmp_siqs(n,&count,0,1,cap,0)','gmp_siqs(n,&count,0,3,cap,0)'))
        probe=[v for v in command if v!='-dynamiclib' and not v.startswith('-Wl,-exported_symbol,')]
        adapter=next(v for v in probe if v.endswith('/parallel_ref.c'))
        probe[probe.index(adapter)]=str(driver)
        probe[probe.index(str(src))]=str(audit)
        probe[-1]=str(dest/'native_probe')
        subprocess.run(probe,check=True)
        obj.update(probe=sha(dest/'native_probe'),audit=sha(audit),probe_command=probe)
        (dest/'native-build.json').write_text(json.dumps(obj,indent=2)+'\n')
    return obj


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--q',type=int,choices=Q_VALUES,nargs='+',default=list(Q_VALUES))
    p.add_argument('--dest',type=Path)
    p.add_argument('--chooser',type=Path)
    p.add_argument('--object',type=Path,action='append',default=[])
    p.add_argument('--release-only',action='store_true')
    p.add_argument('--qa-only',action='store_true')
    a=p.parse_args()
    if (a.dest or a.chooser or a.object) and len(a.q)!=1:
        p.error('custom build requires a single q')
    for q in a.q:
        build(q,a.dest or OUT/f'q{q}',a.chooser,not a.release_only,a.object,a.qa_only)
