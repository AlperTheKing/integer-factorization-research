"""Independent signed family-score calculation and equal-exposure observational audit."""
import argparse
from collections import Counter,defaultdict
import csv
import gzip
import json
from itertools import groupby
from math import exp,isqrt,log,log1p,prod,sqrt
from pathlib import Path
from statistics import median

HERE=Path(__file__).resolve().parent
CAPTURE=HERE.parent/"two_lp"
T=.25


def read(path):
    with (gzip.open(path,"rt") if path.suffix==".gz" else path.open()) as f:
        yield from csv.DictReader(f,delimiter="\t")


def save(path,rows):
    with path.open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),delimiter="\t",lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def integral(f,lo,hi,n=128):
    step=(hi-lo)/n
    odd=sum(f(lo+i*step) for i in range(1,n,2))
    even=sum(f(lo+i*step) for i in range(2,n,2))
    return step/3*(f(lo)+f(hi)+4*odd+2*even)


def real_integral(a,sign,t=T):
    if sign<0: return integral(lambda u:(1+u*u)**(-t),0,a)
    # u=1±v^4 removes the integrable singularity at a positive real root.
    below=lambda v:4*v**(3-4*t)*(2-v**4)**(-t)
    if a<=1: return integral(below,(1-a)**.25,1)
    above=lambda v:4*v**(3-4*t)*(2+v**4)**(-t)
    return integral(below,0,1)+integral(above,0,(a-1)**.25)


def moment(a,sign,t=T):
    return a**(t-1)*real_integral(a,sign,t)


def optimal(sign):
    lo,hi=1.00000001,4.
    for _ in range(52):
        a=(lo+hi)/2
        derivative=a*abs(a*a-sign)**(-T)-(1-T)*real_integral(a,sign)
        if derivative>0: lo=a
        else: hi=a
    return (lo+hi)/2


