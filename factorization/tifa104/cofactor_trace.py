"""Export the exact signed SIQS candidates of the expanded service on the frozen mixed panel."""
import argparse
import csv
import io
import os
from pathlib import Path
import subprocess
from build_variant import compile_objects, link
from tail_build import one, tail_source
from bench import sha

HERE = Path(__file__).resolve().parent


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ('stock','package','ext','grid','gmp','flint','mpfr','out'):
        p.add_argument(key,type=Path)
    a = p.parse_args()
    a.out.mkdir()
    native = a.stock/'tifa_factor-0.5.1/lib/algo/src/siqs.c'
    src = tail_source(native.read_text())
    if src!=(a.package/'siqs.c').read_text() or sha(a.grid)!=sha(HERE/'tune-grid.tuning') or a.grid.name!='siqs.tuning':
        raise ValueError('package or table mismatch')
    pos = '    set_siqs_sieve_threshold(context->sieve, params->threshold);'
    src = one(src,pos,pos+'''
    gmp_fprintf(stderr, "C %Zx %u %u", context->n, context->multiplier, params->use_large_primes);
    for (uint32_t i=0; i<context->factor_base->length; ++i)
        fprintf(stderr, " %u", context->factor_base->data[i]);
    fputc(10,stderr);''')
    pos = '    const uint32_t first_new = context->u->length;'
    src = one(src,pos,pos+'''
    fprintf(stderr, "B %u %u\\n", first_new, context->cand_u->length);
    for (uint32_t i=0; i<context->cand_u->length; ++i) {
        uint32_t key=context->cand_a_idx->data[i];
        gmp_fprintf(stderr, "R %Zx %Zx %Zx\\n", context->cand_u->data[i],
            context->cand_redgx->data[i], context->a_values->data[key]);
    }''')
    objs = compile_objects(a.stock,a.out,{'siqs.c':src})
    binpath = a.out/'trace'
    link(a.stock,binpath,a.ext/'driver.c',objs,a.flint,a.gmp,a.mpfr,archive=a.package/'libtifa-fast.a')
    panel = list(csv.DictReader((HERE/'joint_holdout-inputs.tsv').read_text().splitlines(),delimiter='\t'))
    with (a.out/'trace.txt').open('w') as dest:
        for low in (True,False):
            subset = [r for r in panel if (int(r['bits'])<=104)==low]
            data = io.StringIO()
            writer = csv.DictWriter(data,fieldnames=list(subset[0]),delimiter='\t')
            writer.writeheader()
            writer.writerows(subset)
            env = dict(os.environ,TIFA_TUNING_DIR=str(a.grid.resolve().parent if low else a.out.resolve()),OMP_NUM_THREADS='1')
            run = subprocess.run([binpath.resolve()],input=data.getvalue(),stderr=dest,stdout=subprocess.PIPE,
                                 env=env,text=True,check=True)
            for expected,r in zip(subset,csv.DictReader(io.StringIO(run.stdout),delimiter='\t'),strict=True):
                if any(r[k]!=expected[k] for k in expected) or r['fallback']!='0':
                    raise ValueError('factorization verification failed')


if __name__=='__main__':
    main()
