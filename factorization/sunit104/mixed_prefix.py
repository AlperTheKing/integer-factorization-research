"""Earliest split from unrestricted SIQS rows after prepending an exact bounded linear box."""
import argparse
import csv
from hashlib import sha256
from math import gcd,isqrt,prod
from pathlib import Path
import sys

from mixed_box import H, MAX_V, LIMIT, Relation, archive_rows, linear_candidates
from cofactor_study import prime_columns, read_trace

HERE=Path(__file__).resolve().parent
TIFA=HERE.parent/'tifa104'
TRACE_SHA='5aa58ffba49a54d8535440177a518fc1da70f2f6dc37a93d28ab78501f655654'


def prime_support(oracle,rough_values):
    # The FLINT executable returns proven odd-multiplicity primes. Repeatedly
    # factor the square root of the square part to recover *all* distinct primes.
    odd={1:()};descent={1:1};todo=set(rough_values)-{1}
    while todo:
        batch=prime_columns(oracle,todo)
        odd.update(batch)
        for r in todo:
            q,rem=divmod(r,prod(odd[r]))
            root=isqrt(q)
            assert not rem and root*root==q and root<r
            descent[r]=root
        todo={descent[r] for r in todo}-odd.keys()
    all_primes={1:()}
    for r in sorted(odd):
        if r==1:continue
        all_primes[r]=tuple(sorted(set(odd[r]).union(all_primes[descent[r]])))
    return odd,all_primes


class Replay:
    def __init__(self,n,columns):
        self.n=n
        self.columns=columns
        self.pivots={}
        self.rows=[]
        self.deps=0

    def add(self,r):
        m=sum(1<<self.columns[p] for p in r.odd)
        provenance=1<<len(self.rows)
        self.rows.append(r)
        while m:
            k=m.bit_length()-1
            pivot=self.pivots.get(k)
            if pivot is None:
                self.pivots[k]=(m,provenance)
                return None
            m^=pivot[0];provenance^=pivot[1]
        self.deps+=1
        # Verify full integers rather than prime exponents or labels at this step.
        subset=provenance;x=1;y2=1
        while subset:
            bit=subset&-subset
            row=self.rows[bit.bit_length()-1]
            x=x*row.root%self.n
            y2*=row.value
            subset-=bit
        assert y2>0
        y=isqrt(y2)
        assert y*y==y2 and (x*x-y2)%self.n==0
        g=gcd(x-y,self.n)
        assert g*gcd(x+y,self.n)==self.n
        return (g,provenance) if 1<g<self.n else None


def first_split(n,columns,linear,offered):
    basis=Replay(n,columns)
    for i,r in enumerate(linear):
        hit=basis.add(r)
        if hit:
            fac,s=hit
            return 0,0,fac,s.bit_count(),0,basis.deps
    linmask=(1<<len(linear))-1
    for idx,batch,r in offered:
        hit=basis.add(r)
        if hit:
            fac,s=hit
            return idx,batch,fac,(s&linmask).bit_count(),(s&~linmask).bit_count(),basis.deps
    raise ValueError('no split in the native stream')


def span_ranks(columns,linear,offered):
    """Row-space dimensions on the full native stream, all linear rows, and their union."""
    def mask(r):
        return sum(1<<columns[p] for p in r.odd)
    native_masks=[mask(r) for _,_,r in offered]
    linear_masks=[mask(r) for r in linear]
    def extend(basis,masks,highest):
        for value in masks:
            while value:
                lead=(value if highest else value&-value).bit_length()-1
                pivot=basis.get(lead)
                if pivot is None:
                    basis[lead]=value
                    break
                value^=pivot
        return len(basis)
    pivots={}
    a=extend(pivots,native_masks,True)
    al=extend(pivots,linear_masks,True)
    l=extend({},linear_masks,True)
    # Different pivot end, row order and block order must give identical dimensions.
    other={}
    assert extend(other,reversed(linear_masks),False)==l
    assert extend(other,reversed(native_masks),False)==al
    assert extend({},reversed(native_masks),False)==a
    return a,l,al,al-a,len(linear_masks)-(al-a),a+l-al


def chronological(ctx,odd):
    rows=archive_rows(ctx,odd)
    mapping={};out=[]
    for idx,(raw,r) in enumerate(zip(ctx.rows,rows,strict=True),1):
        assert (r.root,r.value)==(raw.root,raw.value)
        if raw.root in mapping:
            assert raw.value==mapping[raw.root]
            continue
        mapping[raw.root]=raw.value
        out.append((idx,raw.batch,r))
    return out


