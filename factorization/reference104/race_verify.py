"""Independent checks of single-input concurrency experiments on synthetic semiprimes."""
import argparse
from collections import Counter, defaultdict
import csv
import ctypes
import gzip
import hashlib
import json
from pathlib import Path
import random
from statistics import mean, median

WIDTHS = (96,112,128)
SHAPES = ("p20","p26","p32","balanced")
PRIMARY_SEEDS = {"a":719821,"b":719839,"warm":719851}
PRIMARY_THREADS = {"general":1,"long":1,"sieve":1,"serial":1,"race":2,"sieve2":2,"long2":2,
                   "stock1":1,"stock2":2,"stock4":4,"retained1":1,"retained2":2,"retained4":4,
                   "msiqs1":1,"msiqs4":3,"flint2":2}
JOIN_SEEDS = {"c":719863,"d":719893,"warm":719897}
JOIN_NEW = {"donate","donate_sieve","prior_switch","donor_switch"}
JOIN_NATIVE = JOIN_NEW | {"race","serial","sieve2","long2"}
JOIN_THREADS = {**{a:2 for a in JOIN_NEW}, **{a:PRIMARY_THREADS[a] for a in (
    "race","serial","sieve2","long2","retained1","retained2","retained4","stock2","stock4","msiqs4","flint2")}}
COUNTERS = ("rounds","submitted","completed","withdrawn","main_fills","helper_fills","main_rows","helper_rows")
PRIMARY_NATIVE = {"general","long","sieve","serial","race","sieve2","long2"}


def table(path):
    op = gzip.open if path.suffix == ".gz" else open
    with op(path,"rt") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def check(condition, message):
    if not condition:
        raise ValueError(message)


def certify(label_strings, library):
    """Use the exact FLINT test independently of the PARI generation step."""
    dll = ctypes.CDLL(str(library))
    ptr = ctypes.POINTER(ctypes.c_long)
    for name in ("fmpz_init","fmpz_clear","fmpz_is_prime"):
        getattr(dll,name).argtypes = [ptr]
    dll.fmpz_init.restype = dll.fmpz_clear.restype = None
    dll.fmpz_is_prime.restype = ctypes.c_int
    dll.fmpz_set_str.argtypes = [ptr,ctypes.c_char_p,ctypes.c_int]
    dll.fmpz_set_str.restype = ctypes.c_int
    value = ctypes.c_long()
    ref = ctypes.byref(value)
    dll.fmpz_init(ref)
    try:
        for text in sorted(set(label_strings)):
            check(dll.fmpz_set_str(ref,text.encode(),16)==0 and dll.fmpz_is_prime(ref)==1,
                  f"composite or invalid reference prime {text}")
    finally:
        dll.fmpz_clear(ref)


def panel(rows, seeds, library, per_cell):
    labels = {}
    coordinates = set()
    factors = set()
    for r in rows:
        p,q,n = (int(r[k],16) for k in ("p_hex","q_hex","n_hex"))
        bits = int(r["bits"])
        shape = r["shape"]
        k = (r["panel"],bits,shape,int(r["idx"]))
        check(k not in coordinates and n not in labels, f"duplicate case {k}")
        check(int(r["seed"]) == seeds[k[0]], "panel seed mismatch")
        check(shape in SHAPES and bits in WIDTHS, f"unexpected shape or width {k}")
        small = bits//2 if shape == "balanced" else int(shape[1:])
        check(1<p<q and p*q==n and n.bit_length()==bits and p.bit_length()==small
              and q.bit_length()==bits-small, f"factor pair or geometry fails at {k}")
        coordinates.add(k)
        labels[n] = r
        factors.update((r["p_hex"],r["q_hex"]))
    expected = {(group,w,s,i) for group in seeds for w in WIDTHS for s in SHAPES
                for i in range(1 if group=="warm" else per_cell)}
    check(coordinates==expected,"incomplete or unexpected panel coordinates")
    certify(factors, library)
    return labels


def same_number(named, computed, digits):
    check(abs(float(named)-computed) <= (0.5 + 1e-7)*10**(-digits),
          f"published value {named} differs from {computed}")


