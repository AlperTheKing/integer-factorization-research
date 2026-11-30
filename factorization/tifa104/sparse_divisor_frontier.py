"""Verify nontrivial divisibility thresholds and measure exactly how many early splits they retain."""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path

import sparse_divisor_study as study


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('action',choices=['freeze','verify'])
    ap.add_argument('binary',type=Path)
    ap.add_argument('oracle',type=Path)
    ap.add_argument('rough',type=Path)
    ap.add_argument('out',type=Path)
    cfg=ap.parse_args()
    prep=cfg.out/'sparse_divisor-frontier-freeze.json'
    if cfg.action=='freeze':
        groups=defaultdict(list)
        for r in study.audit.records(cfg.out/'sparse_divisor-discovery.tsv'):
            groups[(int(r['y']),int(r['t']))].append(r)
        policies={'least_restrictive_nontrivial':[127,16]}
        for k in (7,6):
            avail=[key for key,rows in groups.items() if sum(r['factor_hex']!='-' for r in rows)>=k]
            policies['min_candidates_'+str(k)+'_of_8']=min(avail,key=lambda key:(sum(int(r['candidates']) for r in groups[key]),*key))
        payload=dict(policies=policies,source_sha256=digest(Path(__file__)),binary_sha256=digest(cfg.binary),
                     discovery_sha256=digest(cfg.out/'sparse_divisor-discovery.tsv'),primary='paid unique candidates, affected early splits and total CRT class visits')
        with prep.open('x') as f:json.dump(payload,f,indent=2);f.write('\n')
        print(policies);return
    policy=json.loads(prep.read_text())
    assert policy['source_sha256']==digest(Path(__file__)) and policy['binary_sha256']==digest(cfg.binary)
    results=[]
    with cfg.rough.open() as inp:
        for n,frames,ps,hs,labels,ref_stop in study.cases(True):
            length=sum(h[1] for h in hs)
            assert next(inp).split()==['C',f'{n:x}',str(length)]
            physical=[]
            for _ in range(length):
                tag,h,i,r=next(inp).split()
                assert tag=='R'
                physical.append((int(h),int(i),int(r,16)))
            par,valid,positions=study.class_rows(physical,n,hs,cfg.oracle,True)
            proof=study.checked_scores('reference',cfg.binary,frames,0,0)
            for name,(y,t) in policy['policies'].items():
                profile=proof[study.Y_VALUES.index(y)::4]
                mask=study.checked_scores('sparse',cfg.binary,frames,y,t)
                assert mask==bytes(s>=t.bit_length()-1 for s in profile)
                rows=[r for r,i in zip(valid,positions,strict=True) if mask[i]]
                null,g,stop=study.rank(n,hs,ps,labels,rows,par)
                assert stop>=ref_stop
                lines=[frames.splitlines()[0]]
                remaining=stop
                for sign,w,d,a,b,c in hs:
                    if remaining==0:break
                    width=min(w,remaining);remaining-=width
                    lines.append(f'H {sign} {width} {d} {a} {b} {c}')
                frame='\n'.join(lines+['E',''])
                (cfg.out/(name+'-'+f'{n:x}'+'.frames')).write_text(frame)
                hn,_,count,check,*cost=study.checked_scores('time',cfg.binary,frame,y,t).decode().split()
                assert hn==f'{n:x}' and int(count)==sum(mask[:stop]) and int(check)==sum(i+1 for i,s in enumerate(mask[:stop]) if s)
                r=dict(n_hex=hn,policy=name,y=y,t=t,positions=length,candidates=sum(mask),bounded_rows=len(rows),nullity=null,
                       first_or_complete=stop,paid_candidates=count,sum_offsets=check,factor_hex=f'{g:x}' if g else '-')
                r.update(dict(zip(('base_tests','lift_tests','inverses','joins','root_classes','nonempty_classes','visits'),map(int,cost),strict=True)))
                results.append(r)
    study.put(cfg.out/'sparse_divisor-frontier.tsv',results)


if __name__=='__main__':main()
