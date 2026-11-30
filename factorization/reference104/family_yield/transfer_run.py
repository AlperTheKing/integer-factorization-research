"""Apply the preregistered training gate and run the independent A4-verified confirmation if eligible."""
import argparse
from collections import defaultdict
import gzip
import json
from pathlib import Path
import random
from statistics import median
import sys

from transfer_panel import HERE,WIDTHS,RULE
sys.path.insert(0,str(HERE.parent))
from family_yield.root_measure import A4,KEYS,CALL,BLOCK,FAIL,dispatch,parse,read,save,sha

RUNNER=Path('/private/tmp/qs-early-square-runner/runner')
SCRATCH=Path('/private/tmp/qs-roots-transfer-01')
CANDIDATES=[f'q{q}_rust' for q in (6,7,8,9)]
GATE=HERE/'transfer_gate.json'
PINS=HERE/'transfer_pins.json'


def retain(path,content):
    if path.exists() and path.read_bytes()!=content:raise ValueError(f'changed archived file {path.name}')
    path.write_bytes(content)


def as_json(data):
    return (json.dumps(data,indent=2,sort_keys=True)+'\n').encode()


def apply_gate():
    if sha(HERE/'transfer_protocol.md')!=RULE:raise ValueError('prespecified rule changed')
    inputfile=HERE/'root_panel_inputs.tsv'
    callfile=HERE/'root_measure_calls.tsv.gz'
    resultsfile=HERE/'root_measure_ratios.tsv'
    if not resultsfile.is_file():raise ValueError('selection analysis has not finished')
    cases={r['n_hex']:r for r in read(inputfile) if r['group']=='balanced'}
    assert len(cases)==18
    xs=defaultdict(dict)
    invalid=0
    for r in read(callfile):
        arm,n,rep=r['arm'],r['n_hex'],int(r['repeat'])
        if r['workers']!='1' or arm not in (*CANDIDATES,'stock'):continue
        if n not in cases or rep not in (0,1,2) or rep in xs[n,arm]:
            invalid+=1;continue
        expected=cases[n]
        if (r['p_hex'],r['q_hex'])!=(expected['p_hex'],expected['q_hex']) or int(r['p_hex'],16)*int(r['q_hex'],16)!=int(n,16) or \
           (r['p_status'],r['q_status'])!=('2','2') or min(int(r[k]) for k in ('wall_ns','factor_ns','a4_ns','cpu_ns'))<=0:
            invalid+=1;continue
        xs[n,arm][rep]=int(r['wall_ns'])
    complete=all(set(xs[n,arm])=={0,1,2} for n in cases for arm in (*CANDIDATES,'stock')) and not invalid
    sums={};winner=None;eligible=False
    if complete:
        sums={arm:sum(int(median(xs[n,arm].values())) for n in cases) for arm in (*CANDIDATES,'stock')}
        winner=min(CANDIDATES,key=lambda arm:(sums[arm],int(arm[1])))
        eligible=100*sums[winner]<=98*sums['stock']
    result=dict(rule=RULE,selection_inputs_sha=sha(inputfile),selection_calls_sha=sha(callfile),
                completed_analysis_sha=sha(resultsfile),training_complete=complete,invalid=invalid,
                number_of_products=len(cases),sums_input_medians_ns=sums,winner=winner,eligible=eligible)
    retain(GATE,as_json(result))
    print(json.dumps(result))


def arms_for(winner):
    return list(dict.fromkeys((winner,winner.split('_')[0],'q9','stock')))


def mount(arm):
    if arm.endswith('_rust'):return Path('/private/tmp/qs-family-roots')/arm.split('_')[0]
    if arm=='stock':return Path('/private/tmp/qs-early-square/stock')
    return Path('/private/tmp/qs-family-yield')/arm


