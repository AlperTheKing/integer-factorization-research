"""Cold-process, single-worker signed SIQS comparison with paired certified inputs."""
import argparse
from collections import defaultdict
import hashlib
import os
from pathlib import Path
import random
from statistics import mean, median
import sys
import tempfile
from time import monotonic_ns

from measure import A4, EMPTY, ENGINE, GRID, HERE, read, save

ARMS = ('balanced0','balanced3','fused_balanced4')
WIDTHS = (80,96,120,128)


def cases():
    result = []
    for panel, subdir in [('original',HERE), ('replication',HERE/'replication')]:
        rows = read(subdir/'signed_inputs.tsv')
        for width in WIDTHS:
            for sign in ('positive','negative'):
                group = 'unconditional' if sign=='positive' else 'negative'
                selected = sorted((r for r in rows if r['group']==group and int(r['bits'])==width
                                   and (int(r['signed_k'])>0)==(sign=='positive')),
                                  key=lambda r:int(r['id']))[:2]
                assert len(selected)==2
                result.extend(dict(r,study=panel,sign=sign) for r in selected)
    assert len(result)==len({r['n_hex'] for r in result})==32
    return result


def run_case(row, arm, provider, idx, repetition, files):
    src,dst,err = files
    for stream in files:
        stream.seek(0)
        stream.truncate()
    src.write((row['n_hex']+'\n').encode())
    src.seek(0)
    env = dict(os.environ, OMP_NUM_THREADS='1', A4PAIR_LIB=str(A4),
               PAIRPROOF_REFERENCES=str(provider),
               TIFA_TUNING_DIR=str(GRID if int(row['bits'])<=104 else EMPTY))
    actions = [(os.POSIX_SPAWN_DUP2,s.fileno(),i) for i,s in enumerate(files)]
    cmd = [str(ENGINE),'retained1']
    start = monotonic_ns()
    pid = os.posix_spawn(cmd[0],cmd,env,file_actions=actions)
    child,status,usage = os.wait4(pid,0)
    process_ns = monotonic_ns()-start
    assert child==pid
    dst.seek(0)
    err.seek(0)
    if os.waitstatus_to_exitcode(status):
        raise RuntimeError((arm,row['n_hex'],err.read().decode()))
    fields = dst.read().decode().split()
    mode,n,p,q,req,cpu,source,hit = fields
    assert (mode,n,p,q,source,hit)==('retained1',row['n_hex'],row['p_hex'],row['q_hex'],'retained1','0')
    assert int(p,16)*int(q,16)==int(n,16) and int(req)<process_ns
    return dict(panel=row['study'],seed=row['seed'],bits=row['bits'],sign=row['sign'],
                case_id=row['id'],signed_k=row['signed_k'],n_hex=n,p_hex=p,q_hex=q,
                arm=arm,round=repetition,order=idx,
                process_wall_ns=process_ns,request_wall_ns=req,request_cpu_ns=cpu,
                process_cpu_ns=round(1e9*(usage.ru_utime+usage.ru_stime)),
                peak_rss_bytes=usage.ru_maxrss*(1 if sys.platform=='darwin' else 1024))


def summary(records):
    grouped = defaultdict(list)
    for row in records:
        for panel in (row['panel'],'both'):
            for sign in (row['sign'],'combined'):
                grouped[panel,sign,row['n_hex'],row['arm']].append(row)
    fields = ('process_wall_ns','request_wall_ns','peak_rss_bytes')
    rows = []
    for panel in ('original','replication','both'):
        for sign in ('positive','negative','combined'):
            ns = sorted({key[2] for key in grouped if key[:2]==(panel,sign)})
            for arm in ARMS:
                stats = dict(panel=panel,sign=sign,cases=len(ns),arm=arm,repeats=5)
                for field in fields:
                    def case_values(a):
                        return [median(int(r[field]) for r in grouped[panel,sign,n,a]) for n in ns]
                    cur,base = case_values(arm),case_values(ARMS[0])
                    stats['mean_case_median_'+field] = f'{mean(cur):.2f}'
                    stats['rel_'+field] = f'{sum(cur)/sum(base):.4f}'
                rows.append(stats)
    return rows


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--regular',type=Path,default=Path('/private/tmp/qs-native-signedbalanced01'))
    ap.add_argument('--fused',type=Path,default=Path('/private/tmp/qs-native-fused01/balanced'))
    ap.add_argument('--output',type=Path,default=HERE)
    ap.add_argument('--list',action='store_true',help='list fixed cases, without launching any workers')
    args=ap.parse_args()
    sample=cases()
    if args.list:
        for r in sample:
            print(r['study'],r['bits'],r['sign'],r['id'],r['n_hex'])
        return
    providers=dict(zip(ARMS,[args.regular/'m0',args.regular/'m3',args.fused/'m4'],strict=True))
    records=[]
    with tempfile.TemporaryFile() as src, tempfile.TemporaryFile() as dst, tempfile.TemporaryFile() as err:
        for rep in range(5):
            order=sample.copy()
            random.Random(f'signed-cold/1172141/{rep}').shuffle(order)
            for case, row in enumerate(order):
                slot=(case+rep)%3
                seq=ARMS if (case//3+rep)%2==0 else ARMS[::-1]
                for i,arm in enumerate(seq[slot:]+seq[:slot]):
                    records.append(run_case(row,arm,providers[arm],i,rep,(src,dst,err)))
    assert len(records)==480
    compressed=args.output/'cold-numerics.tsv.gz'
    save(compressed,list(records[0]),records)
    rows=summary(records)
    save(args.output/'cold.tsv',list(rows[0]),rows)
    def digest(p):
        return hashlib.sha256(p.read_bytes()).hexdigest()
    for path in [A4, ENGINE, *(d/'retained.dylib' for d in providers.values()),compressed]:
        print(digest(path),path)


if __name__=='__main__':
    main()
