"""Build a single-worker diagnostic of the exact pinned signed native two-LP release."""
import argparse, hashlib, json, shutil, subprocess
from pathlib import Path

HERE=Path(__file__).resolve().parent
SOURCE=Path('/private/tmp/qs-twolp/two')
OUT=Path('/private/tmp/qs-twolp-capture')


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def sub(s,a,b):
    if s.count(a)!=1:raise ValueError(('unexpected native source',a,s.count(a)))
    return s.replace(a,b)


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--release',type=Path,default=SOURCE);ap.add_argument('--out',type=Path,default=OUT)
    args=ap.parse_args();args.out.mkdir(exist_ok=True,parents=True);src=args.release/'native_main.c';s=src.read_text()
    s=sub(s,'typedef struct siqs_ctx_t {','''typedef struct siqs_ctx_t {
  FILE *capture_file;
  uint64_t capture_poly, capture_seq;''')
    mark='static void siqs_evaluate_candidate('
    s=sub(s,mark,(HERE/'capture_native.h').read_text()+'\n'+mark)
    s=sub(s,'} else if (siqs_resolve_cofactor(ctx, rest, &lp1, &lp2)) {',
          '} else if (capture_resolve(ctx,rest,&lp1,&lp2,x,y,factors,count)) {')
    s=sub(s,'  if (mpz_sgn(q) == 0) {\n    mpz_gcd(rest, y, ctx->n);',
          '  if (mpz_sgn(q) == 0) {\n    capture_row(ctx,x,y,NULL,NULL,0,-1,0,0);\n    mpz_gcd(rest, y, ctx->n);')
    s=sub(s,'static void siqs_sieve_polynomial(siqs_ctx_t *ctx, siqs_poly_t *poly) {',
          'static void siqs_sieve_polynomial(siqs_ctx_t *ctx, siqs_poly_t *poly) {\n  capture_poly_start(ctx,poly);')
    pat='''  if (!siqs_hashset_insert(&ctx->relation_hashes, fingerprint)) {
    siqs_raw_relation_free(ctx, r);'''
    s=sub(s,pat,'''  if (!siqs_hashset_insert(&ctx->relation_hashes, fingerprint)) {
    if (ctx->capture_file) fprintf(ctx->capture_file,"K %llu 0\\n",(unsigned long long)ctx->capture_seq);
    siqs_raw_relation_free(ctx, r);''')
    s=sub(s,'  if (ctx->journal != NULL)\n    siqs_journal_relation(ctx, r);',
          '''  if (ctx->capture_file) fprintf(ctx->capture_file,"K %llu 1\\n",(unsigned long long)ctx->capture_seq);
  if (ctx->journal != NULL)
    siqs_journal_relation(ctx, r);''')
    pat='static void siqs_ctx_clear(siqs_ctx_t *ctx) {'
    s=sub(s,pat,pat+'''
  if (ctx->capture_file) {
    fprintf(ctx->capture_file,"Z %llu %llu %llu %llu %llu\\n",(unsigned long long)ctx->capture_poly,
            (unsigned long long)ctx->capture_seq,(unsigned long long)ctx->accepted_smooth,
            (unsigned long long)ctx->accepted_one_lp,(unsigned long long)ctx->accepted_two_lp);
    if (fclose(ctx->capture_file)) abort();
    ctx->capture_file=NULL;
  }''')
    copied=args.out/'capture.c';copied.write_text(s)
    root=Path('/private/tmp/qs-mainline-rust');basepin=json.loads((root/'rust-build.json').read_text());c=basepin['commands'][1].copy()
    assert sha(args.release/'librust_quarter.dylib')==basepin['hashes'][str(root/'quarter/librust_quarter.dylib')]
    c[c.index(str(root/'rust_quarter_sieve.c'))]=str(copied)
    lib=args.out/'retained.dylib';c[-1]=str(lib)
    shutil.copyfile(args.release/'librust_quarter.dylib',args.out/'librust_quarter.dylib');subprocess.run(c,check=True)
    pins={'files':{str(p):sha(p) for p in [src,args.release/'retained.dylib',args.out/'librust_quarter.dylib',copied,lib,
            HERE/'capture_native.h',Path(__file__)]},'command':c}
    (args.out/'capture-build.json').write_text(json.dumps(pins,indent=2)+'\n');print('Mounted',lib,sha(lib))

if __name__=='__main__':main()
