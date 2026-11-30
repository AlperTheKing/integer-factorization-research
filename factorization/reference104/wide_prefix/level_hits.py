"""Explain the frozen level rule on untouched confirmation labels after timings."""
import argparse
from collections import Counter
import ctypes as c
import csv
import json
from pathlib import Path
import sys
from level_native_build import HERE, sha
from prelude_check import P, Z

sys.path.insert(0,str(HERE.parent/'wider_sign'))
from panel import Cert, PARI

def records(path):
    with path.open() as source: return list(csv.DictReader(source,delimiter='\t'))

def save(path,rows):
    with path.open('w') as out:
        writer=csv.DictWriter(out,list(rows[0]),delimiter='\t',lineterminator='\n')
        writer.writeheader();writer.writerows(rows)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--provider',type=Path,default=Path('/private/tmp/qs-wide-levels/levels.dylib'))
    ap.add_argument('--a4',type=Path,default=Path('/private/tmp/pairproof-a4-01/liba4pair.dylib'))
    ap.add_argument('--pari',type=Path,default=PARI)
    a=ap.parse_args()
    frozen=json.loads((HERE/'level_policy_freeze.json').read_text())
    policy=HERE/'level_policy.tsv'
    assert sha(policy)==frozen['policy'] and sha(HERE/'level_training_inputs.tsv')==frozen['panel']
    assert sha(a.provider)==json.loads((HERE/'level_native-build.json').read_text())['library']
    assert sha(a.a4)=='53c214946f2b1b3b854f872bc5123cdeed857634281f3324b25f77da604f76ae'
    orders={(int(r['bits']),int(r['workers'])):[int(x) for x in r['levels'].split(',') if x]
            for r in records(policy)}
    panel=records(HERE/'level_confirmation_inputs.tsv')
    labels=[r for r in panel if r['group']!='warm']
    used={r['n_hex'] for r in records(HERE/'level_training_inputs.tsv')}
    assert not used.intersection(r['n_hex'] for r in panel)
    assert len(labels)==len({r['n_hex'] for r in labels})==144
    provider=c.CDLL(str(a.provider));u=c.c_uint;up=c.POINTER(u)
    schedule=provider.level_schedule;schedule.argtypes=[P,P,P,u,up,u,up];schedule.restype=c.c_int
    nlevels=provider.level_count;nlevels.argtypes=[P];nlevels.restype=u
    info=provider.level_info;info.argtypes=[u,up,up,up];info.restype=c.c_int
    indices={}
    for i in range(9):
        b,first,total=u(),u(),u()
        assert info(i,c.byref(b),c.byref(first),c.byref(total))==1
        for k in range(first.value,first.value+total.value):
            assert k not in indices
            indices[k]=i
    a4=c.CDLL(str(a.a4)).a4pair_mpz;a4.argtypes=[P];a4.restype=c.c_int
    g=c.CDLL('/opt/homebrew/opt/gmp/lib/libgmp.dylib')
    init,clear,parse,text=[getattr(g,'__gmpz_'+fn) for fn in ('init','clear','set_str','get_str')]
    text.argtypes=[c.c_void_p,c.c_int,P];text.restype=c.c_void_p
    def val(z):
        buf=c.create_string_buffer(160);text(buf,16,c.byref(z))
        return int(buf.value,16)
    n,p,q=Z(),Z(),Z()
    for z in (n,p,q):init(c.byref(z))
    detailed=[];prover=Cert(a.pari)
    try:
        for row in labels:
            hn,x,y=[int(row[k],16) for k in ('n_hex','p_hex','q_hex')]
            assert x*y==hn and 1<x<y and prover.prime(x) and prover.prime(y)
            assert parse(c.byref(n),row['n_hex'].encode(),16)==0
            natural=list(range(nlevels(c.byref(n))))
            for cap in (1,2):
                learned=orders[int(row['bits']),cap]
                obs={key:row[key] for key in ('seed','bits','group','n_hex','p_hex','q_hex')}
                obs.update(workers=cap,trained_order=','.join(map(str,learned)))
                for name,order in [('natural',natural),('trained',learned)]:
                    vector=(u*len(order))(*order) if order else None
                    stage=u(99)
                    hit=schedule(c.byref(n),c.byref(p),c.byref(q),cap,vector,len(order),c.byref(stage))
                    assert hit in (0,1) and bool(stage.value)==bool(hit)
                    obs[name+'_hit']=hit
                    curve=stage.value-1
                    obs[name+'_curve']=curve if hit else ''
                    obs[name+'_level']=indices[curve] if hit else ''
                    if hit:
                        assert indices[curve] in order and [val(p),val(q)]==[x,y]
                        vp,vq=a4(c.byref(p)),a4(c.byref(q))
                        assert vp in (1,2) and vq in (1,2)
                    else:
                        assert val(p)==val(q)==0
                        vp=vq=''
                    obs[name+'_p_a4']=vp;obs[name+'_q_a4']=vq
                assert obs['trained_hit']<=obs['natural_hit']
                lost=obs['natural_hit']>obs['trained_hit']
                assert not lost or obs['natural_level'] not in learned
                obs['lost_by_pruning']=int(lost)
                obs['changed_level']=int(bool(obs['trained_hit']) and obs['natural_level']!=obs['trained_level'])
                detailed.append(obs)
    finally:
        for z in (n,p,q): clear(c.byref(z))
        prover.close()
    summary=[];pairs=[]
    for cap in (1,2):
        cut=[r for r in detailed if r['workers']==cap]
        for width in ('all','144','168','192'):
            for group in ('all','balanced','third','quarter'):
                subset=[r for r in cut if width in ('all',r['bits']) and group in ('all',r['group'])]
                if not subset: continue
                summary.append(dict(bits=width,group=group,workers=cap,cases=len(subset),
                    natural_hits=sum(r['natural_hit'] for r in subset),
                    trained_hits=sum(r['trained_hit'] for r in subset),
                    lost_by_pruning=sum(r['lost_by_pruning'] for r in subset),
                    changed_first_level_among_both=sum(r['changed_level'] for r in subset)))
                common=Counter((r['natural_level'],r['trained_level']) for r in subset if r['trained_hit'])
                for (old,new),num in sorted(common.items()):
                    pairs.append(dict(bits=width,group=group,workers=cap,natural_first_level=old,
                                      trained_first_level=new,cases=num))
    assert len(detailed)==288
    for i in range(0,len(detailed),2):
        a1,a2=detailed[i:i+2]
        if a1['trained_order']==a2['trained_order']:
            assert {k:v for k,v in a1.items() if k!='workers'}=={k:v for k,v in a2.items() if k!='workers'}
    save(HERE/'level_hits_calls.tsv',detailed)
    save(HERE/'level_hits_summary.tsv',summary)
    if pairs: save(HERE/'level_hits_transitions.tsv',pairs)
    print(summary[0])
    print([r for r in summary if r['workers']==1 and r['group']!='all' and r['bits']=='all'])
if __name__=='__main__':main()