def freeze(gate):
    if not gate['eligible']:raise ValueError('confirmation clocks not eligible')
    names=('transfer_protocol.md','transfer_panel.py','transfer_inputs.tsv','transfer_panel.json',
           'transfer_run.py','transfer_analysis.py','transfer_gate.json')
    checks={k:sha(HERE/k) for k in names}
    selected=json.loads((HERE/'root_measure_pins.json').read_text())['sha256']
    checks.update(A4=sha(A4),runner=sha(RUNNER),child_capture=sha(HERE.parent/'wider_sign/study.py'),
                  shared_resident_dispatch=sha(HERE.parent/'early_square/confirm.py'))
    for k in ('A4','runner','child_capture','shared_resident_dispatch'):assert checks[k]==selected[k]
    arms=arms_for(gate['winner'])
    for arm in arms:
        files=sorted(mount(arm).glob('*.dylib'))
        assert 'retained.dylib' in {p.name for p in files}
        for p in files:
            key=f'{arm}/{p.name}'
            checks[key]=sha(p)
            assert checks[key]==selected[key]
    return dict(arms=arms,sha256=checks,rule=RULE)


def schedule(panel,arms):
    for rep in (0,1,2):
        for ix,bits in enumerate(WIDTHS):
            group=[r for r in panel if int(r['bits'])==bits]
            cases=[r for r in group if r['group']=='balanced']
            warm=sorted((r for r in group if r['group']=='warm'),key=lambda r:r['seed'])
            assert len(cases)==4 and len(warm)==2
            random.Random(f'root-transfer/order/{rep}/{bits}').shuffle(cases)
            rows=[warm[(rep+ix)%2],*cases]
            for cap in ((1,2) if (rep+ix)%2==0 else (2,1)):
                order=arms.copy()
                random.Random(f'root-transfer/methods/{rep}/{bits}/{cap}').shuffle(order)
                for arm in order:yield dict(repeat=rep,bits=bits,workers=cap,arm=arm),rows


def run(cfg):
    assert json.loads(PINS.read_text())==cfg
    SCRATCH.mkdir(exist_ok=True,parents=True)
    retain(SCRATCH/'pins.json',PINS.read_bytes())
    calls=[];failures=[];blocks=[];raw=[]
    tasks=list(schedule(read(HERE/'transfer_inputs.tsv'),cfg['arms']))
    for i,(b,rows) in enumerate(tasks,1):
        path=SCRATCH/('-'.join(str(b[k]) for k in KEYS)+'.json')
        if not path.exists():
            data=dispatch(RUNNER,mount(b['arm']),b,rows,None)
            tmp=path.with_suffix('.partial');tmp.write_bytes(as_json(data));tmp.replace(path)
        receipt=json.loads(path.read_text())
        raw.append(dict(**b,**receipt))
        obs,bad=parse(b,rows,receipt.pop('lines'))
        status=receipt['status']
        if bad and status=='0':receipt['status']='invalid'
        blocks.append(dict(**b,**receipt,requested=len(rows),returned=len(raw[-1]['lines']),valid=len(obs)))
        calls.extend(obs);failures.extend(bad)
        if i%(2*len(cfg['arms']))==0: print(f'{i}/{len(tasks)} blocks',flush=True)
    save(HERE/'transfer_calls.tsv.gz',CALL,[r for r in calls if r['group']=='balanced'])
    save(HERE/'transfer_warm.tsv.gz',CALL,[r for r in calls if r['group']=='warm'])
    save(HERE/'transfer_blocks.tsv',BLOCK,blocks)
    save(HERE/'transfer_failures.tsv',FAIL,failures)
    content=''.join(json.dumps(r,separators=(',',':'))+'\n' for r in raw)
    (HERE/'transfer_receipts.jsonl.gz').write_bytes(gzip.compress(content.encode(),mtime=0))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode',choices=('select','freeze','run'))
    args=p.parse_args()
    if args.mode=='select':apply_gate()
    else:
        cfg=freeze(json.loads(GATE.read_text()))
        if args.mode=='freeze':retain(PINS,as_json(cfg))
        else:run(cfg)
