"""Check both signed halves of the packaged expanded sieve against integer-coordinate painting."""
import argparse
import collections
import csv
import hashlib
import io
import os
from pathlib import Path
import subprocess
import tempfile
from build_variant import compile_objects, link, source_root
from reflect_build import sieve_source
from scan_build import DIGEST
from wide_build import wide_sieve


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('stock','ext','package','gmp','flint','mpfr','out'):
        parser.add_argument(key,type=Path)
    parser.add_argument('panels',type=Path,nargs='+')
    args = parser.parse_args()
    native = source_root(args.stock)/'lib/utils/src/siqs_sieve.c'
    if hashlib.sha256(native.read_bytes()).hexdigest()!=DIGEST:
        raise ValueError('unexpected native source')
    base = wide_sieve(native.read_text())
    if sieve_source(base,False)!=(args.package/'siqs_sieve.c').read_text():
        raise ValueError('package sieve differs from expected composition')
    binary = args.out/'check'
    objects = compile_objects(args.stock,args.out,{'siqs_sieve.c':sieve_source(base,True)})
    driver = args.ext/'driver.c' if args.ext.is_dir() else args.ext
    link(args.stock,binary,driver,objects,args.flint,args.gmp,args.mpfr,
         archive=args.package/'libtifa-fast.a')
    print('panel\tinputs\tpositive_halves\tnegative_halves\texact_bytes\tnative_halves')
    with tempfile.TemporaryDirectory() as empty:
        for panel in args.panels:
            payload = panel.read_text()
            proc = subprocess.run([binary],input=payload,text=True,capture_output=True,check=True,
                                  timeout=90,env=dict(os.environ,TIFA_TUNING_DIR=empty,OMP_NUM_THREADS='1'))
            expected = list(csv.DictReader(io.StringIO(payload),delimiter='\t'))
            actual = csv.DictReader(io.StringIO(proc.stdout),delimiter='\t')
            for x,y in zip(expected,actual,strict=True):
                if any(x[k]!=y[k] for k in x) or y['fallback']!='0':
                    raise ValueError((panel,y))
            counts = collections.Counter()
            exact_bytes = 0
            for line in proc.stderr.splitlines():
                tag,sign,width = line.split()
                if tag=='MATCH':
                    counts['+' if int(sign)>0 else '-'] += 1
                    exact_bytes += int(width)
                elif tag=='NATIVE':
                    counts['native'] += 1
                else:
                    raise ValueError(line)
            if not counts['+'] or not counts['-']:
                raise ValueError('both signed halves must have been exercised')
            print(panel.name,len(expected),counts['+'],counts['-'],exact_bytes,counts['native'],sep='\t')


if __name__=='__main__':
    main()
