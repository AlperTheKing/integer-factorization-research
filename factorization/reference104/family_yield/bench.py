"""Freeze and time the ten prospectively defined family policies on complete A4-verified calls."""
import argparse
import gzip
import json
from pathlib import Path
import random
import sys

HERE=Path(__file__).resolve().parent
EARLY=HERE.parent/'early_square'
sys.path[:0]=[str(HERE.parent),str(EARLY)]
from confirm import dispatch, parse, KEYS, CALL, BLOCK, FAIL
from wider_sign.study import A4,read,save,sha
# Import explicitly: early_square's confirmation imports its own width module.
from family_yield.panel import WIDTHS

FAMILY=('q6','q7','q8','q9','q10','fit8','alpha8','tilt8')
ARMS=(*FAMILY,'stock','tifa')
CONTRASTS=(('q9','q6'),('q9','q7'),('q9','q8'),('q9','q10'),('q9','fit8'),('fit8','alpha8'),('q9','alpha8'),('alpha8','tilt8'),('q9','tilt8'),
           *((c,a) for c in ('stock','tifa') for a in FAMILY),('tifa','stock'))


def schedule(panel,arms):
    for rep in range(3):
        for wi,bits in enumerate(WIDTHS):
            group=[r for r in panel if int(r['bits'])==bits]
            cases=[r for r in group if r['group']=='balanced'];assert len(cases)==6
            warm=[r for r in group if r['group']=='warm'];assert len(warm)==2
            random.Random(f'family-yield/input/{rep}/{bits}').shuffle(cases)
            rows=[warm[(rep+wi)%2],*cases]
            for cap in ((1,2) if (rep+wi)%2==0 else (2,1)):
                ordered=list(arms);random.Random(f'family-yield/method/{rep}/{bits}/{cap}').shuffle(ordered)
                for arm in ordered:
                    yield dict(repeat=rep,bits=bits,workers=cap,arm=arm),rows


def configure(a):
    prior=json.loads((EARLY/'pins.json').read_text())
    mounts={k:a.native/k for k in FAMILY}
    mounts.update(stock=a.stock,tifa=a.tifa)
    skipped=dict(a.unavailable)
    if set(skipped)-set(FAMILY) or 'q9' in skipped or any(not v.strip() for v in skipped.values()):
        raise ValueError('only a newly proposed arm with a prespecified technical failure may be unavailable')
    arms=[k for k in ARMS if k not in skipped]
    local=('panel.py','panel_inputs.tsv','panel-check.json','panel_design.md','protocol.md','bench.py','analysis.py')
    cfg={k:sha(HERE/k) for k in local}
    for k,p in {'A4':A4,'runner':a.runner,'child_capture':HERE.parent/'wider_sign/study.py'}.items():
        cfg[k]=sha(p);assert cfg[k]==prior[k]
    cfg['shared_resident_dispatch']=sha(EARLY/'confirm.py')
    for k in arms:
        directory=mounts[k];(directory/'retained.dylib').resolve(strict=True)
        for item in sorted(directory.glob('*.dylib')):
            key=k+'/'+item.name;cfg[key]=sha(item)
            if k in ('stock','tifa','q9'):
                baseline=('deferred/'+item.name) if k=='q9' else key
                assert cfg[key]==prior[baseline],(key,baseline)
        for item in sorted(directory.glob('*.c')):cfg[k+'/'+item.name]=sha(item)
    for path in a.evidence:
        cfg['policy_evidence/'+path.name]=sha(path)
    config={'arms':arms,'unavailable':skipped,'sha256':cfg}
    return mounts,config


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    op=ap.add_mutually_exclusive_group(required=True)
    for flag in ('describe','freeze','run'):op.add_argument('--'+flag,action='store_true')
    ap.add_argument('--native',type=Path,default=Path('/private/tmp/qs-family-yield'))
    ap.add_argument('--stock',type=Path,default=Path('/private/tmp/qs-early-square/stock'))
    ap.add_argument('--tifa',type=Path,default=Path('/private/tmp/qs-widersign-moment/balanced'))
    ap.add_argument('--runner',type=Path,default=Path('/private/tmp/qs-early-square-runner/runner'))
    ap.add_argument('--scratch',type=Path,default=Path('/private/tmp/qs-family-yield-measure01'))
    ap.add_argument('--evidence',nargs='*',type=Path,default=[])
    ap.add_argument('--unavailable',nargs=2,action='append',default=[],metavar=('ARM','REASON'))
    a=ap.parse_args();panel=read(HERE/'panel_inputs.tsv')
    if a.describe:
        print(len(ARMS),'scheduled arms, 180 blocks, 1080 formal and 180 warm-up requests.');return
    mounts,cfg=configure(a);pins=HERE/'bench_pins.json'
    if a.freeze:
        if not a.evidence:raise ValueError('include the native policy and build evidence')
        if pins.exists() and json.loads(pins.read_text())!=cfg:raise ValueError('existing family pins differ')
        pins.write_text(json.dumps(cfg,indent=2,sort_keys=True)+'\n');print('Frozen',len(cfg['sha256']),'hashes for',cfg['arms']);return
    if json.loads(pins.read_text())!=cfg:raise ValueError('sources, observation plan or builds changed')
    tasks=list(schedule(panel,cfg['arms']));a.scratch.mkdir(exist_ok=True,parents=True)
    stamp=a.scratch/'config.json'
    if stamp.exists() and stamp.read_bytes()!=pins.read_bytes():raise ValueError('scratch pins differ')
    stamp.write_bytes(pins.read_bytes()); calls=[]; failures=[]; receipts=[]; originals=[]
    for i,(b,rows) in enumerate(tasks,1):
        rep,bits,cap,arm=(b[k] for k in KEYS)
        file=a.scratch/f'{rep}-{bits}-{cap}-{arm}.json'
        if not file.exists():
            receipt=dispatch(a.runner,mounts[arm],b,rows,None)
            temp=file.with_suffix('.partial');temp.write_text(json.dumps(receipt));temp.replace(file)
        record=json.loads(file.read_text());originals.append(dict(**b,**record))
        lines=record.pop('lines');obs,bad=parse(b,rows,lines)
        if bad and record['status']=='0':record['status']='invalid'
        receipts.append(dict(**b,**record,requested=len(rows),returned=len(lines),valid=len(obs)))
        calls.extend(obs);failures.extend(bad)
        if i%(2*len(cfg['arms']))==0:print(f'Rotation {rep+1}, {bits} bits complete; {i}/{len(tasks)} blocks.',flush=True)
    save(HERE/'bench_calls.tsv.gz',CALL,[r for r in calls if r['group']=='balanced'])
    save(HERE/'bench_warm.tsv.gz',CALL,[r for r in calls if r['group']=='warm'])
    save(HERE/'bench_blocks.tsv',BLOCK,receipts);save(HERE/'bench_failures.tsv',FAIL,failures)
    blob=''.join(json.dumps(r,separators=(',',':'))+'\n' for r in originals)
    (HERE/'bench_raw.jsonl.gz').write_bytes(gzip.compress(blob.encode(),mtime=0))
    print(len(calls),'validated requests;',len(failures),'failures.')

if __name__=='__main__':main()
