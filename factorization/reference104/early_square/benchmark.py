"""Freeze and measure the complete first-batch checkpoint experiment."""
import argparse
import json
from pathlib import Path
import random
import sys

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent),str(HERE.parent/'sieve_norm')]
from sieve_norm.benchmark import timed_block
from wider_sign.study import A4, REF, read, save, sha
from panel_cases import WIDTHS, PER_STRATUM

NATIVE=('stock','early4','bids','deferred')
ARMS=(*NATIVE,'tifa','stock_msiqs')


def schedule(panel):
    for rep in range(3):
        for wi,width in enumerate(WIDTHS):
            group=[r for r in panel if int(r['bits'])==width]
            cases=[r for r in group if r['group']=='balanced']
            assert len(cases)==2*PER_STRATUM
            random.Random(f'checkpoint-input/{rep}/{width}').shuffle(cases)
            warm=[r for r in group if r['group']=='warm'][rep%2]
            for cap in ((1,2) if (rep+wi)%2==0 else (2,1)):
                names=list(ARMS);random.Random(f'checkpoint-method/{rep}/{width}/{cap}').shuffle(names)
                for arm in names:
                    yield dict(repeat=rep,bits=width,workers=cap,arm=arm),[warm,*cases]


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--scratch',type=Path,default=Path('/private/tmp/qs-early-square-measure01'))
    ap.add_argument('--runner',type=Path,default=Path('/private/tmp/qs-early-square-runner/runner'))
    ap.add_argument('--native',type=Path,default=Path('/private/tmp/qs-early-square'))
    ap.add_argument('--tifa',type=Path,default=Path('/private/tmp/qs-widersign-moment/balanced'))
    ap.add_argument('--upstream',type=Path,default=REF)
    ap.add_argument('--strict',type=Path,default=Path('/private/tmp/qs-mainline-moment/stock'))
    mode=ap.add_mutually_exclusive_group(required=True)
    for flag in ('describe','freeze','run'):mode.add_argument('--'+flag,action='store_true')
    a=ap.parse_args(); tasks=list(schedule(read(HERE/'inputs.tsv')))
    assert len(tasks)==108
    if a.describe:
        print('108 blocks, 648 formal requests, 18 individual moduli, six arms, caps 1 and 2.');return
    arms={name:a.native/name for name in NATIVE};arms.update(tifa=a.tifa,stock_msiqs=a.strict)
    cfg={}
    for p in [HERE/f for f in ('protocol.md','inputs.tsv','panel_cases.py','panel-check.json','benchmark.py',
              'analysis.py','benchmark_runner.py','benchmark_runner-build.json','benchmark_runner-check.json',
              'benchmark_controls.py','benchmark_controls-check.json','early_build.py','deferred_build.py',
              'deferred.rs','native-build.json','deferred-build.json')]:
        cfg[p.name]=sha(p)
    cfg['common_timer']=sha(HERE.parent/'sieve_norm/benchmark.py')
    cfg['child_capture']=sha(HERE.parent/'wider_sign/study.py')
    cfg['A4']=sha(A4);cfg['runner']=sha(a.runner);cfg['upstream_msiqs']=sha(a.upstream/'msiqs.dylib')
    assert cfg['A4']=='53c214946f2b1b3b854f872bc5123cdeed857634281f3324b25f77da604f76ae'
    assert cfg['runner']==json.loads((HERE/'benchmark_runner-build.json').read_text())['runner']
    for k,d in arms.items():
        (d/'retained.dylib').resolve(strict=True)
        for p in sorted(d.glob('*.dylib')):cfg[f'{k}/{p.name}']=sha(p)
    for k in NATIVE:
        for p in sorted(arms[k].glob('*.c')):cfg[k+'/'+p.name]=sha(p)
    cfg['deferred/release.json']=sha(arms['deferred']/'release.json')
    pins=HERE/'pins.json'
    if a.freeze:
        text=json.dumps(cfg,sort_keys=True,indent=2)+'\n'
        if pins.exists() and pins.read_text()!=text:raise ValueError('existing frozen setup differs')
        pins.write_text(text);print('Frozen',len(cfg),'code/input/library hashes.');return
    if json.loads(pins.read_text())!=cfg:raise ValueError('frozen inputs or binaries changed')
    a.scratch.mkdir(exist_ok=True,parents=True)
    seen=a.scratch/'pins.json'
    if seen.exists() and seen.read_bytes()!=pins.read_bytes():raise ValueError('scratch has different pins')
    seen.write_bytes(pins.read_bytes()); observations=[];receipts=[]
    for i,(block,rows) in enumerate(tasks):
        rep,w,cap,arm=(block[k] for k in ('repeat','bits','workers','arm'))
        path=a.scratch/f'{rep}-{w}-{cap}-{arm}.json'
        if not path.exists():
            mode,provider=(('msiqs1',a.upstream) if (arm,cap)==('stock_msiqs',1) else (f'retained{cap}',arms[arm]))
            data=timed_block(a.runner,block,provider,mode,rows)
            tmp=path.with_suffix('.partial');tmp.write_text(json.dumps(data));tmp.replace(path)
        calls,receipt=json.loads(path.read_text());receipts.append(receipt);observations.extend(calls)
        if (i+1)%12==0: print('Rotation',rep+1,'finished',w,'bits,',len(observations),'calls.',flush=True)
    assert len(receipts)==108
    save(HERE/'blocks.tsv',list(receipts[0]),receipts)
    if observations:save(HERE/'calls.tsv.gz',list(observations[0]),observations)
    incomplete=[r for r in receipts if r['status']!='0' or r['requested']!=r['returned']]
    print('Completed',len(observations),'/ 648 timed calls;',len(incomplete),'incomplete blocks.')

if __name__=='__main__':main()
