"""Instrument stock TIFA before dense Gaussian elimination and count prefix nullities."""
import argparse
import csv
import hashlib
import io
from pathlib import Path
import subprocess

from build_variant import compile_objects, link

HERE = Path(__file__).resolve().parent
HASH = '5c47926b8c410e68c57c59d232f3890309482c02610d1e0d200a6a2d58413f35'
DUMP = '''        {
            const binary_matrix_t *m = context->matrix;
            char *rowbits = malloc((size_t)m->ncols + 1);
            if (!rowbits) abort();
            gmp_fprintf(stderr, "RANK %Zx %u %u\\n", context->n, m->nrows, m->ncols);
            rowbits[m->ncols] = '\\n';
            for (uint32_t i = 0; i < m->nrows; i++) {
                for (uint32_t j = 0; j < m->ncols; j++)
                    rowbits[j] = '0' + get_matrix_bit(i, j, m);
                if (fwrite(rowbits, m->ncols+1, 1, stderr) != 1) abort();
            }
            free(rowbits);
        }
'''


def nullities(rows, low=False):
    basis = {}
    trace = []
    for i, value in enumerate(rows, 1):
        while value:
            pivot = (value & -value if low else value).bit_length() - 1
            if pivot not in basis:
                basis[pivot] = value
                break
            value ^= basis[pivot]
        trace.append(i - len(basis))
    return trace


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for k in ['stock', 'out', 'gmp', 'flint', 'mpfr', 'manifest']:
        p.add_argument(k, type=Path)
    a = p.parse_args()
    path = a.stock/'tifa_factor-0.5.1/lib/algo/src/siqs.c'
    assert hashlib.sha256(path.read_bytes()).hexdigest() == HASH
    old = path.read_text()
    anchor = '        relations = find_dependencies(context->matrix, params->linalg_method);'
    assert old.count(anchor) == 1
    a.out.mkdir(parents=True, exist_ok=False)
    objects = compile_objects(a.stock,a.out,{'siqs.c':old.replace(anchor,DUMP+anchor)})
    service = a.out/'rank-service'
    link(a.stock,service,HERE.parent/'hasse104/tifa_driver.c',objects,a.flint,a.gmp,a.mpfr)
    payload = a.manifest.read_text()
    panel = list(csv.DictReader(io.StringIO(payload), delimiter='\t'))
    assert len(panel) == len({r['n_hex'] for r in panel}) == 132
    run = subprocess.run([str(service.resolve())], input=payload, capture_output=True, text=True, check=True)
    validation = list(csv.DictReader(io.StringIO(run.stdout), delimiter='\t'))
    assert len(validation) == len(panel)
    for actual, expected in zip(validation, panel):
        assert all(actual[k] == expected[k] for k in ('n_hex','p_hex','q_hex'))
        assert actual['fallback'] == '0'
    (a.out/'pre-gauss.txt').write_text(run.stderr)
    matrices = {}
    src = iter(run.stderr.splitlines())
    for header in src:
        tag, n, nr, nc = header.split()
        assert tag == 'RANK'
        rows = []
        for _ in range(int(nr)):
            line = next(src)
            assert len(line) == int(nc) and not set(line)-{'0','1'}
            rows.append(int(line,2))
        trace = nullities(rows)
        assert trace == nullities(rows,low=True)
        first = [trace.index(target)+1 if trace[-1] >= target else '-' for target in (1,4,8)]
        matrices.setdefault(n,[]).append([nr,nc,trace[-1],*first])
    print('seed\tid\tbits\tn_hex\tsolve\trows\tcolumns\tnullity\tfirst1\tfirst4\tfirst8')
    for row in panel:
        for i,record in enumerate(matrices.get(row['n_hex'], [[0,0,0,'-','-','-']]),1):
            print(*(row[k] for k in ('seed','id','bits','n_hex')),i if row['n_hex'] in matrices else 0,*record,sep='\t')
    assert matrices.keys() <= {r['n_hex'] for r in panel}


if __name__=='__main__':
    main()
