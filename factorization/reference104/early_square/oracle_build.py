"""Make a diagnostic table containing only N and original full-relation IDs, and its release/QA DSOs."""
import argparse
import csv
import gzip
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

HERE = Path(__file__).resolve().parent
NATIVE = Path('/private/tmp/qs-early-square')
OUT = Path('/private/tmp/qs-early-square-oracle')


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def once(src, old, new):
    if src.count(old) != 1:
        raise ValueError(('changed native source',old))
    return src.replace(old,new)


def table():
    by_n = json.load(gzip.open(HERE/'deferred_supports.json.gz','rt'))
    with (HERE/'native-fixtures.tsv').open() as f:
        fixed=list(csv.DictReader(f, delimiter='\t'))
    result=['typedef struct { const char *hex; uint32_t count; const uint32_t *ids; } oracle_support_t;']
    entries=[]
    for i,r in enumerate(fixed):
        n=r['n_hex']; ids=by_n[n][-1]
        assert bool(ids) and sorted(set(ids))==ids and ids[0]>=0
        result.append(f'static const uint32_t fixture{i}[]={{'+','.join(map(str,ids))+'};')
        entries.append(f'{{"{n}",{len(ids)},fixture{i}}}')
    result.append('static const oracle_support_t oracle_table[]={'+','.join(entries)+'};')
    return '\n'.join(result)+'\n'


def oracle(src):
    src=once(src,'  uint32_t rows, words, rank, processed;',
             '  uint32_t rows, words, rank, processed;\n  const uint32_t *oracle_ids;\n  uint32_t oracle_count, oracle_last;')
    marker='static void siqs_bids_add(siqs_ctx_t *ctx) {'
    src=once(src,marker,'#include "oracle_native.h"\n'+marker)
    return once(src,'    else siqs_bids_add_packed(ctx, id);','    else oracle_add_row(ctx, id);')


def trace(src):
    marker='static void siqs_store_full(siqs_ctx_t *ctx, siqs_full_relation_t *r) {'
    src=once(src,marker,'#include "oracle_trace.h"\n'+marker)
    src=once(src,'  ctx->full[ctx->full_count++] = r;','  ctx->full[ctx->full_count++] = r;\n  oracle_write_row(ctx,r);')
    return once(src,'  s->dependencies++;','  fprintf(stderr,"BIDS_CLASS %u %u %u\\n",id,classification,count);\n  s->dependencies++;')


def build(prepare_only=False):
    OUT.mkdir(exist_ok=True,parents=True)
    (OUT/'oracle_ids.h').write_text(table())
    source_pins=json.loads((HERE/'pins.json').read_text())
    eager=NATIVE/'bids/native_main.c';deferred=NATIVE/'deferred/deferred_main.c'
    assert sha(eager)==source_pins['bids/native_main.c'] and sha(deferred)==source_pins['deferred/deferred_main.c']
    eager_cmd=json.loads((HERE/'native-build.json').read_text())['builds']['bids']['command']
    deferred_cmd=json.loads((HERE/'deferred-build.json').read_text())['commands'][-1]
    details={}
    for name in ('oracle','oracle-trace','bids-trace','deferred-trace'):
        dest=OUT/name;dest.mkdir(exist_ok=True)
        d=name=='deferred-trace';o=name.startswith('oracle');audit=name.endswith('trace')
        original=deferred if d else eager
        src=original.read_text()
        if o:src=oracle(src)
        if audit:src=trace(src)
        path=dest/'native.c';path.write_text(src)
        bridge=HERE.parent/'parallel_ref.c'
        cmd=(deferred_cmd if d else eager_cmd).copy()
        if o:
            # A domain-specific wrapper fails before starting the solver on an
            # unlisted modulus or worker cap. Matching inputs use the untouched
            # original factor provider after this constant-sized membership test.
            bs=bridge.read_text();bs=once(bs,'int parallel_factor(const mpz_t n,',
                '#include <string.h>\n#include "oracle_ids.h"\nint parallel_factor(const mpz_t n,')
            mark='#if defined(TIFA)\n    /* The published'
            bs=once(bs,mark,'''    if (api_threads != 1 || mpz_sgn(n) <= 0 || mpz_sizeinbase(n,2)>212) return 0;
    char hex[54]; mpz_get_str(hex,16,n);
    size_t i;
    for (i=0;i<sizeof(oracle_table)/sizeof(oracle_table[0]);i++) if (!strcmp(hex,oracle_table[i].hex)) break;
    if (i==sizeof(oracle_table)/sizeof(oracle_table[0])) return 0;
'''+mark)
            sh=dest/'bridge.c';sh.write_text(bs);cmd[cmd.index(str(bridge))]=str(sh)
        cmd[cmd.index(str(original))]=str(path)
        for arg in list(cmd):
            if arg.endswith('.dylib') and Path(arg).name.startswith('lib'):
                lib=Path(arg);copy=dest/lib.name;shutil.copyfile(lib,copy);cmd[cmd.index(arg)]=str(copy)
        cmd[1:1]=['-I'+str(OUT),'-I'+str(HERE)]+(['-DORACLE_DIAGNOSTIC'] if audit else [])
        lib=dest/'retained.dylib';cmd[-1]=str(lib)
        if not prepare_only:
            subprocess.run(cmd,check=True)
            details[name]=dict(source=sha(path),solver=sha(lib),commands=cmd,selector=sha(dest/'librust_quarter.dylib'))
    if not prepare_only:
        record=dict(builds=details,generated_rows=sha(OUT/'oracle_ids.h'),source=sha(Path(__file__)),
                    full_supports=sha(HERE/'deferred_supports.json.gz'),native=sha(HERE/'oracle_native.h'),
                    trace=sha(HERE/'oracle_trace.h'))
        (HERE/'oracle-build.json').write_text(json.dumps(record,indent=2)+'\n')
    print('Prepared original-row ID table and', 'sources.' if prepare_only else 'four native mounts.')

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--prepare-only',action='store_true')
    build(ap.parse_args().prepare_only)
