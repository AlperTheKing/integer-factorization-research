"""Attach a same-input two-worker A4 phase to the exact frozen complete-factor driver."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

HERE=Path(__file__).resolve().parent
BUILD=Path("/private/tmp/smooth-adaptive")
A4_DIR=Path("/private/tmp/pairproof-a4-01")
GMP=Path("/opt/homebrew/opt/gmp")


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def replace(src,old,new):
    if src.count(old)!=1:
        raise ValueError(f"expected one source anchor: {old}")
    return src.replace(old,new)


def attach(src):
    anchor='static int accepted(int v) { return v==1 || v==2; }'
    src=replace(src,anchor,anchor+'\n#include "a4_parallel.h"')
    src=replace(src,'    init_primes();','''    init_primes();
    struct a4_shards verifier={0};
    if (!a4_shards_init(&verifier,decide,workers)) return 2;''')
    src=replace(src,'''        for (unsigned i=0;i<BASE;i++) if (out.e[i]) {
            if (out.e[i]>MAX_BITS || !accepted(decide(ps[i]))) return 4;
            calls++;
        }''','''        if (!a4_small_factors(&verifier,out.e)) return 4;
        calls+=verifier.caller_calls+verifier.helper_calls;''')
    src=replace(src,'        uint64_t elapsed=now(CLOCK_MONOTONIC)-start;',
                '''        uint64_t elapsed=now(CLOCK_MONOTONIC)-start;
        if (verifier.ledger)
            fprintf(stderr,"A4_SHARDS %s %u %u %u %u %u\\n",line,verifier.split,
                    verifier.caller_calls,verifier.helper_calls,calls,rejects);''')
    src=replace(src,'    free(line);','    a4_shards_free(&verifier);\n    free(line);')
    return src


def build():
    original=HERE/'driver.c'
    pinned=json.loads((HERE/'measurement_pins.json').read_text())
    def contains(obj,key,val):
        if isinstance(obj,dict):
            return obj.get(key)==val or any(contains(v,key,val) for v in obj.values())
        return False
    assert contains(pinned,'driver.c',sha(original)), 'frozen driver changed'
    BUILD.mkdir(parents=True,exist_ok=True)
    src=BUILD/'a4_parallel_driver.c'; src.write_text(attach(original.read_text()))
    driver=BUILD/'driver_a4_parallel'
    cmd=['clang','-O3','-std=c11','-fno-vectorize','-fno-slp-vectorize','-Wall','-Wextra',
         '-I'+str(HERE),'-I'+str(GMP/'include'),'-L'+str(GMP/'lib'),str(src),'-lgmp','-lpthread','-o',str(driver)]
    subprocess.run(cmd,check=True)
    embedded=A4_DIR/'speedup/anchor4/v2/a4v2.c'
    audit=json.loads((A4_DIR/'a4-build.json').read_text())
    assert sha(embedded)==audit['embedded_sha256']
    assert sha(A4_DIR/'liba4pair.dylib')==audit['library_sha256']
    record=dict(original=sha(original),builder=sha(Path(__file__)),header=sha(HERE/'a4_parallel.h'),
                derived=sha(src),driver=sha(driver),command=cmd,a4=sha(A4_DIR/'liba4pair.dylib'),
                embedded_a4_source=sha(embedded),a4_bridge=audit['bridge_sha256'],
                a4_gap_table=sha(embedded.parent/'primes_gap.h'))
    (HERE/'a4_parallel_build.json').write_text(json.dumps(record,indent=2)+'\n')
    print(driver,record['driver'])


if __name__=='__main__': build()
