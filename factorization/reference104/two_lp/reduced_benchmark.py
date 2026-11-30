"""Compare full, half, three-quarter factor bases on complete fresh A4-verified requests."""
import argparse
import json
from pathlib import Path
import random
import sys

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent),str(HERE.parent/'sieve_norm')]
from sieve_norm.benchmark import timed_block
from wider_sign.study import A4, read, save, sha
from reduced_panel import WIDTHS

BASE=Path('/private/tmp/qs-twolp')
MODE_DIR=Path('/private/tmp/qs-twolp-reduced')
TIFA=Path('/private/tmp/qs-widersign-moment/balanced')
REDUCED=('one_half','two_half','one_threequarters','two_threequarters','two_half_k2')
ARMS=('one','two',*REDUCED,'signed_tifa')


def schedule(panel):
    for rep in range(3):
        for wi,width in enumerate(WIDTHS):
            group=[r for r in panel if int(r['bits'])==width]
            cases=[r for r in group if r['group']=='balanced'];assert len(cases)==12
            random.Random(f'reduced-cases/{rep}/{width}').shuffle(cases)
            warm=[r for r in group if r['group']=='warm'][rep%2]
            for cap in ((1,2) if (rep+wi)%2==0 else (2,1)):
                names=list(ARMS);random.Random(f'reduced-arms/{rep}/{width}/{cap}').shuffle(names)
                for arm in names:
                    yield dict(repeat=rep,bits=width,workers=cap,arm=arm),[warm,*cases]


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--scratch',type=Path,default=Path('/private/tmp/qs-twolp-reduced-timing'))
    ap.add_argument('--runner',type=Path,default=Path('/private/tmp/qs-norm-runner/runner'))
    ap.add_argument('--full',type=Path,default=BASE);ap.add_argument('--reduced',type=Path,default=MODE_DIR)
    ap.add_argument('--tifa',type=Path,default=TIFA);ap.add_argument('--describe',action='store_true')
    a=ap.parse_args();panel=read(HERE/'reduced_inputs.tsv');tasks=list(schedule(panel));assert len(tasks)==144
    if a.describe:
        print('144 blocks and 1728 measured calls on 36 distinct products at strict caps 1 and 2.');return
    a.scratch.mkdir(exist_ok=True,parents=True);arms={k:a.full/k for k in ('one','two')}
    arms.update({k:a.reduced/k for k in REDUCED});arms['signed_tifa']=a.tifa
    files={Path(__file__),a.runner,A4,HERE/'reduced_inputs.tsv',HERE/'reduced_protocol.md',HERE/'reduced_panel.py',
           HERE/'reduced_analyze.py',HERE/'reduced_panel-check.json',HERE.parent/'sieve_norm/benchmark.py',
           HERE/'reduced-build.json',HERE/'reduced-parameters.tsv',HERE/'reduced_policy.h',HERE/'reduced_entry.h'}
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
            data=timed_block(a.runner,block,arms[arm],f'retained{cap}',rows)
            tmp=path.with_suffix('.partial');tmp.write_text(json.dumps(data));tmp.replace(path)
        calls,receipt=json.loads(path.read_text());receipts.append(receipt);observations.extend(calls)
        if len(calls)!=12 or receipt['status']!='0' or receipt['requested']!=receipt['returned']:
            raise RuntimeError(('incomplete block',str(path),receipt))
        if (i+1)%16==0:print('Completed rotation',rep+1,'at',w,'bits,',len(observations),'calls.',flush=True)
    assert len(observations)==1728 and len(receipts)==144
    save(HERE/'reduced_calls.tsv.gz',list(observations[0]),observations)
    save(HERE/'reduced_blocks.tsv',list(receipts[0]),receipts)
    (HERE/'reduced_measurement-pins.json').write_text(freeze.read_text())

if __name__=='__main__':main()
