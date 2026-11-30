"""Read the peak resident set from each benchmark child with POSIX wait4."""
import argparse
import csv
import io
import json
import os
from pathlib import Path
import sys
import tempfile
from matched_new_study import ARMS, GRID_SHA, bench


def sample(binary, panel, payload, env):
    with tempfile.TemporaryFile() as inp, tempfile.TemporaryFile() as out:
        inp.write(payload)
        inp.seek(0)
        files = [(os.POSIX_SPAWN_DUP2, inp.fileno(), 0), (os.POSIX_SPAWN_DUP2, out.fileno(), 1)]
        pid = os.posix_spawn(str(binary), [str(binary)], env, file_actions=files)
        _, status, usage = os.wait4(pid, 0)
        assert os.waitstatus_to_exitcode(status) == 0
        out.seek(0)
        got = list(csv.DictReader(io.StringIO(out.read().decode()),delimiter='\t'))
        assert len(got) == len(panel)
        for r,s in zip(got,panel,strict=True):
            assert all(r[k] == s[k] for k in bench.FIELDS)
        units = 1 if sys.platform == 'darwin' else 1024
        return usage.ru_maxrss * units, sum(int(r['fallback']) for r in got)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('baseline','new','embedded','grid','out'):
        parser.add_argument(key, type=lambda s: Path(s).resolve())
    a = parser.parse_args()
    assert bench.sha(a.grid) == GRID_SHA
    prog = {'stock':a.baseline/'stock-default','combined':a.baseline/'combined-default',
            'mainline':a.new/'mainline','embedded':a.embedded,'ruler':a.new/'ruler'}
    assert {k:bench.sha(f) for k,f in prog.items()} == json.loads((a.out/'matched_new-freeze.json').read_text())['programs']
    panel = bench.read_panel(a.out/'matched_new-inputs.tsv')
    data = (a.out/'matched_new-inputs.tsv').read_bytes()
    env = dict(os.environ, TIFA_TUNING_DIR=str(a.grid.parent), RAYON_NUM_THREADS='1',
               SIQS_QUIET='1', OMP_NUM_THREADS='1')
    assert not any(k.startswith('SIQS_') and k != 'SIQS_QUIET' for k in env)
    obs = []
    for rep in range(4):
        for k in ARMS if rep%2 == 0 else ARMS[::-1]:
            rss,fb = sample(prog[k],panel,data,env)
            obs.append((k,rep,rss,fb))
    bench.write_table(a.out/'matched_new-rss.tsv', 'engine replicate peak_rss_bytes fallbacks', obs)


if __name__ == '__main__':
    main()
