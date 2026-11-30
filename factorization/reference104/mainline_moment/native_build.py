"""Build the four frozen scalar mainline SIQS policies from a pinned upstream tree."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
from thread_pool import apply as patch_thread_pool

HERE = Path(__file__).resolve().parent
PIN = '9aae19efead320e4848464997c29c5fea3baaef4'
MODES = {'stock': 0, 'positive': 1, 'log': 2, 'quarter': 3}

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def one(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f'expected one marker, saw {text.count(old)}: {old}')
    return text.replace(old,new)

def selection(source):
    start = source.index('static void siqs_score_multiplier_list(')
    end = source.index('/* Rank WANTED candidates',start)
    score = source[start:end].replace('siqs_score_multiplier_list','native_score_list')
    score = one(score,'const uint32_t *kval','const int32_t *kval')
    score = one(score,'siqs_multiplier_base_score(nmod8, kval[index])','native_base(nmod8,kval[index])')
    score = one(score,'    double logp;','    double split, ramified;')
    score = one(score,'    logp = log((double)p);','''#if NATIVE_MODEL == 2
    double logp = log((double)p);
    ramified = logp / p;
    split = 2.0 * logp / (p - 1);
#else
    double z = sqrt(sqrt((double)p));
    ramified = 4.0 * log1p((z-1.0)/p);
    split = 4.0 * log1p(2.0*(z-1.0)/(p-z));
#endif''')
    score = one(score,'uint32_t index, k, km;', 'uint32_t index, magnitude, km;\n      int32_t k;')
    score = one(score,'km = k < p ? k : k % p;',
                'magnitude = (uint32_t)abs(k);\n      km = magnitude < p ? magnitude : magnitude % p;')
    score = one(score,'score[index] += logp / p;', 'score[index] += ramified;')
    score = one(score,'siqs_jacobi_reduced_odd_u32(km, p) == nsymbol',
                'siqs_jacobi_reduced_odd_u32(km, p) == ((k < 0 && (p & 3U) == 3U) ? -nsymbol : nsymbol)')
    score = one(score,'score[index] += 2.0 * logp / (p - 1);','score[index] += split;')

    start = source.index('static unsigned long siqs_choose_multiplier(')
    end = source.index('/* Returns zero when a factor of N', start)
    choose = source[start:end]
    choose = one(choose,'static unsigned long siqs_choose_multiplier','static long native_choose')
    choose = one(choose,'uint32_t kval[','int32_t kval[')
    choose = choose.replace('siqs_score_multiplier_list','native_score_list')
    choose = one(choose,'  siqs_multiplier_policy(bits,', '''  if (bits < 132 || bits > 192)
    return (long)siqs_choose_multiplier(n,fb_size,refine_divisor);
  siqs_multiplier_policy(bits,''')
    marker='  if (bits >= SIQS_MULTIPLIER_CASCADE_FIRST_BITS)'
    choose = one(choose,marker,'''#if NATIVE_MODEL == 2 || NATIVE_MODEL == 3
  if (kcount > SIQS_MULTIPLIER_CAPACITY/2)
    croak("SIQS: signed multiplier pool exceeds bounded storage");
  uint32_t positive = kcount;
  for (i=0; i<positive; i++) kval[kcount++] = -kval[i];
#endif
''' + marker)
    return source[:end]+(HERE/'native_score.h').read_text()+'\n'+score+choose+source[end:]

def scientific(source):
    source = selection(source)
    source = one(source,'  unsigned long multiplier;', '  long multiplier;')
    source = one(source,'ctx->multiplier = siqs_choose_multiplier(', 'ctx->multiplier = native_choose(')
    source = one(source,'mpz_mul_ui(ctx->kn, n, ctx->multiplier);', 'mpz_mul_si(ctx->kn, n, ctx->multiplier);')
    source = one(source,'# siqs mult %lu,', '# siqs mult %ld,')
    start = source.index('  mpz_mul_ui(poly->target_A, ctx->kn, 2);')
    end = source.index('\n}',start)
    source = source[:start]+'  native_target(poly->target_A, ctx);'+source[end:]
    marker='static void siqs_poly_init(siqs_ctx_t *ctx, siqs_poly_t *poly) {'
    source = one(source,marker,(HERE/'native_geometry.h').read_text()+'\n'+marker)
    marker='static uint32_t siqs_sieve_score_envelope_bits(const siqs_ctx_t *ctx) {'
    source = one(source,marker,marker+'''
  if (ctx->params.bits >= 132 && ctx->params.bits <= 192) {
    mpz_t upper;
    mpz_init(upper);
    uint32_t bits = native_sieve_norm(upper, ctx) ? (uint32_t)mpz_sizeinbase(upper,2) : 0;
    mpz_clear(upper);
    return bits;
  }''')
    marker='static int siqs_sieve_score_norm(mpz_ptr upper, const siqs_ctx_t *ctx) {'
    source = one(source,marker,marker+'''
  if (ctx->params.bits >= 132 && ctx->params.bits <= 192)
    return native_sieve_norm(upper,ctx);''')
    source = one(source,'mpz_sgn(ctx->kn) <= 0 || mpz_perfect_square_p(ctx->kn) ||\n      ctx->params.sieve_start',
                 'mpz_sgn(ctx->kn) == 0 || mpz_perfect_square_p(ctx->kn) ||\n      ctx->params.sieve_start')
    return source

def build(a):
    root=a.out.resolve()
    tree=a.src.resolve()
    root.mkdir(exist_ok=True,parents=True)
    rev=subprocess.check_output(['git','-C',tree,'rev-parse','HEAD'],text=True).strip()
    if rev!=PIN: raise ValueError('unexpected mainline msiqs revision')
    subprocess.run(['git','-C',tree,'diff','--quiet',PIN,'--','.'],check=True)
    upstream=(tree/'siqs.c').read_text()
    bridge=(HERE.parent/'parallel_ref.c')
    manifest=json.loads((a.ref/'build.json').read_text())
    cmd0=next(c for c in manifest['commands'] if c[-1].endswith('/msiqs.dylib'))
    if digest(bridge)!=manifest['source_sha256']: raise ValueError('changed reference bridge')
    products={}
    for mode in a.modes:
        number=MODES[mode]
        work=root/mode
        src=work/'src'
        src.mkdir(exist_ok=True,parents=True)
        for path in tree.iterdir():
            if path.is_file() and path.suffix in ('.c','.h'):
                shutil.copyfile(path,src/path.name)
        patch_thread_pool(src)
        native=scientific(upstream) if number else upstream
        if a.debug and number: native=trace_source(native)
        native+='''
int native_choice(const char *hex, int *choice, unsigned *fb, unsigned *refine) {
  mpz_t n;
  siqs_parameters_t params;
  mpz_init(n);
  if (!hex || !choice || !fb || !refine || mpz_set_str(n,hex,16) != 0 ||
      mpz_sgn(n)<=0 || mpz_even_p(n) || mpz_sizeinbase(n,2)<132 || mpz_sizeinbase(n,2)>192) {
    mpz_clear(n);
    return 0;
  }
  uint32_t bits=(uint32_t)mpz_sizeinbase(n,2);
  siqs_select_parameters(&params,n,siqs_initial_policy_band(bits,0));
  *fb=params.fb_size;
  *refine=params.multiplier_refine_divisor;
  *choice=(int)CHOOSER(n,*fb,*refine);
  mpz_clear(n);
  return 1;
}
'''.replace('CHOOSER','native_choose' if number else 'siqs_choose_multiplier')
        (src/'siqs.c').write_text(native)
        cmd=[s.replace(str(tree),str(src)) for s in cmd0]
        cmd[1:1]=['-DNATIVE_MODEL='+str(number),'-Wl,-exported_symbol,_native_choice']
        if a.debug:
            cmd[1:1]=['-DSIQS_DEBUG']
            if number: cmd[1:1]=['-Wl,-exported_symbol,_native_audit']
        dst=work/'retained.dylib'
        cmd[-1]=str(dst)
        subprocess.run(cmd,check=True)
        products[mode]={'sha256':digest(dst),'command':cmd,'siqs.c':digest(src/'siqs.c'),
                        'psiqs_inc.c':digest(src/'psiqs_inc.c')}
        print(mode,dst,flush=True)
    out=root/'native-build.json'
    record=json.loads(out.read_text()) if out.exists() else {'upstream':PIN,'builds':{}}
    record['builds'].update(products)
    record['sources']={p.name:digest(p) for p in (HERE/'native_build.py', HERE/'native_geometry.h',
                        HERE/'native_score.h',HERE/'thread_pool.py',bridge)}
    out.write_text(json.dumps(record,indent=2)+'\n')

def trace_source(source):
    marker='static void siqs_verify_polynomial(const siqs_ctx_t *ctx,'
    source = one(source,marker,(HERE/'native_trace.h').read_text()+'\n'+marker)
    source = one(source, '  mpz_init_set_ui(product, 1);\n  mpz_init(expected_da);',
                 '  native_audit_poly(ctx,poly);\n  mpz_init_set_ui(product, 1);\n  mpz_init(expected_da);')
    marker='    if (ctx->root1[i] >= p ||\n        siqs_debug_polynomial_at_root'
    source = one(source, marker, '    atomic_fetch_add(&native_counts[AUDIT_ROOTS],expect_two ? 2 : 1);\n'+marker)
    marker='siqs_insert_divisor(ctx->result, divisor)) {\n      ctx->factor_found = 1;\n      siqs_verify_partition(ctx->original_n'
    return one(source,marker,marker.replace('      ctx->factor_found', '      native_audit_witness(ctx,lhs,rhs);\n      ctx->factor_found'))

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--src',type=Path,default=Path('/private/tmp/asal-reference104-msiqs'))
    ap.add_argument('--ref',type=Path,default=Path('/private/tmp/parallel-ref-01'))
    ap.add_argument('--out',type=Path,default=Path('/private/tmp/qs-mainline-moment'))
    ap.add_argument('--modes',nargs='+',choices=MODES,default=list(MODES))
    ap.add_argument('--debug',action='store_true')
    build(ap.parse_args())