def check_join_call(row, label):
    arm = row["arm"]
    bits = int(label["bits"])
    expect = arm
    if arm == "prior_switch":
        expect = "old_race" if bits<=112 else "general2"
    elif arm == "donor_switch":
        expect = "old_race" if bits<=96 else "donate"
    check(row["policy"]==expect,"incorrect public-width dispatch")
    check((row["p_hex"],row["q_hex"])==(label["p_hex"],label["q_hex"]),
          "recorded solver factor pair differs from certified input")
    if arm not in JOIN_NEW:
        check(all(not row[k] for k in COUNTERS),"unexpected donation counter")
        return
    counts = [int(row[k]) for k in COUNTERS]
    check(min(counts)>=0,"negative worker counter")
    if expect not in ("donate","donate_sieve"):
        check(not any(counts),"unused donation path reported work")
        return
    rounds,offered,done,withdrawn,main_fill,help_fill,main_rows,help_rows=counts
    check(rounds==offered==done+withdrawn,"invalid offer/retire totals")
    check(not help_fill or done>0,"sieve work without a completed offer")
    check(not help_rows or help_fill>0,"helper rows without helper sieving")
    check(not main_rows or main_fill>0,"caller rows without caller sieving")
    check(row["winner"]!="2" or (expect=="donate" and done==0),
          "curve winner also accepted an auxiliary sieve offer")


