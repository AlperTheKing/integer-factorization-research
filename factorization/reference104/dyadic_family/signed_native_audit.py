"""Check complete native splits, signed polynomial identities and physical sieve roots."""
import argparse
import csv
import ctypes
import os
from pathlib import Path
import subprocess


def read(path):
    with path.open() as stream:
        return list(csv.DictReader(stream, delimiter='\t'))


def selector(directory, mode):
    choose = ctypes.CDLL(str((directory/f'm{mode}'/'retained.dylib').resolve())).signed_native_choice
    choose.argtypes = [ctypes.c_char_p]
    choose.restype = ctypes.c_int
    return choose


def audit(args, row, policy, provider, mode, workers, k):
    hn = row['n_hex']
    n = int(hn, 16)
    tag = f'retained{workers}'
    env = dict(os.environ, PAIRPROOF_REFERENCES=str((provider/f'm{mode}').resolve()),
               SIGNED_NATIVE_TRACE='1', OMP_NUM_THREADS='1', A4PAIR_LIB=str(args.a4.resolve()),
               TIFA_TUNING_DIR=str((args.grid if int(row['bits'])<=104 else args.empty).resolve()))
    result = subprocess.run([args.runner.resolve(),tag], input=hn+'\n', text=True,
                            capture_output=True, env=env, check=True, timeout=35)
    arm, output, p, q, wall, cpu, engine, fallback = result.stdout.split()
    assert (arm, output, p, q, engine, fallback) == (tag,hn,row['p_hex'],row['q_hex'],tag,'0')
    assert int(p,16)*int(q,16) == n
    polys = roots = 0
    for line in result.stderr.splitlines():
        prefix, discr, ahex, bhex, nroots = line.split()
        d, a, b = (int(item,16) for item in (discr,ahex,bhex))
        assert prefix=='P' and d==k*n and a>0 and a%2 and (b*b-d)%a==0, (row,k,line)
        assert d % 8 != 1 or b % 2
        c = (b*b-d)//a
        for x in (-257,0,509):
            f = a*x*x + 2*b*x + c
            assert (a*x+b)**2-a*f == d and (d>0 or f>0)
        assert int(nroots)>0
        polys += 1
        roots += int(nroots)
    return [row.get('group','train'),row['bits'],row['shape'],hn,policy,mode,workers,k,p,q,polys,roots]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('panel','runner','general','balanced','a4','grid','empty','output'):
        parser.add_argument(name, type=Path)
    parser.add_argument('--confirmation', action='store_true',
                        help='audit both dispatch policies and every adaptive choice on the signed panel')
    args = parser.parse_args()
    os.environ['TIFA_TUNING_DIR'] = str(args.grid.resolve())
    modes = (3,) if args.confirmation else (0,1,2,3)
    pick = {mode:selector(args.general, mode) for mode in modes}
    rows = read(args.panel)
    if not args.confirmation:
        cells = {}
        for row in rows:
            if row['panel'] == 'train':
                cells.setdefault((row['bits'],row['shape']),row)
        assert len(cells)==12
        rows = list(cells.values())
    with args.output.open('w') as stream:
        out = csv.writer(stream, delimiter='\t', lineterminator='\n')
        out.writerow('group bits shape n_hex policy mode workers k p_hex q_hex checked_polys checked_roots'.split())
        for row in rows:
            for mode in modes:
                k = pick[mode](row['n_hex'].encode())
                assert k and (mode==3 or (k<0)==(mode==2))
                if args.confirmation:
                    assert int(row['signed_k'])==k
                for policy,provider in [('general',args.general),('balanced',args.balanced)]:
                    for workers in (1,2):
                        out.writerow(audit(args,row,policy,provider,mode,workers,k))


if __name__ == '__main__':
    main()
