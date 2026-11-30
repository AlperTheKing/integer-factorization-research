"""Freeze a two-budget direct multiplier search using finite-group sizes only."""
import argparse
from fractions import Fraction
import hashlib
import json
from math import gcd
import os
from pathlib import Path
import platform
import re
import subprocess
import sys

from valuation_build import FILTERS, generate as base_tables

HERE=Path(__file__).resolve().parent
BOUND=(1<<28)-1
WORD=(1<<32)-1
IMAGE_LIMIT=3072
BUDGETS=(1536,32768)
DEGREES=range(2,129)


def integer_list(line, start):
    return [int(x) for x in line.split(start,1)[1].split(']',1)[0].split(',') if x.strip()]


def decode(path):
    plans={}
    for line in path.read_text().splitlines():
        if not line.startswith('Wheel {'):
            continue
        degree,modulus=map(int,re.search(r'e:(\d+),.*?modulus:(\d+)',line).groups())
        plans[degree]=(modulus,tuple(integer_list(line,'primes:&[')),integer_list(line,'images:&['))
    assert len(plans)==126
    return plans


def choices(degree,modulus,images,primes):
    # Fewest candidate positions at the fixed 28-bit bound. Enumerate up to four
    # extra prime coordinates; a state with the same image size retains its
    # largest modulus. This is a deterministic heuristic, not a global optimum.
    start=(len(images),modulus,())
    best=start
    def priority(state):
        h,m,qs=state
        return (h*((BOUND+m-1)//m), h, len(qs), -m, qs)
    keep={len(images):start}
    for q in FILTERS:
        if q in primes or modulus*q>WORD:
            continue
        index=gcd(q-1,degree)
        if index<2:
            continue
        hh=(q-1)//index
        if len(images)*hh>IMAGE_LIMIT:
            continue
        changed={}
        for h,m,qs in keep.values():
            hm,mm=h*hh,m*q
            if m>=BOUND or len(qs)>=4 or hm>IMAGE_LIMIT or mm>WORD:
                continue
            new=(hm,mm,qs+(q,))
            if priority(new)<priority(best):
                best=new
            if mm<BOUND and mm>max(keep.get(hm,(0,0,()))[1], changed.get(hm,(0,0,()))[1]):
                changed[hm]=new
        keep.update(changed)
    return best


def plan(base):
    result={}
    for e in DEGREES:
        m,ps,img=base.get(e,(1,(),[0]))
        h,mod,more=choices(e,m,img,ps)
        steps=h*((BOUND+mod-1)//mod)
        result[e]=dict(degree=e,base_mod=m,extra=list(more),count=h,modulus=mod,steps=steps)
    return result


def select(plans,budget):
    remaining=set(DEGREES)
    selected=[]
    cost=0
    while remaining:
        candidates=[]
        for e,w in plans.items():
            fee=w['steps']+12
            if cost+fee>budget:
                continue
            gain=sum(k%e==0 for k in remaining)
            if gain:
                candidates.append((Fraction(fee,gain),fee,e))
        if not candidates:
            break
        _,fee,e=min(candidates)
        cost+=fee
        selected.append(e)
        remaining={k for k in remaining if k%e}
    return selected


def expand(e,base,extra):
    m,ps,image=base.get(e,(1,(),[0]))
    for q in extra:
        residues={pow(x,e,q) for x in range(1,q)}
        inv=pow(m,-1,q)
        image=[a+m*((b-a)*inv%q) for a in image for b in residues]
        m*=q;ps=ps+(q,)
    return m,ps, sorted(image)


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def build(out,source,only=False):
    if not source.is_file():
        source.parent.mkdir(parents=True,exist_ok=True)
        base_tables(source)
    expected=json.loads((HERE/"valuation_build.json").read_text())["wheel_source_sha"]
    if sha(source)!=expected:
        raise ValueError("base tables differ from published generation")
    base=decode(source);plans=plan(base)
    schedules=[select(plans,b) for b in BUDGETS]
    meta=[]
    for es in schedules:
        coverage=[k for k in DEGREES if any(k%e==0 for e in es)]
        meta.append(dict(degrees=es,covered=coverage,visits=sum(plans[e]['steps'] for e in es),
                         charge=sum(plans[e]['steps']+12 for e in es)))
    if only:
        for b,item in zip(BUDGETS,meta):
            print(b,len(item['degrees']),len(item['covered']),item['visits'],item['charge'])
        return
    indices=sorted(set().union(*schedules))
    wheels=[]
    for e in indices:
        mod,primes,images=expand(e,base,plans[e]['extra'])
        steps=plans[e]['steps']
        assert mod==plans[e]['modulus'] and len(images)==plans[e]['count']
        assert len(set(images))==len(images) and len(images)*((BOUND+mod-1)//mod)==steps
        # Cheap wheels cost fewer candidate divisions than three extra reductions.
        nfilters=0 if steps<=8 else 1 if steps<=32 else 2 if steps<=128 else 3
        qs=sorted((p for p in FILTERS if p not in primes and gcd(e,p-1)>1),
                  key=lambda p:(-gcd(p-1,e),p))[:nfilters]
        wheels.append(dict(e=e,mod=mod,primes=primes,images=images,qs=qs))
    table=out/"broad_tables.rs"
    payload=0
    keys=sorted({(q,gcd(q-1,w['e'])) for w in wheels for q in w['qs']})
    with table.open("w") as f:
        for q,h in keys:
            colors=[pow(x,(q-1)//h,q) for x in range(q)]
            f.write(f"static C_{q}_{h}: [u16; {q}] = {colors};\n")
            payload+=2*q
        f.write("static WHEELS: &[Wheel] = &[\n")
        for w in wheels:
            e=w['e'];m=w['mod'];ps=list(w['primes']);img=w['images']
            filters=",".join(f"Filter {{ prime:{p}, colors:&C_{p}_{gcd(p-1,e)} }}" for p in w['qs'])
            f.write(f"Wheel {{ e:{e}, modulus:{m}, primes:&{ps}, image:&{img}, filters:&[{filters}] }},\n")
            payload+=4*(len(ps)+len(img))
        f.write("];\n")
        for i,es in enumerate(schedules):
            rules=[]
            sources=[]
            def slot(m):
                for j,p in enumerate(sources):
                    if p%m==0:
                        return j
                choices=[(m//gcd(p,m),j) for j,p in enumerate(sources)
                         if p*(m//gcd(p,m))<1<<64]
                if choices:
                    scale,j=min(choices)
                    sources[j]*=scale
                else:
                    j=len(sources);sources.append(m)
                return j
            for e in es:
                k=indices.index(e);w=wheels[k]
                first=slot(w['mod'])
                extra=[slot(p) for p in w['qs']]
                extra += [0]*(3-len(extra))
                rules.append((k,first,extra))
            assert len(sources)<256
            for k,j,ext in rules:
                w=wheels[k]
                assert sources[j]%w['mod']==0 and all(sources[x]%q==0 for x,q in zip(ext,w['qs']))
            f.write(f"static WORDS{i}: &[u64] = &{sources};\n")
            f.write(f"static MODE{i}: &[Rule] = &[\n")
            for k,j,ext in rules:
                f.write(f"Rule {{ wheel:{k}, source:{j}, extra:{ext} }},\n")
            f.write("];\n")
            meta[i]['max_big_reductions']=len(sources)
    (out/"algebra.json").write_text(json.dumps(dict(plans=plans,schedules=meta),indent=2)+"\n")
    return dict(budget=list(BUDGETS),array_bytes=payload,source_table=sha(table),
                base_table=expected,algebra_sha=sha(out/"algebra.json"),
                schedules=meta)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,default=Path('/tmp').resolve()/'factor-power-sequence')
    p.add_argument("--valuation-tables",type=Path,default=Path('/tmp').resolve()/'power-sequence/valuation_tables.rs')
    p.add_argument("--gmp-lib",type=Path,default=Path(os.getenv("GMP_LIB","/opt/homebrew/opt/gmp/lib")))
    p.add_argument("--counts",action="store_true")
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    meta=build(a.out,a.valuation_tables,a.counts)
    if not a.counts:
        ext="dylib" if platform.system()=="Darwin" else "so"
        lib=a.out/f"libbroad.{ext}"
        cmd=["rustc","--edition=2021","--crate-type=cdylib","-C","opt-level=3","-C","panic=abort",
             "-C","target-cpu=generic","-C","no-vectorize-loops","-C","no-vectorize-slp",
             "-L","native="+str(a.gmp_lib),str(HERE/"broad_image.rs"),"-o",str(lib)]
        subprocess.run(cmd,env={**os.environ,"BROAD_TABLES":str((a.out/"broad_tables.rs").resolve())},check=True)
        meta.update(command=cmd,compiler=subprocess.check_output(["rustc","-V"],text=True).strip(),
                    sha256={p.name:sha(p) for p in (lib,HERE/"broad_image.rs",Path(__file__),HERE/"valuation_build.py",
                                                      a.gmp_lib/f"libgmp.{ext}")})
        (HERE/"broad_image_build.json").write_text(json.dumps(meta,indent=2)+"\n")
        print(meta['array_bytes'],meta['sha256'][lib.name])
