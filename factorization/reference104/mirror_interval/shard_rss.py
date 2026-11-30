"""Measure one elimination method in each child and check its outputs against the ledger."""
import csv
import os
from pathlib import Path
import sys
import tempfile


def main(binary, frames, ledger):
    with open(ledger) as f:
        expected = {r['n_hex']: (r['nullity'], r['first'] if 'first' in r else r['first_position'])
                    for r in csv.DictReader(f, delimiter='\t') if r['policy'] in ('global','global_131071')}
    modes = ('global','local1','local2','global_peel','local1_peel','local2_peel')
    binary = str(Path(binary).resolve())
    print('round\tmethod\tcases\tpeak_rss_bytes')
    for rotation in range(6):
        for engine in modes[rotation:]+modes[:rotation]:
            with open(frames, 'rb') as src, tempfile.TemporaryFile() as out:
                actions = [(os.POSIX_SPAWN_DUP2, src.fileno(), 0), (os.POSIX_SPAWN_DUP2, out.fileno(), 1)]
                pid = os.posix_spawn(binary, [binary,'--only',engine], os.environ, file_actions=actions)
                _, status, usage = os.wait4(pid, 0)
                assert os.waitstatus_to_exitcode(status) == 0
                out.seek(0)
                rows = [r.decode().split() for r in out]
                assert len(rows) == len(expected) and {n:(v,p) for n,v,p in rows} == expected
                rss = usage.ru_maxrss * (1 if sys.platform == 'darwin' else 1024)
                print(rotation+1,engine,len(rows),rss,sep='\t')


if __name__ == '__main__':
    main(*sys.argv[1:])
