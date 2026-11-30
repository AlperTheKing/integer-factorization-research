"""Measure one A4-verified request per new process on 18 fixed confirmation cases."""
import argparse
from collections import defaultdict
import csv
from hashlib import sha256
import json
import os
from pathlib import Path
import random
import signal
from statistics import mean, median
import sys
import tempfile
import time

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from wider_sign.study import A4, EMPTY, read, save, sha

ARMS=('trained','full','none','general_tifa')
WIDTHS=(144,168,192)
GROUPS=('balanced','third','quarter')
SEEDS=(1264007,1264031)
IDLE_SECONDS=0.05


def panel():
    all_rows=read(HERE/'level_confirmation_inputs.tsv')
    selected=[r for r in all_rows if r['group'] in GROUPS and int(r['index'])==0]
    expected={(s,w,g) for s in SEEDS for w in WIDTHS for g in GROUPS}
    assert {(int(r['seed']),int(r['bits']),r['group']) for r in selected}==expected
    assert len(selected)==len({r['n_hex'] for r in selected})==18
    return selected


def plan(cases):
    sequence=[]
    for rep in range(3):
        ordered=cases.copy()
        random.Random(f'wide-prefix-process-cold/{rep}').shuffle(ordered)
        for i,r in enumerate(ordered):
            caps=(1,2) if (i+rep)%2==0 else (2,1)
            for cap in caps:
                offset=(i+rep+2*(cap-1))%4
                names=ARMS if (i//4+rep)%2==0 else ARMS[::-1]
                for pos,arm in enumerate(names[offset:]+names[:offset]):
                    sequence.append((rep,pos,r,cap,arm))
    assert len(sequence)==432
    return sequence


def run_case(seq,rep,pos,row,cap,arm,cfg,env,files):
    for stream in files:
        stream.seek(0);stream.truncate()
    src,dst,err=files
    src.write((row['n_hex']+'\n').encode());src.seek(0)
    actions=[(os.POSIX_SPAWN_DUP2,f.fileno(),i) for i,f in enumerate(files)]
    runner=cfg['runner'];mode='retained'+str(cap)
    command=[runner,mode]
    call_env={**env,'PAIRPROOF_REFERENCES':cfg['arms'][arm]}
    time.sleep(IDLE_SECONDS)
    signal.alarm(60)
    pid=None
    try:
        start=time.perf_counter_ns()
        pid=os.posix_spawn(runner,command,call_env,file_actions=actions)
        got,status,usage=os.wait4(pid,0)
        elapsed=time.perf_counter_ns()-start
    except TimeoutError:
        if pid is not None:
            os.kill(pid,signal.SIGKILL);os.wait4(pid,0)
        raise RuntimeError(('cold child timed out',seq,row['n_hex'],arm))
    finally:
        signal.alarm(0)
    assert got==pid
    dst.seek(0);err.seek(0)
    lines=dst.read().decode().splitlines();detail=err.read().decode(errors='replace')
    if os.waitstatus_to_exitcode(status) or len(lines)!=1:
        raise RuntimeError((seq,arm,row['n_hex'],status,lines,detail))
    who,n,p,q,wall,cpu,ps,qs=lines[0].split()
    assert (who,n,p,q)==(mode,row['n_hex'],row['p_hex'],row['q_hex'])
    assert 1<int(p,16)<int(q,16) and int(p,16)*int(q,16)==int(n,16) and {ps,qs}<={'1','2'}
    assert 0<int(wall)<elapsed and int(cpu)>0 and usage.ru_maxrss>0
    return dict(sequence=seq,repeat=rep,order=pos,bits=row['bits'],workers=cap,arm=arm,seed=row['seed'],
                group=row['group'],index=row['index'],n_hex=n,p_hex=p,q_hex=q,p_status=ps,q_status=qs,
                process_wall_ns=elapsed,process_cpu_ns=round(1e9*(usage.ru_utime+usage.ru_stime)),
                request_wall_ns=int(wall),request_cpu_ns=int(cpu),
                peak_rss_bytes=usage.ru_maxrss*(1 if sys.platform=='darwin' else 1024))


def summarize(rows):
    cells=defaultdict(list)
    for r in rows:
        assert int(r['p_hex'],16)*int(r['q_hex'],16)==int(r['n_hex'],16) and {r['p_status'],r['q_status']}<={'1','2'}
        cells[int(r['bits']),r['group'],int(r['workers']),r['arm'],r['n_hex']].append(r)
    assert len(rows)==432 and len(cells)==144
    assert all(sorted(int(r['repeat']) for r in records)==[0,1,2] for records in cells.values())
    records=[]
    for bits in ['all',*WIDTHS]:
        for group in ['all',*GROUPS]:
            for cap in (1,2):
                for arm in ARMS:
                    selected=[v for (b,g,c,a,n),v in cells.items() if c==cap and a==arm and
                              (bits=='all' or bits==b) and (group=='all' or group==g)]
                    entry=dict(bits=bits,group=group,workers=cap,arm=arm,n_inputs=len(selected),processes=3*len(selected))
                    for field in ('process_wall_ns','process_cpu_ns','request_wall_ns','request_cpu_ns','peak_rss_bytes'):
                        ms=[median(int(r[field]) for r in case) for case in selected]
                        entry['mean_case_median_'+field]=round(mean(ms),3)
                    entry['max_peak_rss_bytes']=max(int(r['peak_rss_bytes']) for case in selected for r in case)
                    records.append(entry)
    return records


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--work',type=Path,default=Path('/private/tmp/qs-wide-level-cold'))
    ap.add_argument('--describe',action='store_true',help='check the case set and order without starting a child')
    ap.add_argument('--analyze-only',action='store_true',help='reconstruct the summary from the complete raw archive')
    args=ap.parse_args()
    calls=HERE/'cold_calls.tsv.gz';summ=HERE/'cold_summary.tsv'
    if args.analyze_only:
        entries=summarize(read(calls));save(summ,list(entries[0]),entries);return
    selected=panel();seq=plan(selected)
    if args.describe:
        print(len(selected),'unique cases;',len(seq),'fresh processes;',round(IDLE_SECONDS*1000),'ms between spawns')
        return
    args.work.mkdir(exist_ok=True,parents=True)
    runner=Path('/private/tmp/qs-widersign-runner/runner')
    tifa=Path('/private/tmp/qs-widersign-moment/balanced/retained.dylib')
    mainline=Path('/private/tmp/qs-mainline-rust/quarter/retained.dylib')
    native=Path('/private/tmp/qs-wide-prefix/prelude.dylib')
    levels=Path('/private/tmp/qs-wide-levels/levels.dylib')
    policy=HERE/'level_policy.tsv'
    learned=Path('/private/tmp/qs-wide-learned/trained');hybrid=Path('/private/tmp/qs-wide-hybrid')
    arms={'trained':str(learned),'full':str(hybrid/'full'),'none':str(hybrid/'none'),
          'general_tifa':'/private/tmp/qs-widersign/general/m0'}
    freeze=json.loads((HERE/'level_policy_freeze.json').read_text())
    assert sha(policy)==freeze['policy']
    config={'arms':arms,'runner':str(runner),'idle_ms':50,'platform':sys.platform,
            'sha256':{str(p):sha(p) for p in (HERE/'cold_protocol.md',Path(__file__),runner,A4,policy,
                HERE/'level_policy_freeze.json',HERE/'level_confirmation_inputs.tsv',native,levels,tifa,mainline,
                mainline.parent/'librust_quarter.dylib',*(Path(path)/'retained.dylib' for path in arms.values()))}}
    pins=args.work/'pins.json'
    if pins.exists() and json.loads(pins.read_text())!=config: raise ValueError('pinned source changed')
    pins.write_text(json.dumps(config,indent=2,sort_keys=True)+'\n')
    env={**os.environ,'OMP_NUM_THREADS':'1','A4PAIR_LIB':str(A4),'TIFA_TUNING_DIR':str(EMPTY),
         'LEARNED_ROUTER_POLICY':str(policy),'LEARNED_ROUTER_LEVELS':str(levels),'WIDE_HYBRID_PREFIX':str(native),
         'WIDE_HYBRID_TIFA':str(tifa),'WIDE_HYBRID_MAIN':str(mainline)}
    def timeout(*_): raise TimeoutError()
    signal.signal(signal.SIGALRM,timeout)
    completed=[]
    with tempfile.TemporaryFile() as inp,tempfile.TemporaryFile() as dst,tempfile.TemporaryFile() as err:
        for seqno,(rep,pos,r,cap,arm) in enumerate(seq):
            job=args.work/f'{seqno:03d}.json'
            if not job.exists():
                rec=run_case(seqno,rep,pos,r,cap,arm,config,env,(inp,dst,err))
                tmp=job.with_suffix('.tmp');tmp.write_text(json.dumps(rec)+'\n');tmp.replace(job)
            rec=json.loads(job.read_text())
            assert (rec['sequence'],rec['repeat'],rec['n_hex'],rec['workers'],rec['arm'],rec['order'])==(seqno,rep,r['n_hex'],cap,arm,pos)
            completed.append(rec)
            if (seqno+1)%144==0: print('Completed',seqno+1,'fresh processes',flush=True)
    entries=summarize(completed)
    save(calls,list(completed[0]),completed);save(summ,list(entries[0]),entries)
    (HERE/'cold_pins.json').write_text(pins.read_text())
    print('Validated',len(completed),'complete processes;',len(entries),'summary rows')


if __name__=='__main__': main()