def verify_study(directory, library, join=False):
    seed_map=JOIN_SEEDS if join else PRIMARY_SEEDS
    threads=JOIN_THREADS if join else PRIMARY_THREADS
    native=JOIN_NATIVE if join else PRIMARY_NATIVE
    candidates=("donate","prior_switch","donor_switch") if join else ("race",)
    tag="race_join" if join else "race"
    def file(name):
        return directory/f"{tag}-{name}"
    inputs=file("inputs.tsv")
    manifest=json.loads(file("freeze.json").read_text())
    pins=[v for k,v in manifest["hashes"].items() if Path(k).name==inputs.name]
    check(pins==[hashlib.sha256(inputs.read_bytes()).hexdigest()],"published input hash mismatch")
    check(set(manifest["arms"])==set(threads),"unexpected arm list")
    labels=panel(table(inputs),seed_map,library,12 if join else 8)
    active={n for n,r in labels.items() if r["panel"]!="warm"}
    calls=table(file("calls.tsv.gz"))
    batches = defaultdict(lambda:defaultdict(list))
    by = defaultdict(dict)
    first_seen = {}
    for row in calls:
        n = int(row["n_hex"],16)
        a = row["arm"]
        i = int(row["rep"])
        check(n in active and a in threads and 0<=i<4,"foreign timed observation")
        label = labels[n]
        check(all(row[k]==label[k] for k in ("panel","bits","shape","idx")),
              f"samples misidentified {a},{n}")
        check(i not in by[a,n],"duplicate repetition")
        wall,cpu,api = (int(row[k]) for k in ("wall_ns","cpu_ns","api_threads"))
        check(wall>0 and cpu>=0 and api==threads[a],"clock or API worker cap mismatch")
        check(row["fallback"] in ("0","1"),"invalid completion status")
        if join: check_join_call(row,label)
        if a in native:
            win = row["winner"]
            check(win in ("1","2") and (win=="1" or a in ({"race","serial"} | (JOIN_NEW-{"donate_sieve"}))),
                  "unexpected winner for native policy")
            check(0<int(row["ready_ns"])<=wall,"result time outside call interval")
        else:
            check(not row["winner"] and not row["ready_ns"],"foreign winner on upstream library")
        first_seen.setdefault(n,None)
        by[a,n][i] = row
        batches[i,int(label["bits"])][a].append(n)
    for n in active:
        for a in threads:
            check(set(by[a,n])==set(range(4)),"missing call or repetition")
    check(len(by)==len(active)*len(threads),"unexpected input–arm combinations")

    usage = table(file("rss.tsv"))
    check(len(usage)==len(WIDTHS)*4*len(threads),"unexpected RSS row count")
    index="slot" if join else "block"
    for key,arms in batches.items():
        rep,bits = key
        records = [r for r in usage if int(r["rep"])==rep and int(r["bits"])==bits]
        ordered = [r["arm"] for r in sorted(records,key=lambda r:int(r[index]))]
        check(list(arms)==ordered and len(set(ordered))==len(threads),"incorrect RSS block order")
        check(sorted(int(r[index]) for r in records)==list(range(len(ordered))) and
              all(int(r["peak_bytes"])>0 for r in records),"missing process measurement")
        check(all(seq==arms[ordered[0]] for seq in arms.values()),"different input order across arms")

    # Keep doubled medians integer exact, including half-nanosecond medians.
    def doubled_median(rs, key):
        values = sorted(int(r[key]) for r in rs.values())
        return values[1]+values[2]
    med = {field:{k:doubled_median(v,field) for k,v in by.items()} for field in ("wall_ns","cpu_ns")}
    scopes = {s:[n for n in first_seen if s=="all" or s in
                 (labels[n]["panel"],labels[n]["bits"],labels[n]["shape"])]
              for s in ("all",*(g for g in seed_map if g!="warm"),*map(str,WIDTHS),*SHAPES)}
    summary = table(file("summary.tsv"))
    seen = set()
    for r in summary:
        s,a = r["scope"],r["arm"]
        ns=scopes[s]
        check((s,a) not in seen,"duplicate summary entry")
        seen.add((s,a))
        check(int(r["inputs"])==len(ns) and int(r["calls" if join else "completed_calls"])==4*len(ns),"summary cardinality")
        for metric,col in [("wall_ns","wall_us"),("cpu_ns","cpu_us")]:
            same_number(r[col],sum(med[metric][a,n] for n in ns)/(2000*len(ns)),3)
        totals=Counter((q["winner"],q["fallback"]) for n in ns for q in by[a,n].values())
        check(int(r["ec_wins" if join else "curve_decisions"])==sum(v for (w,f),v in totals.items() if w=="2")
              and int(r["fallbacks"])==sum(v for (w,f),v in totals.items() if f=="1"),
              "wrong winner or fallback count")
        if join:
            allrows=[x for n in ns for x in by[a,n].values()]
            check(int(r["helped_calls"])==sum(int(x["helper_fills"] or 0)>0 for x in allrows) and
                  int(r["helper_rows"])==sum(int(x["helper_rows"] or 0) for x in allrows),
                  "wrong auxiliary work totals")
    check(seen=={(s,a) for s in scopes for a in threads},"summary incomplete")

    published=table(file("ratios.tsv"))
    refs={(r["scope"],r.get("candidate","race"),r["reference"]):r for r in published}
    check(len(refs)==len(published) and set(refs)=={(s,c,a) for s in scopes
          for c in candidates for a in threads if a!=c},"pairwise results incomplete")
    for scope,ns in scopes.items():
        strata=defaultdict(list)
        for n in ns:
            l=labels[n]
            strata[l["panel"],l["bits"],l["shape"]].append(n)
        # Replay the frozen stratified bootstrap from the exact integer records.
        rng=random.Random(733141 if join else 521819)
        draws=[[x for group in strata.values() for x in rng.choices(group,k=len(group))]
               for _ in range(2000)]
        totals={}
        samples={}
        for a in threads:
            values={n:med["wall_ns"][a,n] for n in ns}
            totals[a]=sum(values.values())
            samples[a]=[sum(map(values.__getitem__,sample)) for sample in draws]
        for c in candidates:
            for a in threads:
                if a==c: continue
                status=refs[scope,c,a]
                same_number(status["ratio"],totals[a]/totals[c],5)
                boot=sorted(x/y for x,y in zip(samples[a],samples[c]))
                same_number(status["lo95"],boot[49],5)
                same_number(status["hi95"],boot[1949],5)

    title="Confirmation" if join else "Primary"
    print(f"{title}: certified {len(labels)} labeled products, verified {len(calls)} calls, "
          f"{len(usage)} blocks, {len(summary)} means and {len(refs)} paired intervals.")
    for candidate in (("race","donate") if join else ("race",)):
        transitions=Counter()
        for n in active:
            serial=tuple(sorted({r["winner"] for r in by["serial",n].values()}))
            concurrent=tuple(sorted({r["winner"] for r in by[candidate,n].values()}))
            transitions[serial,concurrent]+=1
        print(f"serial-winner-set / {candidate}-winner-set (1=sieve; 2=curves):",sorted(transitions.items()))
        tails=[median(int(r["wall_ns"])-int(r["ready_ns"]) for r in by[candidate,n].values())
               for n in active]
        print(f"{candidate} mean per-input median post-ready time {mean(tails)/1000:.3f} us")
    compare=("donate","donate_sieve","prior_switch","donor_switch") if join else ()
    for a in (*compare,"race","serial","sieve2","long2","retained2","retained4"):
        us=[sum(med[k][a,n] for n in active)/(2000*len(active)) for k in ("wall_ns","cpu_ns")]
        print(f"{a}: wall {us[0]:.3f} us, process CPU {us[1]:.3f} us")
    if not join:
        print("Primary TSVs preserve completion status; returned factor strings were matched by the "
              "recording driver and discarded before writing the timed observations.")
    return set(labels)


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("primary",type=Path)
    ap.add_argument("--confirmation",type=Path)
    ap.add_argument("--flint",required=True,type=Path,help="FLINT shared library for exact primality checks")
    args=ap.parse_args()
    original=verify_study(args.primary,args.flint)
    if args.confirmation is not None:
        replica=verify_study(args.confirmation,args.flint,join=True)
        check(not original.intersection(replica),"reused input across experiments including warmups")
