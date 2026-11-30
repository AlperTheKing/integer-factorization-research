"""Record actual early decisions, post-stride SIQS and agreement with labelled complete outputs."""
from collections import Counter,defaultdict
from itertools import combinations
import json
import math
import os
from pathlib import Path
import subprocess
import sys

from fresh_ordinary import HERE,STAGES,SELECT,read_rows,save_rows,digest
from route_build import NATIVE,STRIDE,DEST
from stride_check import expected as stride_oracle
import compare

ARMS=("stock","skip","pm1","ecm","usual","operand","width")
NATIVE_ARMS=ARMS[:4]
SEED="42919"

def run(c,arm,original=False):
    family="native" if arm in NATIVE_ARMS else "stride"
    exe=(NATIVE if family=="native" else STRIDE)/"checked" if original else DEST/family
    mode=arm if family=="native" else "stock"
    env=dict(os.environ,RESIDUE_LIB=str(compare.RESIDUAL),PROBE_ROTATION_SEED=SEED,
             EARLY_FACTOR_MODE=mode,FACTOR_STRIDE=arm if family=="stride" else "off")
    p=subprocess.run([exe,"tifafull","1",compare.RUST,compare.A4],input="3\n"+c["n_hex"]+"\n",
                     env=env,text=True,capture_output=True,check=True,timeout=30)
    setup,warm,result,rss=p.stdout.splitlines()
    assert setup.startswith("setup\t") and rss.startswith("rss\t")
    compare.validate(warm.split("\t"),"3^1",1,3,"tifa")
    f=result.split("\t"); n=int(c["n_hex"],16)
    compare.validate(f,c["factors"],int(c["max_exponent"]),n,"tifa")
    labelled=[(int(k,16),int(e)) for k,e in (s.split("^") for s in f[8].split(","))]
    assert math.prod(k**e for k,e in labelled)==n
    events=[]
    for seq,line in enumerate(p.stderr.splitlines(),1):
        v=line.split("\t")
        tag=v[0]
        saturated=0
        if tag=="EARLY":
            policy,m,stage,curves,divisor=v[1:]
            x=int(m,16); limit=65<=x.bit_length()<=256
            assert int(policy)==(NATIVE_ARMS.index(mode) if limit else 0)
            d=0 if divisor=="-" else int(divisor,16)
            assert bool(d)==(stage in ("pm1","ecm"))
            assert d or stage in ("skipped","miss")
            assert stage!="skipped" or mode=="skip"
            assert (stage not in ("pm1","skipped")) or int(curves)==0
            attempt="prepass"; curves=int(curves)
        elif tag=="STRIDE":
            assert arm not in NATIVE_ARMS
            m,hit,divisor=v[1:]; x=int(m,16)
            assert 128<=x.bit_length()<=256 and int(hit) in (0,1)
            d=int(divisor) if int(hit) else 0
            assert d or int(divisor)==x
            expected,saturated=stride_oracle(x,ARMS.index(arm)-3)
            assert d==expected
            stage="hit" if d else "miss";attempt="stride";curves=0
        elif tag=="SIEVE_ENTRY":
            assert not original and len(v)==2
            x=int(v[1],16);d=0;curves=0;stage="entry";attempt="siqs"
        else:raise ValueError(line)
        assert x>1 and n%x==0 and (not d or 1<d<x and x%d==0)
        events.append(dict(id=c["id"],panel=c["panel"],arm=arm,sequence=seq,attempt=attempt,
                           operand_hex=f"{x:x}",operand_bits=x.bit_length(),outcome=stage,curves=curves,
                           divisor_hex=f"{d:x}" if d else "-",divisor_bits=d.bit_length(),oracle_saturated_products=saturated))
    return events,dict(id=c["id"],panel=c["panel"],arm=arm,n_hex=c["n_hex"],bits=c["bits"],
                       prepass_calls=sum(e["attempt"]=="prepass" for e in events),
                       pm1_hits=sum(e["outcome"]=="pm1" for e in events),
                       ecm_hits=sum(e["outcome"]=="ecm" for e in events),
                       ecm_curves=sum(e["curves"] for e in events),
                       stride_calls=sum(e["attempt"]=="stride" for e in events),
                       stride_hits=sum(e["attempt"]=="stride" and e["outcome"]=="hit" for e in events),
                       siqs_calls=sum(e["attempt"]=="siqs" for e in events),
                       a4_calls=int(f[7]),pari_fallbacks=int(f[14]),factors=f[8])

def filtered(events,family):
    keep="prepass" if family=="native" else "stride"
    return [{k:v for k,v in e.items() if k!="sequence"} for e in events if e["attempt"]==keep]

