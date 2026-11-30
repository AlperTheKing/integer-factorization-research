"""Generate, freeze, time and independently check the sixth panel."""
from collections import Counter,defaultdict
import json
import math
import random
from statistics import mean,median
import sys
from unittest.mock import patch
import panel
from overlap_bench import OLD,NEW,block
from end_bench import PROVIDERS,METRICS
from study import HERE,FILES,A4,canon,read_rows,save_rows,sha,freeze

SEEDS=(2046221,2046287)
EARLIER=("discovery","confirmation","merge","end","overlap")
ARMS=((1,"routed","serial"),(1,"carry","serial"),(2,"routed","serial"),
      (2,"routed","overlap24"),(2,"carry","overlap24"))
PAIRS=((ARMS[2],ARMS[3]),(ARMS[0],ARMS[3]),(ARMS[1],ARMS[4]),
       (ARMS[4],ARMS[3]),(ARMS[1],ARMS[0]))

def generate():
    paths=[HERE/f"{phase}_inputs.tsv.gz" for phase in EARLIER]
    historical=[r for p in paths for r in read_rows(p)]
    def tails(rows):return [int(s.split("^")[0],16) for r in rows for s in r["factors"].split(",") if int(s.split("^")[0],16)>997]
    used_n={r["n_hex"] for r in historical};used_p=set(tails(historical));original=panel.proven_prime
    def fresh(bits,rng,cert,used):
        if not used: used.update(used_p)
        return original(bits,rng,cert,used)
    with patch.object(panel,"SEEDS",{"replication":SEEDS}),patch.object(panel,"proven_prime",fresh):
        panel.generate()
    path=HERE/"replication_inputs.tsv.gz";cases=read_rows(path);ps=tails(cases)
    assert len(used_n)==1000 and len(used_p)==750 and len(set(ps))==len(ps)==150
    assert not used_p.intersection(ps) and not used_n.intersection({r["n_hex"] for r in cases})
    assert len(cases)==len({r["n_hex"] for r in cases})==200
    assert Counter(r["role"] for r in cases)=={"formal":160,"warm":40}
    freeze(HERE/"replication_panel.json",dict(seeds=SEEDS,formal=160,warm=40,large_primes=150,
            prior_moduli=len(used_n),prior_large_primes=len(used_p),corpus=sha(path.read_bytes()),
            prior={p.name:sha(p.read_bytes()) for p in paths},
            pari=sha(panel.PARI.read_bytes()),generator=sha((HERE/"panel.py").read_bytes()),
            protocol=sha((HERE/"replication_protocol.md").read_bytes())))

def pins():
    last=json.loads((HERE/"overlap_pins.json").read_text())["sha256"]
    paths=[OLD,NEW,A4,FILES["ref"],FILES["kernel"],PROVIDERS["routed"][1]]
    fs={p.name:sha(p.read_bytes()) for p in paths}
    assert all(last[k]==v for k,v in fs.items())
    sources=("replication.py","replication_protocol.md","replication_inputs.tsv.gz","replication_panel.json",
             "overlap_pins.json","a4_overlap_build.json","a4_overlap_check.json",
             "overlap_bench.py","end_bench.py","study.py","panel.py")
    return dict(binary_sha256=fs,source_sha256={p:sha((HERE/p).read_bytes()) for p in sources},
                arms=ARMS,pairs=PAIRS)

def measure():
    assert json.loads((HERE/"replication_pins.json").read_text())==json.loads(json.dumps(pins()))
    cases=read_rows(HERE/"replication_inputs.tsv.gz");calls=[];blocks=[]
    for rep in range(5):
        mo=random.Random(f"replicate-overlap/method/{rep}");io=random.Random(f"replicate-overlap/input/{rep}")
        order=list(ARMS);mo.shuffle(order)
        warm=[r for r in cases if r["role"]=="warm"];formal=[r for r in cases if r["role"]=="formal"]
        io.shuffle(warm);io.shuffle(formal)
        for cap,method,policy in order:
            rs,b,_=block(warm+formal,rep,cap,method,policy,False)
            calls.extend(rs);blocks.append(b)
        print("Replication rotation",rep+1,"complete",flush=True)
    save_rows(HERE/"replication_calls.tsv.gz",calls);save_rows(HERE/"replication_blocks.tsv",blocks)

