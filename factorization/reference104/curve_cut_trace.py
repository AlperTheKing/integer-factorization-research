"""Enumerate first prefix hits without timing or supplying either prime."""
import argparse
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from curve_cut_build import HERE, compile_objects
from hybrid_shape_study import read, write


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('release', 'gmp', 'inputs', 'output'):
        parser.add_argument(key, type=lambda s: Path(s).resolve())
    a = parser.parse_args()
    records = [r for r in read(a.inputs) if r.get('panel') != 'warm']
    assert len(records) == len({r['n_hex'] for r in records}) and len(records) in (192, 512)
    ndata = ''.join(r['n_hex'] + '\n' for r in records)
    src = a.release / 'tifa_factor-0.5.2/lib/utils/src/ecm_schedule.c'
    with TemporaryDirectory(prefix='curve-cut-trace-') as tmp:
        work = Path(tmp)
        obj, = compile_objects(a.release, work, {src.name: src.read_text() + '\n' + (HERE / 'curve_cut_trace.c').read_text()})
        exe = work / 'trace'
        subprocess.run(['clang', obj, a.release / 'build/lib/libtifa.a', '-L' + str(a.gmp / 'lib'),
                        '-lgmp', '-lpthread', '-lm', '-o', exe], check=True)
        lines = subprocess.run([exe], input=ndata, capture_output=True, text=True, check=True).stdout.splitlines()
    short = {96:3, 112:5, 128:9}
    general = {96:4, 112:7, 128:11}
    longer = {96:5, 112:9, 128:14}
    maximal = {96:7, 112:11, 128:18}
    rows = []
    for r, line in zip(records, lines, strict=True):
        n, c, f, value = line.split()
        width = int(r['bits'])
        count = int(c)
        hit = f == '1'
        assert n == r['n_hex'] and 0 <= count <= maximal[width]
        if hit:
            assert value in (r['p_hex'], r['q_hex'])
        else:
            assert f == '0' and value == '0' and count == maximal[width]
        rows.append(dict(panel=r.get('panel', r['seed']), bits=width, shape=r['shape'], n_hex=n, first_hit=(count if hit else '-'),
                         factor_hex=value, short_hit=int(hit and count <= short[width]),
                         general_hit=int(hit and count <= general[width]),
                         long_hit=int(hit and count <= longer[width])))
    write(a.output, rows[0].keys(), rows)


if __name__ == '__main__':
    main()