def anchored():
    # Validate the added trace against the two pre-existing checked services.
    old=read_rows(STAGES/"confirmation_inputs.tsv.gz")
    old=[dict(r,panel=r["id"][0]) for r in old if r["id"] in ("o-192-0","o-204-5")]
    for r in old:
        for a in ARMS:
            family="native" if a in NATIVE_ARMS else "stride"
            obs,c=run(r,a)
            orig,d=run(r,a,True)
            assert filtered(obs,family)==filtered(orig,family)
            assert c["factors"]==d["factors"] and c["a4_calls"]==d["a4_calls"]
    return len(ARMS)*len(old)

def main():
    receipt=json.loads((HERE/"route_build.json").read_text())
    assert all(digest(Path(p))==h for p,h in receipt["sha256"].items())
    checked=anchored()
    inputs=read_rows(HERE/"inputs.tsv.gz")
    assert len(inputs)==len({c["id"] for c in inputs})==96
    events=[];cases=[]
    for c in inputs:
        for a in ARMS:
            e,z=run(c,a)
            events.extend(e);cases.append(z)
    summaries=[];overlaps=[];input_overlaps=[]
    for group in ("uv","wx","uvwx"):
        ee=[e for e in events if e["panel"] in group]
        cc=[c for c in cases if c["panel"] in group]
        for a in ARMS:
            cohort=[c for c in cc if c["arm"]==a]
            assert len(cohort) in (32,64,96)
            summary=dict(panels=group,arm=a,inputs=len(cohort),with_siqs=sum(bool(c["siqs_calls"]) for c in cohort),
                         with_stride_hit=sum(bool(c["stride_hits"]) for c in cohort))
            for k in ("prepass_calls","pm1_hits","ecm_hits","ecm_curves","stride_calls","stride_hits","siqs_calls",
                      "a4_calls","pari_fallbacks"):
                summary[k]=sum(c[k] for c in cohort)
            summaries.append(summary)
        hit_ids={a:{c["id"] for c in cc if c["arm"]==a and (
                   c["pm1_hits"]+c["ecm_hits"] if a in NATIVE_ARMS else c["stride_hits"])} for a in ARMS}
        all_ids={c["id"] for c in cc}
        for aa,bb in combinations(ARMS,2):
            pa,pb=hit_ids[aa],hit_ids[bb]
            input_overlaps.append(dict(panels=group,arm_a=aa,arm_b=bb,all_inputs=len(all_ids),
                both=len(pa&pb),only_a=len(pa-pb),only_b=len(pb-pa),neither=len(all_ids-(pa|pb))))
            if aa in NATIVE_ARMS and bb in NATIVE_ARMS:kind="prepass"
            elif aa not in NATIVE_ARMS and bb not in NATIVE_ARMS:kind="stride"
            else:continue
            def by(a):
                d=defaultdict(list)
                for e in ee:
                    if e["arm"]==a and e["attempt"]==kind:d[(e["id"],e["operand_hex"])].append(e)
                return d
            ma,mb=by(aa),by(bb)
            # Match recurrent identical operands by occurrence, using min(countA,countB).
            ua=ub=both=onlya=onlyb=neither=same=0
            for operand in sorted(ma.keys()|mb.keys()):
                a,b=ma[operand],mb[operand]
                ua+=max(0,len(a)-len(b));ub+=max(0,len(b)-len(a))
                for x,y in zip(a,b):
                    ha=x["divisor_hex"]!="-";hb=y["divisor_hex"]!="-"
                    if ha and hb:both+=1;same+=x["divisor_hex"]==y["divisor_hex"]
                    elif ha:onlya+=1
                    elif hb:onlyb+=1
                    else:neither+=1
            overlaps.append(dict(panels=group,kind=kind,arm_a=aa,arm_b=bb,shared=both+onlya+onlyb+neither,both=both,
                                 same_divisor=same,only_a=onlya,only_b=onlyb,neither=neither,
                                 unmatched_operands_a=ua,unmatched_operands_b=ub))
    save_rows(HERE/"route_events.tsv.gz",events)
    save_rows(HERE/"route_cases.tsv.gz",cases)
    save_rows(HERE/"route_totals.tsv",summaries)
    save_rows(HERE/"route_overlap.tsv",overlaps)
    save_rows(HERE/"route_input_overlap.tsv",input_overlaps)
    data=dict(seed=SEED,inputs=len(inputs),outputs=len(cases),old_trace_matches=checked,events=len(events),
              a4=sum(c["a4_calls"] for c in cases),fallbacks=sum(c["pari_fallbacks"] for c in cases),
              sha256={p.name:digest(p) for p in [HERE/n for n in ("route_audit.py","route_build.json","inputs.tsv.gz",
                      "route_events.tsv.gz","route_cases.tsv.gz","route_totals.tsv","route_overlap.tsv","route_input_overlap.tsv")]})
    (HERE/"route_audit.json").write_text(json.dumps(data,indent=2)+"\n")
    print(data)

if __name__=="__main__":main()
