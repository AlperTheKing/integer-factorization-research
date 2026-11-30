"""Measure peak process memory for the same stable streams, including loaded libraries."""
import argparse
import csv
import os
from pathlib import Path
import subprocess
import tempfile

from history_switch_study import ARMS, SEEDS, WIDTHS, verify
from hybrid_range_study import table, write


def peak(build, grid, arm, rows):
    width = int(rows[0]["bits"])
    env = dict(os.environ, TIFA_TUNING_DIR=str(grid.parent if width == 96 else build/"empty"),
               OMP_NUM_THREADS="1")
    with tempfile.TemporaryFile() as inp, tempfile.TemporaryFile() as out:
        inp.write("".join(r["n_hex"]+"\n" for r in rows).encode())
        inp.seek(0)
        with subprocess.Popen([build/"runner",build,arm,build/"arms.cfg"],stdin=inp,stdout=out,env=env) as p:
            _,status,use=os.wait4(p.pid,0)
            p.returncode=os.waitstatus_to_exitcode(status)
            if p.returncode:
                raise RuntimeError(f"{arm} exited with {p.returncode}")
        out.seek(0)
        answers=verify(arm,rows,out.read().decode())
        assert all(r["fallback"]==0 for r in answers)
    return use.ru_maxrss


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for key in ("build","grid","results"):
        cli.add_argument(key,type=Path)
    a=cli.parse_args()
    inputs=table(a.results/"history_switch-inputs.tsv")
    rows=[]
    for width in WIDTHS:
        for seed in SEEDS:
            for regime in ("balanced","mixed"):
                stream=[r for r in inputs if int(r["bits"])==width and int(r["seed"])==seed and r["regime"]==regime]
                assert len(stream)==48
                for arm in ARMS:
                    rss=peak(a.build,a.grid,arm,stream)
                    rows.append(dict(bits=width,seed=seed,regime=regime,arm=arm,inputs=len(stream),peak_bytes=rss))
    write(a.results/"history_switch-rss.tsv",rows)
