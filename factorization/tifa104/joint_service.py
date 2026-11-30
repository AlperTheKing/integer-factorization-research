"""Link the common extended-width balanced benchmark driver against one archive."""
import argparse
from pathlib import Path
from build_variant import link


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('stock','ext','archive','gmp','flint','mpfr','output'):
        parser.add_argument(key,type=Path)
    p = parser.parse_args()
    if p.output.exists():
        parser.error('output path already exists')
    link(p.stock,p.output,p.ext/'driver.c',[],p.flint,p.gmp,p.mpfr,archive=p.archive.resolve(strict=True))
