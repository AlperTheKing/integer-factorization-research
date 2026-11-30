"""Build fused signed-score TIFA while retaining byte-identical control mounts."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
from signed_native_build import sources
from native_build import digest
from build_variant import compile_objects
from tail_build import one

HERE = Path(__file__).resolve().parent


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('stock','expanded','retained','references','general','balanced','out'):
        parser.add_argument(name,type=Path)
    parser.add_argument('--qa',action='store_true')
    args=parser.parse_args()
    original,modified=sources(args)
    assert hashlib.sha256(original['siqs.c'].encode()).hexdigest()=='8f30a9670ecad1eb18534308769ed7cba9081f78e7d08d5acb4d205b5c266b8d'
    modified['funcs.c']+='\n'+(HERE/'fused_score.h').read_text()
    modified['siqs.c']=one(modified['siqs.c'],(HERE/'signed_native_pick.h').read_text(),(HERE/'fused_pick.h').read_text())
    if args.qa:
        modified['funcs.c']+='\n'+(HERE/'fused_compare.h').read_text()
        modified['siqs.c']+='''
extern int fused_compare(mpz_srcptr,uint32_t,uint32_t*);
__attribute__((visibility("default")))
int fused_check(const char *hex, uint32_t explicit_size, uint32_t *out) {
    mpz_t n;
    if (mpz_init_set_str(n,hex,16)!=0) { mpz_clear(n); return 0; }
    if (mpz_sgn(n)<=0 || mpz_even_p(n)) { mpz_clear(n); return 0; }
    if (!explicit_size) {
        size_t bits=mpz_sizeinbase(n,2);
        tifa_tuning_set_dir(bits>=72 && bits<=104 ? NULL : "");
        siqs_params_t settings;
        set_siqs_params_to_default(n,&settings);
        explicit_size=settings.nprimes_in_base;
    }
    int k=fused_compare(n,explicit_size,out);
    mpz_clear(n);
    return k;
}
'''
    info=json.loads((args.references/'build.json').read_text())
    cmd=next(c for c in info['commands'] if c[-1].endswith('/retained.dylib'))
    arc = args.retained/'libtifa-root-product.a'
    assert digest(arc)==info['input_archives'][1]
    bridge=HERE.parent/'parallel_ref.c'
    assert digest(bridge)==info['source_sha256']
    out=args.out.resolve()
    out.mkdir(parents=True,exist_ok=True)
    balanced_text=one(bridge.read_text(),'.hint=TIFA_FACTOR_RANDOM','.hint=TIFA_FACTOR_BALANCED')
    balanced_bridge=out/'balanced_bridge.c'
    balanced_bridge.write_text(balanced_text)
    objects=compile_objects(args.stock,out/'obj',modified,['-DSIGN_MODE=3'])
    # Sieve construction and polynomial updates must remain identical to double scoring.
    for p in objects:
        if p.name in {'siqs_poly.c.o','siqs_sieve.c.o'}:
            assert digest(p)==digest(args.general/'m3'/p.name)
    report={}
    for policy,ref,source in [('general',args.general,bridge),('balanced',args.balanced,balanced_bridge)]:
        for mode in (0,1,2,3):
            target=out/policy/f'm{mode}'/'retained.dylib'
            target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(ref/f'm{mode}'/'retained.dylib',target)
            assert digest(target)==digest(ref/f'm{mode}'/'retained.dylib')
            report[f'{policy}/m{mode}']=digest(target)
        target=out/policy/'m4'/'retained.dylib'
        target.parent.mkdir(parents=True,exist_ok=True)
        link=cmd.copy()
        pos=next(i for i,v in enumerate(link) if v.endswith('/parallel_ref.c'))
        link[pos:pos+2]=[str(source),*map(str,objects),str(arc.resolve())]
        if args.qa:
            link[1:1]=['-Wl,-exported_symbol,_signed_native_choice','-Wl,-exported_symbol,_fused_check']
        link[-1]=str(target)
        subprocess.run(link,check=True)
        report[f'{policy}/m4']=digest(target)
    report['source_sha256']={name:digest(HERE/name) for name in ('fused_score.h','fused_pick.h','fused_compare.h','fused_build.py')}
    (out/'pins.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
    print(out,report['general/m4'],report['balanced/m4'])

if __name__=='__main__':
    main()
