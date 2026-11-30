"""Attach the generic Rust root initializer to fixed-q SIQS sources, preserving native fallback."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess

from family_build import HERE,OUT as FAMILIES,once,sha

ROOT=Path('/private/tmp/qs-family-roots')
KERNEL=FAMILIES/'root-kernel/libfamily_roots.dylib'
ARMS=(6,7,8,9)


def attach(core):
    marker='  siqs_A_search_t *A_search;\n} siqs_poly_t;'
    core=once(core,marker,'''  siqs_A_search_t *A_search;
  void *fy_state;
  uint8_t fy_init_attempted;
#ifdef FY_DIFFERENTIAL
  uint32_t *fy_scratch;
  uint8_t fy_forced;
#endif
} siqs_poly_t;

extern void *fy_roots_new(const uint32_t *,const uint32_t *,size_t,uint32_t);
extern int fy_roots_fill(void *,uint32_t,uint32_t,const uint32_t *,const uint32_t *,
                         uint32_t,uint32_t,uint32_t *,uint32_t *,uint32_t *);
extern void fy_roots_free(void *);
#ifdef FY_DIFFERENTIAL
extern void fy_roots_stats(const void *,uint64_t *,uint64_t *);
#endif
''')
    anchor='  siqs_choose_A_clear(poly);'
    core=once(core,anchor,anchor+'''
  if (poly->fy_state) fy_roots_free(poly->fy_state);
#ifdef FY_DIFFERENTIAL
  free(poly->fy_scratch);
#endif''')
    start=core.index('static void siqs_first_B_and_roots(')
    end=core.index('/* Set the expected score',start)
    body=core[start:end]
    lo=body.index('  for (j = 1; j < ctx->params.fb_size; j++) {')
    hi=body.index('  siqs_set_special_roots(ctx, poly);',lo)
    orig='static void fy_original_ordinary(siqs_ctx_t *ctx,siqs_poly_t *poly) {\n  uint32_t i,j;\n'+body[lo:hi]+'}\n'
    stop=body.index('#ifdef SIQS_DEBUG',hi)
    modified=body[:lo]+'  fy_family_setup(ctx,poly,gamma_values,delta);\n'+body[stop:]
    modified=once(modified,'  uint32_t i, j;', '  uint32_t i, gamma_values[SIQS_MAX_A_PRIMES];\n  unsigned delta;')
    modified=once(modified,'    mpz_mul_ui(poly->H[i], adiv, gamma);',
                  '    gamma_values[i] = gamma;\n    mpz_mul_ui(poly->H[i], adiv, gamma);')
    modified=once(modified,'  if (ctx->params.poly_d == 2 && mpz_even_p(poly->B))',
                  '  delta = ctx->params.poly_d == 2 && mpz_even_p(poly->B);\n  if (delta)')
    core=core[:start]+orig+'\n'+(HERE/'root_native.h').read_text()+'\n'+modified+core[end:]
    return core+'''
#ifdef FY_DIFFERENTIAL
unsigned fy_degree_for(mpz_srcptr n) {
  siqs_parameters_t p;
  unsigned bits=(unsigned)mpz_sizeinbase(n,2);
  siqs_select_parameters(&p,n,siqs_initial_policy_band(bits,0));
  long k=native_choose(n,p.fb_size,p.multiplier_refine_divisor);
  return ((unsigned long)k*mpz_fdiv_ui(n,8))%8==1 ? 2U : 1U;
}
#endif
'''


def build(q,cols,kernel=KERNEL,qa=True):
    parent=FAMILIES/f'q{q}'
    pin=json.loads((parent/'native-build.json').read_text())
    assert pin['source']==sha(parent/'native_main.c')
    assert pin['provider']==sha(parent/'retained.dylib')
    dest=(ROOT if cols==64 else ROOT/f'c{cols}')/f'q{q}'
    dest.mkdir(parents=True,exist_ok=True)
    assert not (dest/'siqs_choose_inc.c').exists()
    src=dest/'root_main.c'
    src.write_text(attach((parent/'native_main.c').read_text()))
    cmd=pin['release_command'].copy()
    cmd[cmd.index(str(parent/'native_main.c'))]=str(src)
    libraries={}
    for name in ('libdeferred.dylib','librust_quarter.dylib'):
        shutil.copyfile(parent/name,dest/name)
        cmd[cmd.index(str(parent/name))]=str(dest/name)
        libraries[name]=sha(dest/name)
    name='libfamily_roots.dylib'
    shutil.copyfile(kernel,dest/name)
    libraries[name]=sha(dest/name)
    cmd.insert(cmd.index('-lgmp'),str(dest/name))
    cmd.insert(1,f'-DFY_CACHE_COLUMNS={cols}')
    release=dest/'retained.dylib'
    cmd[-1]=str(release)
    subprocess.run(cmd,check=True)
    obj=dict(q=q,cache_columns=cols,source_sha256=sha(src),parent_sha256=pin['provider'],
             dependencies=libraries,release_sha256=sha(release),command=cmd)
    if qa:
        prog=dest/'root_probe'
        probe=[v for v in cmd if v!='-dynamiclib' and not v.startswith('-Wl,-exported_symbol,')]
        probe.insert(1,'-DFY_DIFFERENTIAL')
        driver=dest/'root_driver.c'
        driver_src=(parent/'native_driver.c').read_text()
        anchor='int main(int argc,char **argv) {'
        driver_src=once(driver_src,anchor,'''#include <string.h>
extern unsigned fy_degree_for(mpz_srcptr);
'''+anchor+'''
    if (argc==2 && strcmp(argv[1],"--degree")==0) {
        char number[128];
        mpz_t n;
        mpz_init(n);
        while(scanf("%127s",number)==1) {
            if(mpz_set_str(n,number,16) || mpz_sgn(n)<=0) return 2;
            printf("%s %u\\n",number,fy_degree_for(n));
        }
        mpz_clear(n);
        return 0;
    }''')
        driver.write_text(driver_src)
        needle=next(v for v in probe if v.endswith('/parallel_ref.c'))
        probe[probe.index(needle)]=str(driver)
        probe[-1]=str(prog)
        subprocess.run(probe,check=True)
        obj.update(diagnostic_sha256=sha(prog),diagnostic_command=probe)
    (dest/'root-build.json').write_text(json.dumps(obj,indent=2)+'\n')
    print(q,cols,obj['release_sha256'],flush=True)
    return obj


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--q',type=int,nargs='+',choices=ARMS,default=list(ARMS))
    p.add_argument('--columns',type=int,choices=[16,64],default=64)
    p.add_argument('--kernel',type=Path,default=KERNEL)
    p.add_argument('--release-only',action='store_true')
    args=p.parse_args()
    for q in args.q: build(q,args.columns,args.kernel,not args.release_only)
