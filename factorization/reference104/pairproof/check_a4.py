"""Audit the embedded A4 verdict type independently of the factorization driver."""
import argparse
import csv
import ctypes
import gzip
import hashlib
import io
import json
from collections import Counter
from pathlib import Path

from check import Exact, MASK, PSEUDOPRIMES


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ('a4', 'pari', 'flint', 'panel', 'out'):
        cli.add_argument(name, type=lambda s: Path(s).resolve())
    a = cli.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    lib = ctypes.CDLL(str(a.a4))
    lib.a4pair_verdict.argtypes = [ctypes.c_uint64,ctypes.c_uint64]
    lib.a4pair_verdict.restype = ctypes.c_int
    oracle = Exact(a.pari,a.flint)
    data = io.StringIO()
    writer = csv.writer(data, delimiter='\t', lineterminator='\n')
    writer.writerow(('panel','bits','shape','idx','role','n_hex','isprime','a4_verdict'))
    counts = Counter()
    tested = set()
    totals = Counter()

    def audit(panel,bits,shape,idx,role,n,truth):
        if oracle.pari_prime(n) != truth or oracle.flint_prime(n) != truth:
            raise ValueError(('input labels',n,truth))
        status = lib.a4pair_verdict(n >> 64,n & MASK)
        if status not in (0,1,2) or (truth and status == 0) or (not truth and status == 1):
            raise ValueError(('incorrect definite decision',n,truth,status))
        sample_group = panel if panel in ('warm','fixture') else 'timed'
        counts[sample_group,role,truth,status] += 1
        totals[sample_group,status] += 1
        tested.add(n)
        writer.writerow((panel,bits,shape,idx,role,format(n,'x'),truth,status))

    try:
        with a.panel.open() as f:
            rows = list(csv.DictReader(f,delimiter='\t'))
        if len(rows) != 396 or Counter(r['panel'] for r in rows) != {'e':192,'f':192,'warm':12}:
            raise ValueError('unexpected benchmark panel')
        for r in rows:
            p,q,n = (int(r[k],16) for k in ('p_hex','q_hex','n_hex'))
            assert p < q and p*q == n
            for name,v,truth in [('p',p,1),('q',q,1),('n',n,0)]:
                audit(r['panel'],r['bits'],r['shape'],r['idx'],name,v,truth)
        small = [0,1,2,3,4,5,7,9,11,25,49,97,997,1024,65537,1000003]
        wide = [2**64-59,2**64+1,2**89-1,2**107-1,2**127-1,2**128-1,
                (2**61-1)**2,(2**31-1)**3,*PSEUDOPRIMES]
        for i,n in enumerate(dict.fromkeys(small+wide)):
            audit('fixture',n.bit_length(),'-',i,'value',n,oracle.pari_prime(n))
    finally:
        oracle.close()
    archive = a.out/'check-a4-calls.tsv.gz'
    archive.write_bytes(gzip.compress(data.getvalue().encode(),mtime=0))
    def sha(p):
        return hashlib.sha256(p.read_bytes()).hexdigest()
    build = json.loads((a.a4.parent/'a4-build.json').read_text())
    if sha(a.a4) != build['library_sha256']:
        raise ValueError('A4 build pin')
    result = {'distinct_integers':len(tested),'calls':sum(totals.values()),
              'totals':[dict(sample=group,status=status,calls=n)
                        for (group,status),n in sorted(totals.items())],
              'counts':[dict(sample=group,role=role,isprime=truth,status=status,calls=n)
                        for (group,role,truth,status),n in sorted(counts.items())],
              'hashes':{p.name:sha(p) for p in (a.a4,a.panel,archive,Path(__file__))}}
    (a.out/'check-a4-result.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))


if __name__ == '__main__':
    main()
