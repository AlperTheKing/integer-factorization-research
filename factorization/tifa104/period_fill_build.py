"""Build an in-place periodic presieve in the matched scalar TIFA 0.5.2 archive."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess

from build_variant import compile_objects, link, source_root
from fill_build import RUST
from reflect_build import sieve_source
from root_product_build import link_public_cli
from tail_build import one
from wide_build import wide_sieve

HERE = Path(__file__).resolve().parent
SCAN = 'tifa_period_readonly_scan'
ORIGINAL = 'tifa_rust_word_scan'
DECL = """extern uint32_t tifa_period_fill(unsigned char*,uint32_t,const uint32_t*,const unsigned char*,
    const int32_t*,const int32_t*,uint32_t,uint32_t,const uint32_t*,uint32_t,unsigned char,int);
"""
PREFIX = """        const uint32_t prefix = tifa_period_fill(sieve_data,sieve_length,fbdata,log_primes->data,
            poly->sol1->data,poly->sol2->data,sieve->nprimes_no_buckets,sieve->first_sieved,
            poly->idx_of_a,nprimes_in_a,(unsigned char)sieve->threshold,sieve->next_chunkno_to_fill < 0);
"""
DIAG = r"""        uint64_t period = 1;
        uint32_t included=0, first_prime=0;
        for (uint32_t i=sieve->first_sieved; i<prefix; ++i) {
            bool active=true;
            for (uint32_t j=0; j<nprimes_in_a; ++j) if(poly->idx_of_a[j]==i) active=false;
            if (active) {
                if (!included) first_prime=fbdata[i];
                period*=fbdata[i];
                ++included;
            }
        }
        fprintf(stderr,"PERIOD %d %u %u %u %llu\n",sieve->next_chunkno_to_fill,
                sieve_length,first_prime,included,(unsigned long long)period);
"""


def readonly_kernel(out):
    text = (HERE / 'scan.rs').read_text()
    text = one(text, ORIGINAL + '(', SCAN + '(')
    text = one(text, '    threshold: u8,', '    _threshold: u8,')
    for line in ('                        data.add(pos).write_bytes(threshold, byte + 1 - pos);\n',
                 '        data.add(pos).write_bytes(threshold, 32);\n',
                 '        *data.add(pos) = threshold;\n'):
        text = one(text, line, '')
    source = out / 'readonly.rs'
    source.write_text(text)
    return source


def patch(src, periodic, checked):
    # An eligible context always overwrites every score before the next fill.
    src = one(src, 'if (!sieve->clean) {', 'if (!sieve->clean && !single_rust_fill(sieve)) {')
    pos = src.index('extern void ' + ORIGINAL + '(')
    end = src.index(');', pos) + 2
    proto = src[pos:end]
    src = one(src, proto, proto+'\n'+proto.replace(ORIGINAL, SCAN))
    for sign in ('1', '-1'):
        call = f'    scan_chunk(siqs_sieve->sieve->data, iend, sieve_begin, {sign},'
        src = one(src, call, f'''    if (single_rust_fill(siqs_sieve)) {{
        {SCAN}(siqs_sieve->sieve->data,iend,sieve_begin,{sign},&siqs_sieve->scan_begin,
            survivors->data,bytes,&survivors->length,nsurvivors,(unsigned char)siqs_sieve->threshold);
        return SUCCESS;
    }}
''' + call)
    anchor = '        if (sieve->next_chunkno_to_fill > 0) {\n            tifa_rust_fill_single'
    if periodic:
        src = one(src, 'extern void tifa_fill_counts(', DECL+'extern void tifa_fill_counts(')
        src = one(src, anchor, PREFIX + (DIAG if checked else '') + anchor)
        before = '                sieve->first_sieved, poly->idx_of_a, nprimes_in_a);'
        assert src.count(before) == 2
        src = src.replace(before, before.replace('sieve->first_sieved','prefix'))
    else:
        src = one(src,anchor,'        TIFA_MEMSET(sieve_data, sieve->threshold, sieve_length);\n'+anchor)
    if checked:
        src = one(src,'memcpy(scores, s->sieve->data, width);','memset(scores,(unsigned char)s->threshold,width);')
    return src


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ('stock','combined','expanded','drivers','gmp','flint','mpfr','out'):
        parser.add_argument(field,type=lambda s:Path(s).resolve())
    a=parser.parse_args()
    a.out.mkdir()
    kernel = a.out/'period_fill.o'
    scan = a.out/'period_readonly.o'
    for src,obj in [(HERE/'period_fill.rs',kernel),(readonly_kernel(a.out),scan)]:
        subprocess.run([*RUST,'--crate-type=lib','--emit=obj','-C','panic=abort',src,'-o',obj],check=True)
    subprocess.run([*RUST,'--test',HERE/'period_fill.rs','-o',a.out/'period-test'],check=True)
    subprocess.run([a.out/'period-test'],check=True)
    raw = source_root(a.stock)/'lib/utils/src/siqs_sieve.c'
    base = wide_sieve(raw.read_text())
    standard = sieve_source(base,False)
    assert standard==(a.expanded/'siqs_sieve.c').read_text()
    original = a.combined/'libtifa-root-product.a'
    expanded = a.expanded/'libtifa-fast.a'
    def member(lib,x):
        return subprocess.check_output(['ar','p',lib,x])
    assert member(original,'siqs_sieve.c.o')==member(expanded,'siqs_sieve.c.o')
    args=(a.flint,a.gmp,a.mpfr)
    native = a.stock/'build/lib/libtifa.a'
    for mode in ('default','balanced'):
        for name,lib in [('stock',native),('combined',original)]:
            link(a.stock,a.out/f'{name}-{mode}',a.drivers/f'driver-{mode}.c',[],*args,archive=lib)

    for name,periodic,checked in [('reset',False,False),('period',True,False),('checked',True,True)]:
        text=patch(sieve_source(base,checked),periodic,checked)
        obj,=compile_objects(a.stock,a.out/name,{'siqs_sieve.c':text})
        objects=[obj,scan]+([kernel] if periodic else [])
        lib=a.out/f'libtifa-{name}.a'
        shutil.copyfile(original,lib)
        env=dict(os.environ,ZERO_AR_DATE='1')
        subprocess.run(['ar','r',lib,*objects],check=True,env=env)
        subprocess.run(['ranlib',lib],check=True,env=env)
        assert all(member(lib,o.name)==o.read_bytes() for o in objects)
        for mode in (('balanced',) if checked else ('default','balanced')):
            link(a.stock,a.out/f'{name}-{mode}',a.drivers/f'driver-{mode}.c',[],*args,archive=lib)
        if name=='period':
            link_public_cli(a.stock,a.gmp,lib,a.out/'tifa-fast')


if __name__=='__main__':
    main()
