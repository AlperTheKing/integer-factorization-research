"""Time complete, matched factor-base and interval policies under strict one/two-worker caps."""
import argparse
import json
from pathlib import Path
import random
import sys

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent),str(HERE.parent/'sieve_norm')]
from sieve_norm.benchmark import timed_block
from wider_sign.study import A4, REF, read, save, sha
from interval_panel import WIDTHS, PER_STRATUM

NEW=('third_full','quarter_full','third_scaled','quarter_scaled','half_scaled','one_third_scaled')
ARMS=(*NEW,'one','two_half','signed_tifa','stock_msiqs')


def schedule(panel):
    for rep in range(3):
        for wi,width in enumerate(WIDTHS):
            group=[r for r in panel if int(r['bits'])==width]
            cases=[r for r in group if r['group']=='balanced'];assert len(cases)==2*PER_STRATUM
            random.Random(f'interval-cases/{rep}/{width}').shuffle(cases)
            warm=[r for r in group if r['group']=='warm'][rep%2]
            for cap in ((1,2) if (rep+wi)%2==0 else (2,1)):
                names=list(ARMS);random.Random(f'interval-arms/{rep}/{width}/{cap}').shuffle(names)
                for arm in names:
                    yield dict(repeat=rep,bits=width,workers=cap,arm=arm),[warm,*cases]


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--scratch',type=Path,default=Path('/private/tmp/qs-twolp-interval-timing'))
    ap.add_argument('--runner',type=Path,default=Path('/private/tmp/qs-norm-runner/runner'))
    ap.add_argument('--interval',type=Path,default=Path('/private/tmp/qs-twolp-interval'))
    ap.add_argument('--one',type=Path,default=Path('/private/tmp/qs-twolp/one'))
    ap.add_argument('--two-half',type=Path,default=Path('/private/tmp/qs-twolp-reduced/two_half'))
    ap.add_argument('--tifa',type=Path,default=Path('/private/tmp/qs-widersign-moment/balanced'))
    ap.add_argument('--stock',type=Path,default=REF)
    ap.add_argument('--strict-stock',type=Path,default=Path('/private/tmp/qs-mainline-moment/stock'))
    ap.add_argument('--describe',action='store_true')
    a=ap.parse_args();tasks=list(schedule(read(HERE/'interval_inputs.tsv')));assert len(tasks)==180
    if a.describe:
        print('180 blocks, 1440 measured calls, 24 distinct moduli, 10 methods at strict caps 1 and 2.');return
    a.scratch.mkdir(exist_ok=True,parents=True);arms={k:a.interval/k for k in NEW}
    arms.update(one=a.one,two_half=a.two_half,signed_tifa=a.tifa,stock_msiqs=a.strict_stock)
    files={Path(__file__),a.runner,A4,a.stock/'msiqs.dylib',HERE/'interval_inputs.tsv',HERE/'interval_protocol.md',
           HERE/'interval_panel.py',HERE/'interval_analyze.py',HERE/'interval_panel-check.json',
           HERE.parent/'sieve_norm/benchmark.py',HERE/'interval-native-build.json',HERE/'interval-native-parameters.tsv',
           HERE/'interval-native-policy.h',HERE/'interval_build.py',HERE/'reduced-build.json'}
    for d in arms.values():
        files.add((d/'retained.dylib').resolve(strict=True));files.update(d.glob('*.dylib'))
    pins={str(p.resolve()):sha(p) for p in sorted(files)}
    assert sha(A4)=='53c214946f2b1b3b854f872bc5123cdeed857634281f3324b25f77da604f76ae'
    assert sha(a.runner)=='5040a67f467eb705f380b973e619c5c27c76ac509b35a9dae8cd31488c58193a'
    freeze=a.scratch/'pins.json'
    if freeze.exists() and json.loads(freeze.read_text())!=pins:raise ValueError('source or inputs changed')
    freeze.write_text(json.dumps(pins,sort_keys=True,indent=2)+'\n')
    observations=[];receipts=[]
    for i,(block,rows) in enumerate(tasks):
        rep,w,cap,arm=(block[k] for k in ('repeat','bits','workers','arm'))
        path=a.scratch/f'{rep}-{w}-{cap}-{arm}.json'
        if not path.exists():
            mode,provider=(('msiqs1',a.stock) if (arm,cap)==('stock_msiqs',1) else (f'retained{cap}',arms[arm]))
            data=timed_block(a.runner,block,provider,mode,rows)
            tmp=path.with_suffix('.partial');tmp.write_text(json.dumps(data));tmp.replace(path)
        calls,receipt=json.loads(path.read_text());receipts.append(receipt);observations.extend(calls)
        if len(calls)!=8 or receipt['status']!='0' or receipt['requested']!=receipt['returned']:
            raise RuntimeError(('incomplete block',str(path),receipt))
        if (i+1)%20==0:print('Completed rotation',rep+1,'at',w,'bits,',len(observations),'calls.',flush=True)
    assert len(observations)==1440 and len(receipts)==180
    save(HERE/'interval_calls.tsv.gz',list(observations[0]),observations)
    save(HERE/'interval_blocks.tsv',list(receipts[0]),receipts)
    (HERE/'interval_measurement-pins.json').write_text(freeze.read_text())

if __name__=='__main__':main()
