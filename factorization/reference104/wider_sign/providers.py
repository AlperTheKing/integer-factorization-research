"""Build native signed SIQS comparison providers with GMP inputs up to 192 bits."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent
FAMILY=HERE.parent/'dyadic_family'
sys.path.insert(0,str(FAMILY))
from signed_native_build import compile_objects, digest, one, sources


def widen(siqs):
    for left,right in (
        ('bits >= 72 && bits <= 128','bits >= 72 && bits <= 192'),
        ('mpz_sizeinbase(context->n,2)<=128', 'mpz_sizeinbase(context->n,2)<=192'),
        ('mpz_sizeinbase(main->n,2)<=128', 'mpz_sizeinbase(main->n,2)<=192'),
    ):
        siqs=one(siqs,left,right)
    return siqs


def build(args, base, arc, qa, modes, manifest):
    out=args.out.resolve()
    work=out/'qa' if qa else out
    opts=SimpleNamespace(stock=args.stock,expanded=args.expanded,retained=args.retained,qa=qa)
    original,modified=sources(opts)
    modified['siqs.c']=widen(modified['siqs.c'])
    raw=HERE.parent/'parallel_ref.c'
    reference=json.loads((args.references/'build.json').read_text())
    assert digest(raw)==reference['source_sha256']
    assert digest(arc)==reference['input_archives'][1]
    assert digest(args.retained/'siqs.c')=='8f30a9670ecad1eb18534308769ed7cba9081f78e7d08d5acb4d205b5c266b8d'
    work.mkdir(parents=True,exist_ok=True)
    balanced=work/'balanced_bridge.c'
    balanced.write_text(one(raw.read_text(),'.hint=TIFA_FACTOR_RANDOM','.hint=TIFA_FACTOR_BALANCED'))
    for mode in modes:
        objects=compile_objects(args.stock,work/'objects'/f'm{mode}',
                                modified if mode or qa else original,[f'-DSIGN_MODE={mode}'])
        if not mode and not qa:
            for obj in objects:
                assert obj.read_bytes()==subprocess.check_output(['ar','p',arc,obj.name])
        for name,bridge in [('general',raw),('balanced',balanced)]:
            dest=work/name/f'm{mode}'
            dest.mkdir(parents=True,exist_ok=True)
            cmd=base.copy()
            pos=next(i for i,c in enumerate(cmd) if c.endswith('/parallel_ref.c'))
            cmd[pos:pos+2]=[str(bridge),*map(str,objects),str(arc)]
            if qa:
                cmd.insert(1,'-Wl,-exported_symbol,_signed_native_choice')
            lib=dest/'retained.dylib'
            cmd[-1]=str(lib)
            subprocess.run(cmd,check=True)
            manifest[str(lib.relative_to(out))]=dict(sha256=digest(lib),command=cmd,
                            objects={p.name:digest(p) for p in objects})
            print(lib, digest(lib), flush=True)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('out',type=Path)
    for name,default in [
        ('stock','/private/tmp/tifa104-release052-study/stock052'),
        ('expanded','/private/tmp/tifa104-expanded-lib'),
        ('retained','/private/tmp/tifa104-root-product-052-power8-v1'),
        ('references','/private/tmp/parallel-ref-01')]:
        ap.add_argument('--'+name,type=Path,default=Path(default))
    args=ap.parse_args()
    reference=json.loads((args.references/'build.json').read_text())
    link=next(x for x in reference['commands'] if x[-1].endswith('/retained.dylib'))
    arc=(args.retained/'libtifa-root-product.a').resolve()
    manifest={}
    # Publish the adaptive lookup quickly for the independent input generator.
    build(args,link,arc,True,(3,2),manifest)
    build(args,link,arc,False,(0,3,1),manifest)
    (args.out/'providers-build.json').write_text(json.dumps(manifest,indent=2)+'\n')


if __name__=='__main__':
    main()
