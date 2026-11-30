"""Measure one fresh macOS process per method with wait4. Write verified peaks as TSV."""
import csv
import io
import os
from pathlib import Path
from statistics import mean, median
import sys
import tempfile


def run(binary, panel, method):
    with panel.open('rb') as source, tempfile.TemporaryFile() as output:
        command = [str(binary), '--only', method, '--blocks', '1']
        actions = [(os.POSIX_SPAWN_DUP2, source.fileno(), 0),
                   (os.POSIX_SPAWN_DUP2, output.fileno(), 1)]
        pid = os.posix_spawn(command[0], command, os.environ, file_actions=actions)
        _, status, usage = os.wait4(pid, 0)
        if os.waitstatus_to_exitcode(status) != 0:
            raise RuntimeError(f'{method} exited with status {status}')
        output.seek(0)
        rows = list(csv.DictReader(io.StringIO(output.read().decode()), delimiter='\t'))
    return rows, usage.ru_maxrss


def main(binary, panel):
    if sys.platform != 'darwin':
        raise RuntimeError('this measurement uses Darwin ru_maxrss in bytes')
    with panel.open() as source:
        labels = {(int(r['n']), int(r['j'])): sorted((int(r['p']), int(r['q'])))
                  for r in csv.DictReader(source, delimiter='\t')}
    assert len(labels) == 16
    required = {(pair, rep) for pair in labels for rep in range(1, 9)}
    results = []
    residues = {}
    for method in ('coeff', 'direct', 'compact', 'flint'):
        rows, peak = run(binary.resolve(), panel, method)
        assert len(rows) == len(required) and peak > 0
        seen = set()
        for r in rows:
            n, j = int(r['n']), int(r['j'])
            assert r['method'] == method and r['position'] == '1'
            assert [int(r['factor_lo']), int(r['factor_hi'])] == labels[n, j]
            seen.add(((n, j), int(r['repetition'])))
            if method != 'flint':
                residue = int(r['raw_residue'])
                if method == 'compact' and j == 0 and n % 3:
                    residue = pow(residue, 3, n)
                assert residues.setdefault((n, j), residue) == residue
        assert seen == required
        by_input = {key: [] for key in labels}
        for row in rows:
            by_input[int(row['n']), int(row['j'])].append(row)
        means = [
            mean(median(int(r[field]) for r in group) for group in by_input.values())
            for field in ('wall_ns', 'thread_cpu_ns')
        ]
        results.append((method, len(labels), len(rows), peak, *(f'{m:.3f}' for m in means)))
    writer = csv.writer(sys.stdout, delimiter='\t', lineterminator='\n')
    writer.writerow(('method', 'inputs', 'verified_timed_calls', 'peak_rss_bytes',
                     'mean_per_input_median_wall_ns', 'mean_per_input_median_thread_cpu_ns'))
    writer.writerows(results)


if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit('usage: python3 scalar_memory.py BENCH PANEL.tsv')
    main(Path(sys.argv[1]), Path(sys.argv[2]))
