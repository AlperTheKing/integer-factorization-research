"""Measure peak process RSS of the same four msiqs-study binaries on each width group."""
import argparse
import csv
import json
import os
from pathlib import Path
import sys
import tempfile
from bench import sha, write_table
from ext_study import payload
from joint_holdout import ARCHIVED_PANEL, GROUPS
from memory import run
from msiqs_study import ARMS

HERE=Path(__file__).resolve().parent


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in (*ARMS,'grid','output'):
        p.add_argument(name,type=Path)
    a=p.parse_args()
    if sys.platform!='darwin' and not sys.platform.startswith('linux'):
        p.error('requires Darwin or Linux wait4 resource accounting')
    pins=json.loads((HERE/'msiqs-freeze.json').read_text())
    programs={k:getattr(a,k).resolve() for k in ARMS}
    if (pins['programs']!={k:sha(v) for k,v in programs.items()} or
        a.grid.name!='siqs.tuning' or sha(a.grid)!=pins['grid_sha256'] or
        sha(ARCHIVED_PANEL)!=pins['panel_sha256']):
        p.error('executables, panel or tuning file differ from the four-arm study')
    with ARCHIVED_PANEL.open() as f:
        panel=list(csv.DictReader(f,delimiter='\t'))
    results=[]
    with tempfile.TemporaryDirectory() as empty:
        for group,widths in GROUPS.items():
            rows=[r for r in panel if int(r['bits']) in widths]
            for rep in range(4):
                sequence=rows[rep*7:]+rows[:rep*7]
                data=payload(sequence).encode('ascii')
                for slot,k in enumerate(ARMS[rep:]+ARMS[:rep]):
                    table=k in ('joint','stock') and group.startswith('grid')
                    os.environ['TIFA_TUNING_DIR']=str(a.grid.resolve().parent) if table else empty
                    rss=run(programs[k],data,sequence)
                    results.append((group,rep,slot,k,len(sequence),0,rss))
    write_table(a.output,'group round slot arm verified fallbacks peak_rss_bytes',results)


if __name__=='__main__':
    main()
