"""Validate complete outputs and record instrumented fill/scan workload per input."""
import csv
import io
from pathlib import Path
import subprocess
import sys


def main(args):
    stock,crop,panel=map(Path,args)
    payload=panel.read_text();expected=list(csv.DictReader(io.StringIO(payload),delimiter='\t'))
    assert len(expected)==132
    writer=csv.writer(sys.stdout,delimiter='\t',lineterminator='\n')
    writer.writerow('engine seed id bits n_hex fills marked cropped_fills scanned candidates midchunk_resumes'.split())
    for engine,exe in [('merged',stock),('crop',crop)]:
        r=subprocess.run([exe.resolve()],input=payload,text=True,capture_output=True,check=True)
        answers=list(csv.DictReader(io.StringIO(r.stdout),delimiter='\t'))
        stats=[line.split('\t') for line in r.stderr.splitlines()]
        assert len(answers)==len(expected)==len(stats)
        for row,out,metric in zip(expected,answers,stats):
            assert all(row[k]==out[k] for k in ('n_hex','p_hex','q_hex')) and out['fallback']=='0'
            assert metric[0]==row['n_hex'] and len(metric)==7
            writer.writerow([engine,*(row[k] for k in ('seed','id','bits','n_hex')),*metric[1:]])


if __name__=='__main__': main(sys.argv[1:])
