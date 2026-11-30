"""Verify raw lines, all warm and formal exact endpoints, paired summaries and local source pins."""
from collections import Counter, defaultdict
import csv
import gzip
from hashlib import sha256
import json
from pathlib import Path
from statistics import median

HERE=Path(__file__).resolve().parent


def rows(name):
    p=HERE/name
    with (gzip.open(p,'rt') if p.suffix=='.gz' else p.open()) as f:
        return list(csv.DictReader(f,delimiter='\t'))


def main():
    pins=json.loads((HERE/'root_measure_pins.json').read_text());arms=pins['arms']
    for name,digest in pins['sha256'].items():
        local=HERE/(name.split('/',1)[1] if name.startswith('policy_evidence/') else name)
        if local.is_file():assert sha256(local.read_bytes()).hexdigest()==digest, name
    panel={r['n_hex']:r for r in rows('root_panel_inputs.tsv')}
    formal,warm=rows('root_measure_calls.tsv.gz'),rows('root_measure_warm.tsv.gz')
    raw=[json.loads(line) for line in gzip.open(HERE/'root_measure_raw.jsonl.gz','rt')]
    assert len(formal)==108*len(arms) and len(warm)==18*len(arms) and len(raw)==18*len(arms)
    observed={};status=Counter();meds=defaultdict(list)
    for r in formal+warm:
        n=r['n_hex']; truth=panel[n]
        assert all(r[k]==truth[k] for k in ('p_hex','q_hex','group','index','bits','seed'))
        assert 1<int(r['p_hex'],16)<int(r['q_hex'],16) and int(r['p_hex'],16)*int(r['q_hex'],16)==int(n,16)
        assert int(r['factor_ns'])+int(r['a4_ns'])<=int(r['wall_ns']) and min(int(r[k]) for k in ('factor_ns','a4_ns','cpu_ns'))>0
        key=(r['repeat'],r['bits'],r['workers'],r['arm'],n)
        assert key not in observed
        observed[key]=[r[k] for k in ('n_hex','p_hex','q_hex','wall_ns','cpu_ns','p_status','q_status','factor_ns','a4_ns')]
        status.update((r['p_status'],r['q_status']))
        if r['group']=='balanced':meds[n,r['workers'],r['arm']].append(int(r['wall_ns']))
    for block in raw:
        assert block['status']=='0' and len(block['lines'])==7
        for line in block['lines']:
            mode,*nums=line.split();assert mode=='retained'+str(block['workers'])
            ID=tuple(str(block[k]) for k in ('repeat','bits','workers','arm'))+(nums[0],)
            assert observed.pop(ID)==nums
    assert not observed and status=={'2':2*(len(formal)+len(warm))}
    assert all(len(v)==3 for v in meds.values())
    for r in rows('root_measure_ratios.tsv'):
        ns=[n for n,v in panel.items() if v['group']=='balanced' and r['bits'] in ('all',v['bits'])]
        def cost(arm):return sum(median(meds[n,r['workers'],arm]) for n in ns)
        assert round(cost(r['reference'])/cost(r['candidate']),6)==float(r['ratio'])
    print('All raw output rows, verified factors, A4 decisions and published paired point ratios match.')

if __name__=='__main__':main()
