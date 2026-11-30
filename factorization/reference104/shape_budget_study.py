"""Fit TIFA's ECM effort on separate data and time two fresh blinded replications."""
import argparse
import json
import random
import statistics
from pathlib import Path
from unittest.mock import patch
import hybrid_shape_study as parent
from shape_budget_build import HERE, BUDGETS, ARMS, digest

SEEDS={'confirm_a':670903, 'confirm_b':670913, 'warm':670927}
FIXED=('combined','budget30','budget45','budget67','unbalanced')


def learn(dest):
    v=parent.medians(parent.read(dest('train-cases.tsv.gz')))
    choices=[]
    table=[]
    for width in parent.WIDTHS:
        means={arm:statistics.mean(t for (bits,s,m,n),t in v.items() if m==arm and bits==width) for arm in ARMS}
        winner=min(FIXED,key=means.get)
        choices.append((width,winner))
        for arm in ARMS:
            table.append(dict(bits=width,method=arm,mean_us=f'{means[arm]:.3f}',choice=winner))
    config=''.join(f'{0 if i==0 else w} {ARMS.index(arm)}\n' for i,(w,arm) in enumerate(choices))
    dest('policy.cfg').write_text(config)
    parent.write(dest('training.tsv'),table[0].keys(),table)


def summarize(dest):
    out=[]
    for panel in ('confirm_a','confirm_b','pooled'):
        panels=('confirm_a','confirm_b') if panel=='pooled' else (panel,)
        raw=[r for stage in panels for r in parent.read(dest(stage+'-cases.tsv.gz'))]
        v=parent.medians(raw)
        for width in (*parent.WIDTHS,0):
            for shape in (*parent.SHAPES,'mix'):
                arms=(*ARMS,'hybrid')
                samples={m:{n:t for (w,s,method,n),t in v.items() if method==m and
                            (width==0 or w==width) and (s==shape or shape=='mix')} for m in arms}
                means={m:statistics.mean(d.values()) for m,d in samples.items()}
                selected=min(ARMS,key=means.get)
                nvals=sorted(samples['combined'])
                strata={}
                for r in raw:
                    if r['n_hex'] in samples['combined']:
                        strata.setdefault((r['panel'],r['bits'],r['shape']),set()).add(r['n_hex'])
                rng=random.Random(789071+width)
                groups=[sorted(x) for x in strata.values()]
                # One common block bootstrap for every arm, preserving widths, panels and shapes.
                draws=[[rng.choice(g) for g in groups for _ in g] for _ in range(2000)]
                for m in arms:
                    ratios=sorted(sum(samples['combined'][n] for n in draw)/sum(samples[m][n] for n in draw)
                                  for draw in draws)
                    out.append(dict(panel=panel,bits=width or 'all',shape=shape,method=m,
                                    n=len(nvals),mean_us=f'{means[m]:.3f}',fastest_fixed=selected,
                                    combined_div_method=f'{means["combined"]/means[m]:.5f}',
                                    lo95=f'{ratios[49]:.5f}',hi95=f'{ratios[1949]:.5f}',
                                    faster_than_combined=sum(samples[m][n]<samples['combined'][n] for n in nvals)))
    parent.write(dest('summary.tsv'),out[0].keys(),out)


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('action',choices=('freeze','train','fit','confirm_a','confirm_b','summary'))
    for name in ('build','grid','libpari','out'):
        cli.add_argument(name,type=lambda s:Path(s).resolve())
    a=cli.parse_args()
    dest=lambda x:a.out/('shape_budget-'+x)
    build=json.loads((a.build/'build.json').read_text())
    assert build['binaries']=={k:digest(a.build/(k+'.dylib')) for k in ARMS}
    assert build['runner']==digest(a.build/'runner') and digest(a.grid)==parent.GRID_SHA
    freeze=dict(fixed=FIXED,log_spacing=BUDGETS,train_manifest=digest(HERE/'hybrid_shape-inputs.tsv'),
                confirmations=SEEDS,build=build,study=digest(Path(__file__)),harness=digest(Path(parent.__file__)),
                grid=parent.GRID_SHA,criterion='smallest mean of all four equally weighted shapes at each width among five fixed budgets on original development panel alone',
                primary='direct width-only service / combined general full call on both independent confirmation panels; all-width, all-four-shape mean; 8 per cell per panel',
                secondary='per width and per shape, unchanged stock and one ECM curve controls; intervals are input-paired and stratified')
    if a.action=='freeze':
        a.out.mkdir()
        with dest('freeze.json').open('x') as f:
            json.dump(freeze,f,indent=2)
            f.write('\n')
        train=[r for r in parent.read(HERE/'hybrid_shape-inputs.tsv') if r['panel']=='train']
        published=HERE/'shape_budget-inputs.tsv'
        if published.exists():
            fresh=[r for r in parent.read(published) if r['panel']!='train']
            assert len(fresh)==195
            for r in fresh:
                seed,width,idx=int(r['seed']),int(r['bits']),int(r['idx'])
                assert seed==SEEDS[r['panel']]
                small=width//2 if r['shape']=='balanced' else int(r['shape'][1:])
                rng=random.Random(f'shape-pair:{seed}:{width}:{r["shape"]}:{idx}')
                while True:
                    p,q=sorted((parent.draw_candidate_prime(small,rng), parent.draw_candidate_prime(width-small,rng)))
                    if p!=q and (p*q).bit_length()==width: break
                assert tuple(int(r[k],16) for k in ('p_hex','q_hex','n_hex'))==(p,q,p*q)
        else:
            with patch.object(parent,'SEEDS',SEEDS):
                fresh=parent.generate(a.libpari)
        assert not {r['n_hex'] for r in train} & {r['n_hex'] for r in fresh}
        parent.write(dest('inputs.tsv'),parent.INPUT_FIELDS,fresh)
        return
    assert json.loads(dest('freeze.json').read_text())==json.loads(json.dumps(freeze))
    if a.action=='fit':
        learn(dest)
    elif a.action=='summary':
        summarize(dest)
    else:
        panel=a.action
        rows=parent.read(dest('inputs.tsv'))
        if panel=='train':
            rows.extend(r for r in parent.read(HERE/'hybrid_shape-inputs.tsv') if r['panel']=='train')
        if panel!='train':
            rows=[dict(r,panel='holdout') if r['panel']==panel else r for r in rows]
        # The shared runner names its held-out stage "holdout"; keep each archive and row labelled.
        target=lambda suffix:dest(panel+'-cases.tsv.gz') if suffix=='holdout-cases.tsv.gz' else dest(suffix)
        with patch.object(parent,'ARMS',ARMS):
            parent.measure('train' if panel=='train' else 'holdout',rows,a,target)
        if panel!='train':
            path=dest(panel+'-cases.tsv.gz')
            obs=parent.read(path)
            for r in obs:
                r['panel']=panel
            parent.write(path,parent.TIME_FIELDS,obs)


if __name__=='__main__':
    main()
