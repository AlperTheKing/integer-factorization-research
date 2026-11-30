"""Audit a public Jacobi bit on ordered native rows and a fixed incremental GF(2) basis."""
import argparse
import csv
from functools import cache
import hashlib
from math import gcd, isqrt
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
SQUARE = HERE.parent/'squarelift104'
sys.path.insert(0,str(SQUARE))
from odd_rows import manifest, read_cases
from dependency_budget import bit_positions, gf_basis, jacobi

ARCHIVE = SQUARE/'odd-rows.tsv.gz'
ARCHIVE_SHA = '01b9a5045f988270cb4c8f493b381b5aa440634495e6be381cbd13fb862e58ba'


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def primes(limit):
    sieve=bytearray([1])*(limit+1)
    for p in range(2,isqrt(limit)+1):
        if sieve[p]:
            sieve[p*p::p]=bytes((limit-p*p)//p+1)
    return [p for p in range(2,limit+1) if sieve[p]]


PRIMES=primes(65535)
COLUMN={p:i+1 for i,p in enumerate(PRIMES)}


def factor(n):
    out=[]
    for p in PRIMES:
        if p*p>n: break
        if n%p: continue
        e=0
        while n%p==0:
            n//=p
            e+=1
        out.append((p,e))
        if n==1: break
    if n>1:
        check(n in COLUMN,'factor beyond the supported archive prime bound')
        out.append((n,1))
    return out


def root(mask,rows,n):
    x,v=1,1
    for i in bit_positions(mask):
        u,w=rows[i]
        x=x*u%n
        v*=w
    check(v>0,'dependency sign')
    y=isqrt(v)
    check(y*y==v and (x*x-y*y)%n==0,'dependency square or congruence')
    g=gcd(x-y,n)
    check(g*gcd(x+y,n)==n,'complementary gcds')
    return x,y,g


def audit(n,rows,p,q):
    eligible=n%4==1
    qclass='3,3' if p%4==q%4==3 else '1,1' if eligible else '1,3'
    check(p*q==n and p!=q,'manifest')
    chi=cache(lambda a: jacobi(a,n))
    basis={}
    augmented={}
    first_rank_certificate=0
    masks=0
    tags=0
    events=[]
    for j,(u,v) in enumerate(rows):
        check((u*u-v)%n==0 and gcd(u*v,n)==1,'input relation/unit')
        fs=factor(abs(v))
        parity=int(v<0)
        for ell,e in fs:
            if e%2: parity |= 1<<COLUMN[ell]
        if eligible:
            E=sum(e for ell,e in fs if chi(ell)<0)
            check(E%2==0,'row character not even')
            # chi(-1)=1, so the signed native u can use the same cache as |u|.
            bit=(int(chi(abs(u))<0)+E//2)%2
            tags += bit
            masks |= bit<<j
        support=gf_basis(parity,1<<j,basis)
        if eligible:
            # Independent rank test: the extra coordinate is placed below all
            # parity columns. Provenance is deliberately absent in this basis.
            gf_basis((parity<<1)|bit,0,augmented)
            gap=len(augmented)-len(basis)
            check(gap in (0,1),'augmented column rank')
            if gap and not first_rank_certificate:
                first_rank_certificate=j+1
            if first_rank_certificate:
                check(gap==1,'lost rank certificate in a longer prefix')
        if not support:
            continue
        x,y,g=root(support,rows,n)
        proper=1<g<n
        detected=False
        if eligible:
            detected=(support&masks).bit_count()%2==1
            # An independently computed Jacobi symbol of X/Y, with the
            # positive integer square root and an inverse modulo N.
            z=(x*pow(y,-1,n))%n
            check(z*z%n==1 and chi(z)==(-1 if detected else 1),'root character mismatch')
            check((not detected or proper) and detected==(qclass=='3,3' and proper),
                  'local field criterion mismatch')
        events.append((j+1,support.bit_count(),proper,detected,g))
    proper_events=[e for e in events if e[2]]
    tagged_events=[e for e in events if e[3]]
    first=proper_events[0] if proper_events else None
    tag=tagged_events[0] if tagged_events else None
    if qclass=='3,3':
        check(first==tag,'first split moved in a Blum input')
    else:
        check(tag is None,'unexpected negative tag')
    before=events[:events.index(first)+1] if first else events
    selected=[tag] if tag else before
    first_row=first[0] if first else 0
    first_tag_row=tag[0] if tag else 0
    check(first_rank_certificate==first_tag_row,'augmented rank and tag disagree')
    return dict(prime_classes_mod4=qclass,rows=len(rows),eligible_rows=len(rows) if eligible else 0,
                tagged_rows=tags,rank=len(basis),dependencies=len(events),
                productive_dependencies=len(proper_events),negative_dependencies=len(tagged_events),
                first_split_row=first_row,first_negative_row=first_tag_row,
                first_augmented_rank_gain=first_rank_certificate,
                final_augmented_rank=len(augmented) if eligible else '',
                ordinary_trials=len(before),ordinary_row_visits=sum(e[1] for e in before),
                selected_trials=len(selected),selected_row_visits=sum(e[1] for e in selected),
                shortest_negative_basis_support=min((e[1] for e in tagged_events),default=0),
                winning_factor_hex=format(first[4],'x') if first else '0')


def controls():
    # Product of two individually negative nonsquares = 26^2. The Jacobi
    # of 5*8 is +1; the half-valuation correction is essential here.
    positive=audit(77,[(5,-52),(8,-13)],7,11)
    check(positive['first_negative_row']==2 and positive['winning_factor_hex']=='7','mixed positive')
    ordinary=audit(77,[(76,1)],7,11)
    check(ordinary['negative_dependencies']==ordinary['productive_dependencies']==0,'global minus one')
    invisible=audit(65,[(14,1)],5,13)
    check(invisible['productive_dependencies']==1 and invisible['negative_dependencies']==0,'invisible mixed')


def run(output):
    controls()
    check(hashlib.sha256(ARCHIVE.read_bytes()).hexdigest()==ARCHIVE_SHA,'source archive checksum')
    panels={name:manifest(name) for name in ('expanded','holdout','combined052')}
    expected=[(name,i,target) for name,items in panels.items() for i,target in enumerate(items)]
    outcomes=[]
    for (name,i,target),(panel,j,n,rows) in zip(expected,read_cases(ARCHIVE),strict=True):
        check((name,i,int(target['n_hex'],16))==(panel,j,n),'input ordering')
        p,q=(int(target[k],16) for k in ('p_hex','q_hex'))
        result=audit(n,rows,p,q)
        check(result['first_split_row']>0,'no productive prefix on a completed SIQS input')
        outcomes.append(dict(panel=name,case=i,n_hex=format(n,'x'),**result))
    for name in ('expanded','holdout'):
        with (HERE/f'dependency_budget-{name}.tsv').open() as f:
            for old,new in zip(csv.DictReader(f,delimiter='\t'),(r for r in outcomes if r['panel']==name),strict=True):
                check(old['n_hex']==new['n_hex'] and int(old['first_split_row'])==new['first_split_row'],
                      'earliest productive prefix differs from earlier observer')
    with output.open('w') as f:
        writer=csv.DictWriter(f,fieldnames=list(outcomes[0]),delimiter='\t',lineterminator='\n')
        writer.writeheader();writer.writerows(outcomes)
    keys=['rows','eligible_rows','tagged_rows','dependencies','productive_dependencies','negative_dependencies',
          'ordinary_trials','selected_trials','ordinary_row_visits','selected_row_visits',
          'shortest_negative_basis_support','first_negative_row']
    for key in ['all','1,1','3,3','1,3']:
        group=[r for r in outcomes if key=='all' or r['prime_classes_mod4']==key]
        print(key,'cases',len(group),'improved cases',sum(r['selected_trials']<r['ordinary_trials'] for r in group),
              {k:sum(r[k] for r in group) for k in keys})


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    run(parser.parse_args().output)
