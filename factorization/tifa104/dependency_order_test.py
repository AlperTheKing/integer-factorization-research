"""Run native dense/sparse mathematical fixtures on a test-only copy of the built extractor."""
import argparse
import subprocess
import tempfile
from pathlib import Path
from build_variant import compile_objects, link

HERE=Path(__file__).resolve().parent


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for key in ('stock','candidate','flint','gmp','mpfr'):
        ap.add_argument(key,type=Path)
    args=ap.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        source=(args.candidate/'lindep.c').read_text()+'\n'+(HERE/'dependency_order_test.c').read_text()
        obj,=compile_objects(args.stock,root,{'lindep.c':source})
        main_c=root/'main.c'
        main_c.write_text('int dependency_order_test(void);\nint main(void){ return dependency_order_test(); }\n')
        link(args.stock,root/'test',main_c,[obj],args.flint,args.gmp,args.mpfr,
             archive=args.candidate/'libtifa-dependency-order.a')
        subprocess.run([root/'test'],check=True)
        print('all eight small native selector fixture checks passed')


if __name__=='__main__':
    main()
