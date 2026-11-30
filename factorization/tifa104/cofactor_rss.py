"""Compare process high-water memory on the same inputs, with the basis given its winning prefix."""
import argparse
import csv
import io
import os
from pathlib import Path
import sys
import tempfile
from cofactor_study import HERE, read_trace
from bench import sha


def run(exe, payload, grid_dir):
    with tempfile.TemporaryFile() as src, tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        src.write(payload)
        src.seek(0)
        files=[(os.POSIX_SPAWN_DUP2,file.fileno(),fd) for fd,file in enumerate((src,out,err))]
        pid=os.posix_spawn(str(exe.resolve()),[str(exe)],dict(os.environ,TIFA_TUNING_DIR=str(grid_dir),
                          OMP_NUM_THREADS='1'),file_actions=files)
        _,status,stats=os.wait4(pid,0)
        if os.waitstatus_to_exitcode(status):
            err.seek(0)
            raise ValueError(err.read()[:500])
        out.seek(0)
        return out.read(),stats.ru_maxrss*(1 if sys.platform=='darwin' else 1024)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('trace','basis','service','grid','output'):
        p.add_argument(key,type=Path)
    a=p.parse_args()
    if a.grid.name!='siqs.tuning' or sha(a.grid)!=sha(HERE/'tune-grid.tuning'):
        raise ValueError('incorrect grid')
    if sys.platform!='darwin' and not sys.platform.startswith('linux'):
        raise ValueError('requires macOS or Linux wait4')
    cases=read_trace(a.trace)
    with (HERE/'cofactor-prefix.tsv').open() as f:
        end={int(r['n_hex'],16):int(r['exact_first']) for r in csv.DictReader(f,delimiter='\t')}
    with (HERE/'joint_holdout-inputs.tsv').open() as f:
        manifest={int(r['n_hex'],16):r for r in csv.DictReader(f,delimiter='\t')}
    with a.output.open('x') as f, tempfile.TemporaryDirectory() as empty:
        w=csv.writer(f,delimiter='\t',lineterminator='\n')
        w.writerow(['bits','round','engine','inputs','peak_rss_bytes'])
        for low in (True,False):
            group=[c for c in cases if (c.n.bit_length()<=104)==low]
            labels=[manifest[c.n] for c in group]
            full=io.StringIO()
            rows=csv.DictWriter(full,fieldnames=list(labels[0]),delimiter='\t')
            rows.writeheader()
            rows.writerows(labels)
            residuals=''.join(str(i)+' '+' '.join(f'{r.rough:x}' for r in c.rows[:end[c.n]])+'\n' for i,c in enumerate(group))
            expected=None
            table=a.grid.resolve().parent if low else empty
            for rep in range(4):
                for engine in (('basis','joint') if rep%2==0 else ('joint','basis')):
                    if engine=='basis':
                        out,rss=run(a.basis,residuals.encode(),table)
                        if expected is None:
                            expected=out
                        if not out or out!=expected:
                            raise ValueError('inconsistent labels')
                    else:
                        out,rss=run(a.service,full.getvalue().encode(),table)
                        for x,y in zip(labels,csv.DictReader(io.StringIO(out.decode()),delimiter='\t'),strict=True):
                            assert all(x[k]==y[k] for k in x) and y['fallback']=='0'
                    w.writerow(['72-104' if low else '112-128',rep,engine,len(group),rss])


if __name__=='__main__':
    main()
