"""Retrospective opportunity bounds from complete uniform factorizations and leaf traces."""
import csv
import gzip
import hashlib
import itertools
import json
from collections import defaultdict
from math import prod
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
STAGES = HERE.parent / "siqs_stages"
SELECTION = HERE.parent / "siqs_selection"
DISPATCH = HERE.parent / "power_dispatch"
GROUPS = ("op","qr","st","opqrst")
ZONES = (("no leaf",0,0),("through 19",1,19),("20-40",20,40),
         ("41-48",41,48),("49-56",49,56),("57-64",57,64),("65+",65,1000))


def read(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path,"rt",newline="") as f:
        return list(csv.DictReader(f,delimiter="\t"))


def write(name,rows):
    with (HERE/name).open("w",newline="") as f:
        writer = csv.DictWriter(f,fieldnames=list(rows[0]),delimiter="\t",lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def decode(s):
    parts = [(int(p,16),int(e)) for p,e in (v.split("^") for v in s.split(","))]
    assert all(p>=2 and e>=1 for p,e in parts) and sorted(dict(parts).items())==parts
    return parts


def leaf_factors(leaf,factors):
    remaining = leaf
    result = []
    for p,e in factors:
        for _ in range(e):
            if remaining % p == 0:
                result.append(p)
                remaining //= p
    assert prod(result)==leaf and remaining==1 and len(result)>=2
    return result


def source():
    input_paths = [STAGES/"confirmation_inputs.tsv.gz",SELECTION/"challenge_inputs.tsv.gz"]
    labels = {r["id"]:r for p in input_paths for r in read(p)}
    assert len(labels)==168 and len({r["n_hex"] for r in labels.values()})==168
    op_path = SELECTION/"router_op.tsv"
    op = defaultdict(list)
    for r in read(op_path):
        op[r["id"]].append(r)
    operands={}
    for i,rs in op.items():
        assert len(rs)==2 and {r["router_threshold"] for r in rs}=={"513","0"}
        assert len({(r["operand_hex"],r["entered"]) for r in rs})==1
        assert int(rs[0]["entered"]) in (0,1)
        operands[i]=rs[0]["operand_hex"]
    qr_path=SELECTION/"challenge_routes.tsv"
    for r in read(qr_path):
        assert r["id"] not in operands and int(r["leaf_entries"]) in (0,1)
        operands[r["id"]]=r["operand_hex"]
    times = defaultdict(list)
    times_paths = []
    for rot in range(4):
        p = STAGES/f"confirmation_{rot}.tsv.gz"
        times_paths.append(p)
        for r in read(p):
            if r["arm"]!="crossover":
                continue
            assert int(r["rot"])==rot and r["status"]=="ok"
            c=labels[r["id"]]
            assert r["digest"]==hashlib.sha256(c["factors"].encode()).hexdigest()
            times[r["id"]].append(int(r["external_ns"]))
        p = SELECTION/f"challenge_{rot}.tsv.gz"
        times_paths.append(p)
        for r in read(p):
            if r["arm"]!="router_513":
                continue
            assert int(r["rot"])==rot and r["status"]=="ok"
            assert r["vector"]==labels[r["id"]]["factors"]
            times[r["id"]].append(int(r["external_ns"]))
    assert set(times)==set(labels)==set(operands)
    cases=[]
    for i in sorted(labels):
        row=labels[i]; original=int(row["n_hex"],16)
        factors=decode(row["factors"])
        assert prod(p**e for p,e in factors)==original and original.bit_length()==int(row["bits"])
        operand=int(operands[i],16) if operands[i] else 0
        leaf = leaf_factors(operand,factors) if operand else []
        assert not leaf or original%operand==0
        assert len(times[i])==4
        cases.append(dict(id=i,bits=original.bit_length(),n_hex=row["n_hex"],
                          operand_hex=operands[i] or "-",operand_bits=operand.bit_length(),leaf_multiplicity=len(leaf),
                          leaf_factor_bits=",".join(str(p.bit_length()) for p in leaf) or "-",
                          smallest_leaf_factor_bits=min(leaf).bit_length() if leaf else 0,
                          original_contains_20_40=any(20<=p.bit_length()<=40 for p,_ in factors),
                          complete_ns=median(times[i])))
    return cases,[*input_paths,op_path,qr_path,*times_paths]


def summarize(cases):
    strata=[]
    gates=[]
    for g in GROUPS:
        population=[r for r in cases if r["id"][0] in g]
        total=sum(r["complete_ns"] for r in population)
        for label,lo,hi in ZONES:
            selected=[r for r in population if lo<=r["smallest_leaf_factor_bits"]<=hi]
            mass=sum(r["complete_ns"] for r in selected)
            strata.append(dict(panel=g,leaf_smallest_bits=label,requests=len(selected),population=len(population),
                               complete_ms=mass/1e6,total_complete_ms=total/1e6,share=mass/total,
                               best_case_ratio=total/(total-mass),
                               largest_request_ms=max((r["complete_ns"] for r in selected),default=0)/1e6))
        # Only the current operand's width would be available when deploying these gates.
        for entry_bits in (1,128,144,160,176,192):
            entered=[r for r in population if r["operand_bits"]>=entry_bits]
            for target in (40,48,56,64,80):
                affected=[r for r in entered if r["smallest_leaf_factor_bits"]<=target]
                mass=sum(r["complete_ns"] for r in affected)
                gates.append(dict(panel=g,minimum_operand_bits=entry_bits,largest_target_factor_bits=target,
                                  all_population=len(population),attempted_leaves=len(entered),possible_hits=len(affected),
                                  whole_ms_on_possible_hits=mass/1e6,
                                  overhead_allowance_us_per_attempt=(mass/len(entered)/1e3 if entered else 0),
                                  ideal_max_speed_ratio=total/(total-mass)))
    return strata,gates


def profile_kl():
    costs=[]
    for letter in "kl":
        traces=defaultdict(list)
        for r in read(DISPATCH/f"tifa_{letter}_profile_calls.tsv.gz"):
            if r["arm"]!="profile":continue
            assert r["status"]=="ok" and int(r["fallbacks"])==0
            traces[r["id"]].append(r)
        labels={r["id"]:r for r in read(DISPATCH/f"{letter}_inputs.tsv.gz") if r["role"]=="formal"}
        assert len(traces)==len(labels)==32
        for i,rs in traces.items():
            assert len(rs)==3
            r=sorted(rs,key=lambda x:int(x["native_ns"]))[1]
            has=any(20<=p.bit_length()<=40 for p,e in decode(labels[i]["factors"]))
            costs.append(dict(id=i,small=has,reach=int(r["siqs_calls"])>0,
                              **{k:int(r[k]) for k in ("native_ns","plan_ns","mont_ecm_ns","mont_pm1_ns","siqs_ns")}))
    table=[]
    for g in ("k","l","kl"):
        panel=[r for r in costs if r["id"][0] in g]
        total=sum(r["native_ns"] for r in panel)
        for small,reach in itertools.product((False,True),repeat=2):
            group=[r for r in panel if r["small"]==small and r["reach"]==reach]
            values={k:sum(r[k] for r in group) for k in ("native_ns","plan_ns","mont_ecm_ns","mont_pm1_ns","siqs_ns")}
            table.append(dict(panel=g,has_original_20_40=small,reached_siqs=reach,n=len(group),
                              **{k.replace("_ns","_ms"):v/1e6 for k,v in values.items()},
                              total_native_ms=total/1e6,
                              ecm_fraction_of_population=values["mont_ecm_ns"]/total))
    return table


def main():
    cases,files=source()
    strata,gates=summarize(cases)
    write("profile_cases.tsv",cases)
    write("profile_strata.tsv",strata)
    write("profile_allowance.tsv",gates)
    write("profile_stages.tsv",profile_kl())
    files += [p for g in "kl" for p in (DISPATCH/f"tifa_{g}_profile_calls.tsv.gz",DISPATCH/f"{g}_inputs.tsv.gz")]
    receipt=dict(inputs=len(cases),observed_leaves=sum(bool(r["operand_bits"]) for r in cases),
                 measurements=sum(4 for _ in cases),source_sha256={str(p.relative_to(HERE.parent)):digest(p) for p in files},
                 analysis_sha256=digest(Path(__file__)))
    (HERE/"profile_audit.json").write_text(json.dumps(receipt,indent=2)+"\n")


if __name__=="__main__":
    main()