def desc(arm):return "/".join(map(str,arm))

def analyze():
    cases={r["id"]:r for r in read_rows(HERE/"replication_inputs.tsv.gz")}
    rows=read_rows(HERE/"replication_calls.tsv.gz");blocks=read_rows(HERE/"replication_blocks.tsv")
    groups=defaultdict(list);seen=defaultdict(dict);totals=Counter();hashes={}
    for i,r in cases.items():
        fs=[s.split("^") for s in r["factors"].split(",")]
        assert all(int(p,16)>1 and int(e)>0 for p,e in fs)
        assert math.prod(int(p,16)**int(e) for p,e in fs)==int(r["n_hex"],16)
        hashes[i]=sha(canon(r["factors"]).encode())
        if r["role"]=="formal":
            for cat in ("all",r["family"],r["bits"]):groups[cat].append(i)
    for r in rows:
        i=r["id"];a=int(r["workers"]),r["method"],r["policy"];rep=int(r["rep"])
        assert a in ARMS and rep not in seen[a,i] and hashes[i]==r["output_sha256"] and r["role"]==cases[i]["role"]
        bad=cases[i]["family"]=="composite-tail"
        assert int(r["calls"])==1+cases[i]["factors"].count(",")+bad and int(r["composite_rejections"])==bad
        assert int(r["wall"])>=sum(int(r[k]) for k in ("a4","extract","fallback")) and int(r["cpu"])>0
        seen[a,i][rep]=r
        for k,v in (("requests",1),("a4",int(r["calls"])),("rejected",int(bad))):
            totals[r["role"],k]+=v
    assert len(cases)==200 and len(rows)==5000 and len(blocks)==25 and len(seen)==len(ARMS)*len(cases)
    assert all(set(v)==set(range(5)) for v in seen.values()) and all(int(b["valid"])==200 for b in blocks)
    per={k:{m:median(int(r[m]) for r in v.values()) for m in METRICS} for k,v in seen.items()}
    summ=[];ratios=[]
    for group,ids in groups.items():
        strata=defaultdict(list)
        for j,i in enumerate(ids):strata[tuple(cases[i][t] for t in ("seed","bits","family"))].append(j)
        assert all(len(v)==4 for v in strata.values())
        rand=random.Random(f"replicate-overlap/bootstrap/{group}")
        draws=[[j for v in strata.values() for j in rand.choices(v,k=4)] for _ in range(5000)]
        for a in ARMS:
            cap,m,pol=a;bs=[b for b in blocks if (int(b["workers"]),b["method"],b["policy"])==a]
            assert {int(b["rep"]) for b in bs}==set(range(5)) and len(bs)==5
            summ.append(dict(group=group,workers=cap,method=m,policy=pol,inputs=len(ids),
                 **{x+"_us":round(mean(per[a,i][x] for i in ids)/1e3,5) for x in METRICS},
                 setup_us=round(median(int(b["setup_ns"]) for b in bs)/1e3,3),
                 peak_MiB=round(max(int(b["peak_rss"]) for b in bs)/2**20,5)))
        for a,b in PAIRS:
            for m in ("wall","cpu","a4"):
                x=[per[a,i][m] for i in ids];y=[per[b,i][m] for i in ids]
                boot=sorted(sum(x[j] for j in d)/sum(y[j] for j in d) for d in draws)
                ratios.append(dict(group=group,metric=m,reference=desc(a),candidate=desc(b),inputs=len(ids),
                     ratio=round(sum(x)/sum(y),6),lo=round(boot[124],6),hi=round(boot[4874],6),wins=sum(l>r for l,r in zip(x,y))))
    save_rows(HERE/"replication_summary.tsv",summ);save_rows(HERE/"replication_ratios.tsv",ratios)
    print(dict(totals));print([r for r in ratios if r["group"]=="all" and r["metric"]=="wall"])

if __name__=="__main__":
    {"generate":generate,"freeze":lambda:freeze(HERE/"replication_pins.json",pins()),"run":measure,"analysis":analyze}[sys.argv[1]]()
