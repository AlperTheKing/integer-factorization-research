"""Independently match raw confirmation lines against factor labels; compute paired, stratified intervals."""
from collections import Counter,defaultdict
import gzip
import json
from random import Random
from statistics import median,mean
import sys

from transfer_panel import HERE,SEEDS,WIDTHS
from transfer_run import GATE,PINS,arms_for,freeze,parse,read,save,schedule
from family_yield.root_measure_analysis import ratio


def main():
    gate=json.loads(GATE.read_text())
    sums=gate['sums_input_medians_ns']
    if not gate['training_complete']:
        (HERE/'transfer_results.md').write_text('# Independent transfer check\n\nTraining coverage did not meet the frozen rule. The study ran zero confirmation clocks. The fresh corpus contains 12 formal products and six warm-ups. [Decision](transfer_gate.json)\n')
        return
    winner=gate['winner']
    saving=100*(1-sums[winner]/sums['stock'])
    if not gate['eligible']:
        (HERE/'transfer_results.md').write_text(f'# Independent transfer check\n\nThe lowest pooled single-worker time on the selection panel was {winner}, with a {saving:.3f}% wall-time saving relative to stock. The frozen gate requires at least 2%. The study ran zero confirmation clocks. [Decision and exact sums](transfer_gate.json) · [Frozen rule](transfer_protocol.md) · [Fresh corpus](transfer_inputs.tsv)\n')
        return
    cfg=json.loads(PINS.read_text());assert cfg==freeze(gate)
    panel=read(HERE/'transfer_inputs.tsv');cases={r['n_hex']:r for r in panel if r['group']=='balanced'}
    arms=arms_for(winner)
    blocks=read(HERE/'transfer_blocks.tsv')
    calls=read(HERE/'transfer_calls.tsv.gz')
    warms=read(HERE/'transfer_warm.tsv.gz')
    failures=read(HERE/'transfer_failures.tsv')
    with gzip.open(HERE/'transfer_receipts.jsonl.gz','rt') as f: raw=[json.loads(s) for s in f]
    tasks=list(schedule(panel,arms))
    assert len(raw)==len(tasks)==len(blocks)==18*len(arms)
    recovered=[];rejected=[]
    for (expected,rows),receipt,block in zip(tasks,raw,blocks):
        assert all(str(receipt[k])==block[k]==str(x) for k,x in expected.items())
        fact,errors=parse(expected,rows,receipt['lines'])
        assert int(block['requested'])==len(rows)==5 and int(block['returned'])==len(receipt['lines']) and int(block['valid'])==len(fact)
        assert int(block['peak_rss_bytes'])==int(receipt['peak_rss_bytes']) and int(block['block_ns'])==int(receipt['block_ns'])
        if block['status']=='0':assert receipt['status']=='0' and len(fact)==5 and not errors and int(block['peak_rss_bytes'])>0
        recovered.extend({k:str(v) for k,v in r.items()} for r in fact)
        rejected.extend({k:str(v) for k,v in r.items()} for r in errors)
    assert [r for r in recovered if r['group']=='balanced']==calls
    assert [r for r in recovered if r['group']=='warm']==warms and rejected==failures
    med=defaultdict(dict)
    for r in calls:
        key=(r['n_hex'],int(r['workers']),r['arm']);rep=int(r['repeat'])
        assert rep not in med[key] and (r['p_status'],r['q_status'])==('2','2')
        assert tuple(r[k] for k in ('p_hex','q_hex'))==tuple(cases[r['n_hex']][k] for k in ('p_hex','q_hex'))
        assert int(r['p_hex'],16)*int(r['q_hex'],16)==int(r['n_hex'],16)
        med[key][rep]=r
    for r in warms: assert (r['p_status'],r['q_status'])==('2','2')
    row_results=[];ratios=[];coverage=[]
    for bits in (0,*WIDTHS):
        ids=sorted(n for n,r in cases.items() if bits==0 or int(r['bits'])==bits)
        strata=[[i for i,n in enumerate(ids) if int(cases[n]['seed'])==s and int(cases[n]['bits'])==w]
                for s in SEEDS for w in (WIDTHS if not bits else [bits])]
        assert all(len(g)==2 for g in strata)
        rng=Random(f'root-transfer-bootstrap/{bits}')
        draws=[[i for g in strata for i in rng.choices(g,k=2)] for _ in range(5000)]
        for cap in (1,2):
            costs={}
            for arm in arms:
                group=[b for b in blocks if b['arm']==arm and int(b['workers'])==cap and int(b['bits']) in {int(cases[n]['bits']) for n in ids}]
                ns=sum(set(med[n,cap,arm])=={0,1,2} for n in ids)
                k=dict(bits=bits or 'all',workers=cap,arm=arm)
                coverage.append(dict(**k,inputs=len(ids),complete_inputs=ns,planned_blocks=len(group),
                                     successful_blocks=sum(b['status']=='0' for b in group),
                                     planned_calls=3*len(ids),valid_calls=sum(len(med[n,cap,arm]) for n in ids)))
                if ns!=len(ids) or any(b['status']!='0' for b in group):continue
                metrics={measure:[median(int(z[measure]) for z in med[n,cap,arm].values()) for n in ids]
                         for measure in ('wall_ns','cpu_ns','factor_ns','a4_ns')}
                costs[arm]=metrics['wall_ns']
                busy=[float(b['host_busy_pct']) for b in group if b['host_busy_pct']!='']
                row_results.append(dict(**k,inputs=ns,**{kk[:-3]+'_ms':round(mean(v)/1e6,6) for kk,v in metrics.items()},
                    max_block_rss_MiB=round(max(int(b['peak_rss_bytes']) for b in group)/2**20,3),
                    mean_host_busy_pct=round(mean(busy),3) if busy else ''))
            for arm in arms:
                if arm==winner or arm not in costs or winner not in costs: continue
                x,y=costs[arm],costs[winner]
                ratios.append(dict(bits=bits or 'all',workers=cap,reference=arm,candidate=winner,inputs=len(ids),
                    **ratio(draws,x,y),candidate_wins=sum(xx>yy for xx,yy in zip(x,y)),
                    percent_time_saved=round(100*(1-sum(y)/sum(x)),4)))
    save(HERE/'transfer_coverage.tsv',list(coverage[0]),coverage)
    save(HERE/'transfer_summary.tsv','bits workers arm inputs wall_ms cpu_ms factor_ms a4_ms max_block_rss_MiB mean_host_busy_pct'.split(),row_results)
    save(HERE/'transfer_ratios.tsv','bits workers reference candidate inputs ratio lo hi candidate_wins percent_time_saved'.split(),ratios)
    report=['# Independent scalar root-table confirmation','',
            f'The frozen selection rule chose {winner} on 18 earlier products, saving {saving:.3f}% over stock msiqs in the one-worker training comparison. The confirmation evaluated {len(cases)} new balanced products across 198, 202 and 206 bits. [Frozen gate](transfer_gate.json) · [Independent inputs](transfer_inputs.tsv)','',
            '| Total workers | Reference | Reference / candidate | Paired 95% interval | Candidate wins | Wall time saved |',
            '|---:|---|---:|---:|---:|---:|']
    for r in ratios:
        if r['bits']=='all':report.append(f"| {r['workers']} | {r['reference']} | {r['ratio']:.4f} | {r['lo']:.4f}–{r['hi']:.4f} | {r['candidate_wins']}/{r['inputs']} | {r['percent_time_saved']:.2f}% |")
    report.extend(['',f'{len(calls)} formal calls and {len(warms)} warm-ups had both endpoint checks and exact products verified against the raw receipts. There were {len(failures)} recorded failures. Ratios above one favor the selected Rust implementation. The intervals are stratified paired input bootstrap estimates. [Coverage](transfer_coverage.tsv) · [Times and process peak RSS](transfer_summary.tsv) · [All paired contrasts by width](transfer_ratios.tsv) · [Raw receipts](transfer_receipts.jsonl.gz)',''])
    pri=next((r for r in ratios if r['bits']=='all' and r['workers']==1 and r['reference']=='stock'),None)
    if pri:
        magnitude='met' if pri['percent_time_saved']>=2 else 'fell short of'
        separation='excludes one' if pri['lo']>1 or pri['hi']<1 else 'includes one'
        report.append(f"The primary fresh one-worker saving of {pri['percent_time_saved']:.2f}% {magnitude} the 2% target, and its paired interval {separation}. This assessment applies to the measured portable build and generated balanced products.")
    else:report.append('The primary contrast had incomplete paired coverage.')
    (HERE/'transfer_results.md').write_text('\n'.join(report)+'\n')
    print(f'{len(calls)} formal + {len(warms)} warm, {len(failures)} failures; primary = {pri}')


if __name__=='__main__':main()
