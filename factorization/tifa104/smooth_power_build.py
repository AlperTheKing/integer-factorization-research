"""Build the degree-eight smooth-part candidate as an optional expanded TIFA archive."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess

from build_variant import compile_objects, link, source_root
from fill_build import RUST
from reflect_build import checked, once

HERE = Path(__file__).resolve().parent
BERN = "924bcdcdb1b1ffa4385da2bef8a39d21e3a1df520cea6e3178d1efbb2cdb568c"
EXPANDED = "b2271596756ae45ce56f2129d497eaaa89bc27cd60b7eb8691c5bcc1fe7d776e"
NAMES = ("bern_21_rt_pairs_siqs", "bern_21_rt_pairs_lp_siqs")


def weighted_object(src, qa):
    # Compile a second, specialized pair of functions. The ordinary public
    # functions stay in the unmodified bernsteinisms.c.o archive member.
    header = src[:src.index('#define DEBUG')]
    body = src[src.index('#if !defined(BERN_SIQS_DIRECT_MAX_LIMBS)'):
               src.index('uint32_t djb_batch_rt(smooth_filter_t* const filter,')]
    body = once(body, '#define SMOOTH_1_SQUARINGS 6', '#define SMOOTH_1_SQUARINGS 3')
    body = once(body, 'pow2e_mod_odd(r, yo, e)', 'pow2e_mod_odd(r, yo, 3)')
    body = once(body, 'pow2e_mod_odd(mpz_getlimbn(yk, 0), yo1, e)',
                'pow2e_mod_odd(mpz_getlimbn(yk, 0), yo1, 3)')
    rename = ''.join(f'#define {name} power8_{name}\n' for name in NAMES)
    return rename + header + body + ((HERE/'smooth_power_test.c').read_text() if qa else '')


def patched_siqs(src):
    src = once(src, '    mpz_tree_t *ptree;', '    mpz_tree_t *ptree;\n'
               '    bool power8_active;\n    mpz_t power8;')
    marker = '    context->ptree = prod_tree_ui(context->factor_base);'
    src = once(src, marker, marker + '''
    context->power8_active = mpz_sizeinbase(context->n, 2) <= 104;
    if (context->power8_active) {
        mpz_init_set(context->power8, context->ptree->data[0]);
        uint32_t words[32];
        const size_t count = tifa_smooth_power_extra(context->factor_base->data,
            context->factor_base->length, words, 32);
        if (count > 32) abort();
        for (size_t i = 0; i < count; ++i)
            mpz_mul_ui(context->power8, context->power8, words[i]);
    }''')
    marker = '        free_mpz_tree(context->ptree);'
    src = once(src, marker, '        if (context->power8_active) mpz_clear(context->power8);\n'+marker)
    anchor = 'inline static void\nkeep_relations_with_smooth_gx(siqs_context_t* const context) {'
    decl = ''.join(f'extern __typeof__({n}) power8_{n};\n' for n in NAMES)
    src = once(src, anchor, decl + anchor)
    for name in NAMES:
        src = once(src, '        '+name+'(\n', '        (context->power8_active ? power8_'+name+' : '+name+')(\n')
    old = '            context->ptree->data[0]\n'
    assert src.count(old) == 2
    src = src.replace(old, '            context->power8_active ? context->power8 : context->ptree->data[0]\n')
    return '#include <stddef.h>\n#include <stdint.h>\nextern size_t tifa_smooth_power_extra(const uint32_t*, size_t, uint32_t*, size_t);\n' + src


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    for name in ('stock','package','driver','gmp','flint','mpfr','out'):
        ap.add_argument(name, type=Path)
    ap.add_argument('--qa', action='store_true')
    a = ap.parse_args()
    a.out.mkdir()
    source = source_root(a.stock)/'lib/utils/src/bernsteinisms.c'
    x, = compile_objects(a.stock, a.out, {source.name: weighted_object(checked(source,BERN),a.qa)})
    bern = a.out/'smooth_power_bern.o'
    x.rename(bern)
    siqs, = compile_objects(a.stock, a.out, {'siqs.c':patched_siqs(checked(a.package/'siqs.c',EXPANDED))})
    rust = a.out/'smooth_power.o'
    subprocess.run([*RUST,'-C','panic=abort','--crate-type=lib','--emit=obj',HERE/'smooth_power.rs','-o',rust],check=True)
    objects = (bern,siqs,rust)
    archive = a.out/'libtifa-smooth-power.a'
    shutil.copyfile(a.package/'libtifa-fast.a',archive)
    subprocess.run(['ar','r',archive,*objects],env=dict(os.environ,ZERO_AR_DATE='1'),check=True)
    subprocess.run(['ranlib',archive],check=True)
    for obj in objects:
        assert subprocess.check_output(['ar','p',archive,obj.name]) == obj.read_bytes()
    link(a.stock,a.out/'service',a.driver,[],a.flint,a.gmp,a.mpfr,archive=archive)
    if a.qa:
        main_c = a.out/'main.c'
        main_c.write_text('extern int smooth_power_test(void);\nint main(void) {return smooth_power_test();}\n')
        link(a.stock,a.out/'oracle',main_c,[],a.flint,a.gmp,a.mpfr,archive=archive)
        subprocess.run([*RUST,'--test',HERE/'smooth_power.rs','-o',a.out/'test'],check=True)
        subprocess.run([a.out/'test','--test-threads=1'],check=True)


if __name__ == '__main__':
    main()
