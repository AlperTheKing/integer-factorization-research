"""Find the first factor-producing half among all rows retained by each score threshold."""
import argparse
import csv
from pathlib import Path
from cofactor_study import HERE, basis_run, oracle, read_trace, split


def rank_counts(ctx, atoms):
    external={}
    pivots={}
    roots=set()
    for row in ctx.rows:
        if row.root in roots:
            continue
        roots.add(row.root)
        mask=row.base_mask
        for a in atoms[row.rough]:
            col=external.setdefault(a,len(ctx.primes)+1+len(external))
            mask ^= 1<<col
        while mask:
            j=mask.bit_length()-1
            if j not in pivots:
                pivots[j]=mask
                break
            mask ^= pivots[j]
    return len(roots),len(pivots)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    for key in ('traces','basis','prime_oracle','output'):
        ap.add_argument(key,type=Path)
    a=ap.parse_args()
    with (a.traces/'counts.tsv').open() as f:
        counts={int(r['n_hex'],16):(int(r['full_halves']),int(r['captured_halves']))
                for r in csv.DictReader(f,delimiter='\t')}
    with (HERE/'joint_holdout-inputs.tsv').open() as f:
        labels={int(r['n_hex'],16):{int(r['p_hex'],16),int(r['q_hex'],16)}
                for r in csv.DictReader(f,delimiter='\t') if int(r['bits']) in (80,120)}
    if set(counts)!=set(labels) or len(labels)!=16:
        raise ValueError('wrong quarter-panel inputs')
    with a.output.open('x') as f:
        w=csv.writer(f,delimiter='\t',lineterminator='\n')
        w.writerow('n_hex bits threshold_drop full_halves captured_halves candidates distinct_roots exact_rank exact_nullity equal_first equal_half exact_first exact_half certified_factor_hex'.split())
        prior={}
        for drop,name in [(0,'stock'),(4,'low4'),(8,'low8')]:
            cases=read_trace(a.traces/(name+'.txt'))
            assert {ctx.n for ctx in cases}==set(labels)
            columns,_=basis_run(a.basis,[ctx.rows for ctx in cases])
            factored=oracle(a.prime_oracle,columns)
            for ctx,cols in zip(cases,columns,strict=True):
                opaque=split(ctx,cols,'opaque')
                exact=split(ctx,cols,'all')
                control=split(ctx,factored,'all')
                assert exact[:2]==control[:2]
                assert not opaque[0] or (exact[0] and exact[0]<=opaque[0])
                assert not exact[0] or exact[2] in labels[ctx.n]
                assert not opaque[0] or opaque[2] in labels[ctx.n]
                full,cap=counts[ctx.n]
                assert cap==(full+3)//4 and all(row.batch<=cap for row in ctx.rows)
                # The observed positions of a narrower threshold must
                # remain an ordered subsequence under the looser one.
                stream=[(row.batch,row.root,row.value) for row in ctx.rows]
                seq=iter(stream)
                if not all(any(hit==old for hit in seq) for old in prior.get(ctx.n,())):
                    raise ValueError('threshold streams are not nested')
                prior[ctx.n]=stream
                nr,rank=rank_counts(ctx,cols)
                assert (nr,rank) == rank_counts(ctx,factored)
                w.writerow([f'{ctx.n:x}',ctx.n.bit_length(),drop,full,cap,len(stream),
                            nr,rank,nr-rank,*opaque[:2],*exact[:2],f'{exact[2]:x}' if exact[0] else '-'])


if __name__=='__main__':
    main()