def primes(maxp):
    ok=bytearray(b"\x01")*(maxp+1)
    for p in range(2,isqrt(maxp)+1):
        if ok[p]:
            ok[p*p::p]=bytes((maxp-p*p)//p+1)
    return [p for p in range(2,maxp+1) if ok[p]]


def factors(a,plist):
    found=[]
    for p in plist:
        if p*p>a: break
        if a%p==0:
            a//=p
            assert a%p
            found.append(p)
    if a>1: found.append(a)
    return found


def root_checks():
    tests=0
    for D,A,B in [(1,15,1),(31,15,1),(-29,15,1),(1,35,1),(-19,35,4)]:
        assert (B*B-D)%A==0
        for p in (3,5,7,11):
            if D%p==0: continue
            expected=1 if A%p==0 else 2 if pow(D%p,(p-1)//2,p)==1 else 0
            for j in range(1,4):
                modulus=p**j
                nroots=sum((A*x*x+2*B*x+(B*B-D)//A)%modulus==0 for x in range(modulus))
                assert nroots==expected
                tests+=1
    return tests


def build(polys):
    meta={r["n_hex"]:r for r in read(CAPTURE/"capture_streams.tsv")}
    plist=primes(max(int(r["fb_max"]) for r in meta.values()))
    counts=defaultdict(Counter)
    anchors=set()
    previous=None
    for row in read(CAPTURE/"capture_graph.tsv.gz"):
        h,j=row["n_hex"],int(row["poly"])
        if h!=previous: anchors.clear()
        previous=h
        a,b=int(row["lp1"]),int(row["lp2"])
        if a==b==1: counts[h,j]["smooth"]+=1
        elif a==1:
            counts[h,j]["single"]+=1
            if b in anchors: counts[h,j]["repeat_single"]+=1
            anchors.add(b)
        else: counts[h,j]["double"]+=1
    out=[]
    for h,stream in groupby(read(polys),key=lambda r:r["n_hex"]):
        n=int(h,16)
        k=int(meta[h]["signed_k"])
        sign=1 if k>0 else -1
        last_poly=int(meta[h]["poly_count"])
        for number,(ahex,members) in enumerate(groupby(stream,key=lambda r:r["A_hex"]),1):
            members=list(members)
            row=members[0]
            A=int(ahex,16); DA=int(row["DA_hex"],16)
            d=DA//A
            M=int(row["sieve_length"])//2
            fs=factors(A,plist)
            assert d in (1,2) and len(set(fs))==len(fs) and all(p>2 and k*n%p and pow(k*n%p,(p-1)//2,p)==1 for p in fs)
            expected=1<<(len(fs)-1)
            stats=Counter()
            delta=0
            for member in members:
                j=int(member["poly"])
                assert int(member["b_index"])==j-int(row["poly"]) and int(member["DA_hex"],16)==DA
                stats.update(counts[h,j])
                delta=max(delta,abs(int(member["B_hex"],16)/(DA*M)))
            last=j==last_poly
            assert len(members)==expected or last
            a=DA*M/sqrt(abs(k)*n)
            local=-sum(log1p((p**T-1)/(p-1)) for p in fs)
            hscore=log(moment(a,sign))
            out.append(dict(bits=int(meta[h]["bits"]),n_hex=h,k=k,family=number,q=len(fs),poly_d=d,A_hex=ahex,
                            prime_factors=",".join(map(str,fs)),real_a=a,relative_target=a/sqrt(2),
                            max_offset=delta,local_log=local,real_log=hscore,combined_log=local+hscore,
                            full_family=int(len(members)==expected),terminal=int(last),polys=len(members),
                            smooth=stats["smooth"],single=stats["single"],double=stats["double"],
                            projected_one=stats["smooth"]+stats["repeat_single"]))
    return out


def comparisons(records):
    summaries=[]
    for field in ("combined_log","local_log","real_log"):
        by_input=defaultdict(dict)
        for n,group in groupby(records,key=lambda r:r["n_hex"]):
            g=[r for r in group if not r["terminal"]]
            assert all(r["full_family"] for r in g) and len({r["polys"] for r in g})==1
            g.sort(key=lambda r:r[field])
            q=len(g)//4
            assert q>=2
            for side,selection in (("lo",g[:q]),("hi",g[-q:])):
                c=Counter()
                for r in selection:
                    for key in ("smooth","single","double","projected_one","polys"): c[key]+=r[key]
                    c["families"]+=1
                    c["logscore"]+=r[field]
                by_input[n][side]=c
        for key in ("smooth","single","double","projected_one"):
            high=sum(d["hi"][key] for d in by_input.values())
            low=sum(d["lo"][key] for d in by_input.values())
            summaries.append(dict(score=field,metric=key,inputs=len(by_input),families_per_side=sum(d["lo"]["families"] for d in by_input.values()),
                    polys_per_side=sum(d["lo"]["polys"] for d in by_input.values()),high=high,low=low,high_over_low=high/low,
                    high_more_inputs=sum(d["hi"][key]>d["lo"][key] for d in by_input.values()),
                    median_predicted_score_ratio=median(exp(d["hi"]["logscore"]/d["hi"]["families"]-d["lo"]["logscore"]/d["lo"]["families"]) for d in by_input.values())))
    return summaries


def parity(records):
    by_mod=defaultdict(list)
    for r in records:
        by_mod[r["n_hex"]].append(r)
    for h,relations in groupby(read(CAPTURE/"capture_graph.tsv.gz"),key=lambda r:r["n_hex"]):
        families=iter(by_mod[h])
        end=0
        for row in relations:
            while int(row["poly"])>end:
                family=next(families)
                end+=family["polys"]
                chosen={int(p) for p in family["prime_factors"].split(",")}
                family.update(accepted=0,all_A_primes_odd=0,selected_even_entries=0,
                              predicted_all_odd=prod(p/(p+1) for p in chosen))
            present={int(s.split("^")[0]) for s in row["factors"].split(",") if int(s.split("^")[1])%2}
            exceptions=len(chosen-present)
            family["accepted"]+=1
            family["all_A_primes_odd"]+=exceptions==0
            family["selected_even_entries"]+=exceptions
    assert all(r["accepted"]==r["smooth"]+r["single"]+r["double"] for r in records)


def native_checks(path):
    with gzip.open(path,"rt") as f:
        traces=json.load(f)
    out=[]
    for trace in traces:
        if trace["cap"]!=1: continue
        ratios=[];local=[];logs=[]
        for family in trace["families"]:
            fs=family["prime_factors"]
            A=int(family["A_hex"],16)
            assert A==prod(fs) and len(fs)==len(set(fs))==trace["q"]
            ratios.append(A/int(family["target_hex"],16))
            logs.append(sum(log(p)/(p-1) for p in fs))
            local.append(sum(log1p((p**T-1)/(p-1)) for p in fs))
        out.append(dict(bits=int(trace["n_hex"],16).bit_length(),n_hex=trace["n_hex"],q=trace["q"],
                        families=len(local),mean_relative_target=sum(ratios)/len(local),
                        mean_log_loss=sum(logs)/len(local),mean_quarter_loss=sum(local)/len(local)))
    baseline={r["n_hex"]:r["mean_quarter_loss"] for r in out if r["q"]==9}
    for r in out:
        r["moment_over_q9"]=exp(baseline[r["n_hex"]]-r["mean_quarter_loss"])
    return out


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--polys",type=Path)
    ap.add_argument("--native-families",type=Path)
    args=ap.parse_args()
    print("exact modular root fixtures",root_checks())
    for sign in (1,-1):
        a=optimal(sign)
        print(sign,a,a/sqrt(2),moment(a,sign)/moment(sqrt(2),sign))
    if args.polys:
        records=build(args.polys)
        parity(records)
        stats=comparisons(records)
        save(HERE/"theory_families.tsv",records)
        save(HERE/"theory_comparison.tsv",stats)
        print("families",len(records),"complete",sum(r["full_family"] for r in records),"largest relative displacement",max(r["max_offset"] for r in records))
        print(stats[0])
    if args.native_families:
        native=native_checks(args.native_families)
        save(HERE/"theory_q.tsv",native)
        for q,group in groupby(sorted(native,key=lambda r:r["q"]),key=lambda r:r["q"]):
            cases=list(group)
            print(q,sum(r["moment_over_q9"] for r in cases)/len(cases))