def audit(ctx,ref,odd,all_primes):
    n=ctx.n
    assert n>H and max(ctx.primes)<=LIMIT
    # All base primes lie below LIMIT; include even-multiplicity external
    # primes explicitly to avoid using the parity oracle as a membership test.
    external=set()
    for r in ctx.rows:external.update(p for p in all_primes[r.rough] if p>LIMIT)
    native=chronological(ctx,odd)
    linear=linear_candidates(n,external)
    assert len({(r.v,r.d) for r in linear})==len(linear)
    useful=[r.relation for r in linear]
    keys={p for r in useful for p in r.odd}
    keys.update(p for _,_,r in native for p in r.odd)
    columns={p:i for i,p in enumerate(sorted(keys))}
    old=first_split(n,columns,[],native)
    mix=first_split(n,columns,useful,native)
    assert old[:2]==(int(ref['exact_first']),int(ref['exact_batch']))
    assert len(ctx.rows)==int(ref['offered']) and mix[0]<=old[0]
    assert mix[0]==old[0] or mix[3]>0
    ranks=span_ranks(columns,useful,native)
    return [f'{n:x}',n.bit_length(),len(ctx.rows),len(native),len(external),
            sum(r.standalone for r in linear),len(linear),int(ref['native_first']),
            old[0],old[1],f'{old[2]:x}',mix[0],mix[1],f'{mix[2]:x}',old[0]-mix[0],mix[3],mix[4],mix[5],*ranks]


def self_check():
    # Both native rows use exactly the same kN=23*77. The linear relation
    # (v,d)=(1,1) advances the first split from native row 2 to row 1.
    n=77
    labels=(2,3,13)
    pre=Relation(1,78,labels)
    stream=[(1,1,Relation(43,78,labels)),(2,2,Relation(130,123**2,()))]
    assert all(r.root*r.root-r.value==23*n for _,_,r in stream)
    columns={p:i for i,p in enumerate(labels)}
    assert first_split(n,columns,[],stream)[:3]==(2,2,7)
    assert first_split(n,columns,[pre],stream)[:5]==(1,1,7,1,1)
    assert span_ranks(columns,[pre],stream)==(1,1,1,0,1,1)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('trace','prime_oracle','output'):p.add_argument(name,type=Path)
    a=p.parse_args()
    self_check()
    if sha256(a.trace.read_bytes()).hexdigest()!=TRACE_SHA:
        raise ValueError('unexpected full TIFA trace')
    with (TIFA/'cofactor-prefix.tsv').open() as f:
        ref={int(r['n_hex'],16):r for r in csv.DictReader(f,delimiter='\t')}
    ctxs=read_trace(a.trace)
    assert len(ctxs)==len(ref)==80 and sum(len(c.rows) for c in ctxs)==140584
    assert set(ref)=={c.n for c in ctxs} and (MAX_V,H,LIMIT)==(4,4096,32768)
    odd,all_primes=prime_support(a.prime_oracle,{r.rough for c in ctxs for r in c.rows})
    results=[]
    for i,c in enumerate(ctxs,1):
        results.append(audit(c,ref[c.n],odd,all_primes))
        if i%10==0:print(f'{i}/80 complete',file=sys.stderr,flush=True)
    # The prime factors are accessed only after both collectors produce their own gcds.
    with (TIFA/'joint_holdout-inputs.tsv').open() as f:
        labels={r['n_hex']:{r['p_hex'],r['q_hex']} for r in csv.DictReader(f,delimiter='\t')}
    for row in results:
        assert row[10] in labels[row[0]] and row[13] in labels[row[0]]
    with a.output.open('x') as f:
        w=csv.writer(f,delimiter='\t',lineterminator='\n')
        w.writerow('n_hex bits tifa_offered distinct_native_roots external_primes_over_limit linear_standalone_eligible linear_shared_eligible restricted_native_first native_exact_first native_exact_batch native_gcd_hex mixed_first mixed_batch mixed_gcd_hex saved_candidates mixed_witness_linear mixed_witness_native mixed_dependencies_examined native_full_rank linear_full_rank union_full_rank linear_rank_increment added_nullity shared_dimension'.split())
        w.writerows(results)


if __name__=='__main__':main()
