"""Link a verified input driver against one TIFA archive."""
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
    driver = p.ext/'driver.c' if p.ext.is_dir() else p.ext
    link(p.stock,p.output,driver,[],p.flint,p.gmp,p.mpfr,archive=p.archive.resolve(strict=True))
