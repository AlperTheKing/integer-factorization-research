"""Reconcile complete outputs with individual point ledgers and summarize paired costs."""
import argparse
from collections import Counter, defaultdict
import csv
from fractions import Fraction
from math import gcd,lcm
from pathlib import Path
from statistics import mean,median
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from cfrac104.bench_report import records,ratio_interval
from coverage import direct,ladder
from coverage_native_check import check_point,STAGES

DIRECT=('stock','classical','edwards1','edwards2')
MODES=('single','plain','same','opposite','distinct','fixed3','plain3','fixed4','plain4','table2','fixed2','suyama11')
METHODS=(*DIRECT,*(f'{m}-{B}' for B in (64,128) for m in MODES))
SUYAMA=Fraction(24389,1331)
FIRST=(5,Fraction(2))
RATIONAL=(5,Fraction(-24,5))
assert all(len({(r+((j+1)//2 if j%2 else -j//2))%28 for r in range(28)})==28 for j in range(28))
neighbors=Counter()
for rep in range(28):
 order=[(rep+((j+1)//2 if j%2 else -j//2))%28 for j in range(28)]
 assert set(order)==set(range(28))
 neighbors.update(zip(order,order[1:]))
assert len(neighbors)==28*27 and set(neighbors.values())=={1}


def symbol(d,p,q):
    def local(a,b):
        r=pow(a,(b-1)//2,b)
        return -1 if r==b-1 else r
    return local(d,p)*local(d,q)


def planned(mode,n,p,q):
    if mode=='suyama11':return [(11,SUYAMA)]
    second=(5,Fraction(3))
    if mode=='single':return [FIRST]
    if mode=='distinct':second=(9,Fraction(2))
    if mode in ('same','opposite'):
        wanted=1 if mode=='same' else -1
        xs=[x for x in range(3,32) if symbol(30*x*(x*x+5*x+1),p,q)==wanted]
        if not xs:return [FIRST]
        second=(5,Fraction(xs[0]))
    if mode in ('fixed2','fixed3','fixed4'):second=RATIONAL
    if mode=='table2':
        sec=next((u for d,u in ((-1,RATIONAL[1]),(2,Fraction(-3)),(3,Fraction(-2))) if symbol(d,p,q)<0),RATIONAL[1])
        second=(5,sec)
    out=[FIRST,second]
    if mode in ('fixed3','fixed4'):out.append((5,Fraction(-3)))
    if mode in ('plain3','plain4'):out.append((5,Fraction(4)))
    if mode=='fixed4':out.append((5,Fraction(-2)))
    if mode=='plain4':out.append((5,Fraction(5)))
    return out


def load_points(panel,paths):
    out={}
    for path in paths:
        for r in records(path):
            n=int(r['n_hex'],16);b=int(r['B1']);A=int(r['A']);x=Fraction(int(r['num']),int(r['den']))
            p,q=panel[n]
            assert int(r['p_hex'],16)==p and int(r['q_hex'],16)==q
            d=int(r['hit_hex'],16);stage=int(r['stage'])
            assert (d==0 and stage==0) or (d in (p,q) and stage in (1,2,3,4,5))
            key=(n,b,A,x)
            assert key not in out
            out[key]=(d,stage)
            if A==11:
                assert x==SUYAMA
                actual_A=-679442*pow(268279,-1,n)%n
                M=lcm(*range(1,b+1));a24=(actual_A+2)*pow(4,-1,n)%n
                event,ref=direct(n,actual_A,x,M)
                assert (ref,STAGES[event])==(d,stage)
                P=(x.numerator,x.denominator)
                if int(r['qvalid']):
                    Q=ladder(P,M,a24,n)
                    check_point(p,q,tuple(int(r[t],16) for t in ('qx_hex','qz_hex')),Q)
                    if int(r['svalid']):
                        S=ladder(Q,30,a24,n)
                        check_point(p,q,tuple(int(r[t],16) for t in ('sx_hex','sz_hex')),S)
    assert len(out)==132*2*35
    return out


def compare_for(method):
    if method in DIRECT:return 'classical'
    m,B=method.split('-')
    matched={'same':'plain','opposite':'plain','distinct':'plain','fixed3':'plain3',
             'fixed4':'plain4','table2':'fixed2','fixed2':'plain','suyama11':'single'}
    return matched[m]+'-'+B if m in matched else 'classical'


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for label in ('manifest','points','suyama','times'):ap.add_argument(label,type=Path)
    a=ap.parse_args()
    full=list(records(a.manifest))
    labeled={int(r['n_hex'],16):(int(r['p_hex'],16),int(r['q_hex'],16)) for r in full}
    assert len(labeled)==132 and {(int(r['seed']),int(r['id']),int(r['bits'])) for r in full}=={
        (s,i,72+i%33) for s in (105811,105823) for i in range(66)}
    points=load_points(labeled,[a.points,a.suyama])
    data={}
    for r in records(a.times):
        n=int(r['n_hex'],16);p,q=labeled[n];m=r['method']
        assert p*q==n and (p,q)==(int(r['p_hex'],16),int(r['q_hex'],16))
        assert m in METHODS and (n,m) not in data
        curves=int(r['legs']);d=int(r['hit_hex'],16);stage=int(r['stage'])
        if m not in DIRECT:
            mode,b=m.split('-');plan=planned(mode,n,p,q)
            for j,(A,x) in enumerate(plan,1):
                hit,expect=points[n,int(b),A,x]
                if hit:break
            assert (curves,d,stage)==(j,hit,expect),(m,n,r,plan)
            if j>=2:
                assert int(r['second_A'])==plan[1][0] and Fraction(int(r['second_num']),int(r['second_den']))==plan[1][1]
        elif m.startswith('edwards'):assert 1<=curves<=int(m[-1]) and (not d or d in (p,q))
        else:assert not d and not curves
        wall=[int(v) for v in r['wall_ns'].split(',')];cpu=[int(v) for v in r['cpu_ns'].split(',')]
        assert len(wall)==len(cpu)==28 and min(wall+cpu)>0
        data[n,m]=(median(wall)/1000,median(cpu)/1000,bool(d),curves,int(r['flint']))
    assert len(data)==132*28
    out=csv.writer(sys.stdout,delimiter='\t',lineterminator='\n')
    out.writerow('group method n wall_us cpu_us hits first later legs mpqs_calls flint_calls classic_ratio classic_lo classic_hi matched matched_ratio matched_lo matched_hi'.split())
    for group,ns in [('all',list(labeled)),*((str(s),[int(r['n_hex'],16) for r in full if int(r['seed'])==s]) for s in (105811,105823))]:
        for m in METHODS:
            vals=[data[n,m] for n in ns];wall,cpu,hits,legs,fl=zip(*vals)
            ratios=[];other=compare_for(m)
            for control in ('classical',other):
                base=[data[n,control][0] for n in ns];lo,hi=ratio_interval(base,wall)
                ratios.append([round(mean(base)/mean(wall),4),round(lo,4),round(hi,4)])
            first=sum(h and k==1 for h,k in zip(hits,legs))
            out.writerow([group,m,len(ns),round(mean(wall),3),round(mean(cpu),3),sum(hits),first,sum(hits)-first,
                          sum(legs),len(ns)-sum(hits),sum(fl),*ratios[0],other,*ratios[1]])


if __name__=='__main__':main()
