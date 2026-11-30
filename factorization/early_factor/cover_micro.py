"""Matched scalar stage benchmark and conventional native p-1 controls."""
from collections import defaultdict
import json,random,subprocess,sys
from statistics import median
from primitive_build import DEST,HERE,OUT,ident
from fresh_ordinary import freeze,read_rows,save_rows

CLOCK=DEST/"stage_clock"
MODES=("dense65","denseN","primitive65","primitiveN","scaled65","scaledN","primes65","paired65","paired_short65","mont_equal","mont_native")
PINS=HERE/"cover_clock_pins.json"
def sample():
    rows=read_rows(HERE/"profile_cases.tsv")
    return {r["id"]:r["operand_hex"] for r in rows if 128<=int(r["operand_bits"])<=256}

def manifest():
    paths=(HERE/"cover_clock.c",HERE/"cover_micro.py",HERE/"cover_protocol.md",HERE/"profile_cases.tsv",
           HERE/"primitive_build.json",CLOCK,DEST/"libcover.dylib",OUT/"combined/above/libtifa-combined.a")
    return dict(hashes={str(p):ident(p) for p in paths},operands=sample(),modes=MODES,repeats=8,rounds=6)

def build():
    receipt=json.loads((HERE/"stride_build.json").read_text())
    cmd=receipt["commands"][2].copy()
    first=cmd.index(str(OUT/"early_stride/service.c"))
    flags=cmd[:first]
    libs=["-L/opt/homebrew/opt/gmp/lib","-lgmp","-lpthread","-lm"]
    extra=OUT/"combined/above/libtifa-combined.a"
    link=[*flags,str(HERE/"cover_clock.c"),str(DEST/"libcover.dylib"),str(extra),*libs,"-o",str(CLOCK)]
    subprocess.run(link,check=True)
    assert len(sample())==55
    freeze(PINS,json.loads(json.dumps(manifest())))

def run():
    assert json.loads(PINS.read_text())==json.loads(json.dumps(manifest()))
    cases=sample();rows=[]
    for k in range(6):
        ids=sorted(cases)
        random.Random(f"mask-groups/{k}").shuffle(ids)
        modes=list(MODES);random.Random(f"mask-types/{k//2}").shuffle(modes)
        for slot,mode in enumerate(modes[::(-1 if k%2 else 1)]):
            # Each process warms once on the first input, and serves each input eight times.
            order=[ids[0],*ids]
            p=subprocess.run([str(CLOCK),str(1+MODES.index(mode)),"8"],
                input="".join(cases[i]+"\n" for i in order),text=True,capture_output=True,check=True,timeout=60)
            for pos,(line,i) in enumerate(zip(p.stdout.splitlines(),order,strict=True)):
                n,hits,wall,cpu,setup,rescues,d=line.split("\t")
                assert n==cases[i] and int(hits) in (0,8)
                if int(hits):
                    divisor=int(d,16);v=int(n,16);assert 1<divisor<v and v%divisor==0
                else:assert d=="0"
                if pos:
                    rows.append(dict(block=k,slot=slot,id=i,mode=mode,ns=int(wall)/8,cpu_ns=int(cpu)/8,plan_ns=int(setup),
                                     hits=int(hits)//8,rescue_terms=int(rescues)//8,divisor=d))
    save_rows(HERE/"cover_clock_rows.tsv.gz",rows)
    print("stage samples",len(rows))
def analyze():
    g=defaultdict(list)
    for r in read_rows(HERE/"cover_clock_rows.tsv.gz"):
        g[r["mode"],r["id"]].append(r)
    ids=sorted(sample());times={}
    summary=[]
    for a in MODES:
        times[a]={i:median(float(r["ns"]) for r in g[a,i]) for i in ids}
        assert all(len(g[a,i])==6 for i in ids)
        summary.append(dict(method=a,n=len(ids),total_ms=sum(times[a].values())/1e6,
            mean_us=sum(times[a].values())/len(ids)/1e3,
            hits=sum(int(g[a,i][0]["hits"]) for i in ids),
            plan_us=median(int(g[a,ids[0]][b]["plan_ns"]) for b in range(6))/1e3))
    ratios=[]
    for ref,replacements in [("dense65",("primitive65","scaled65","primes65","paired65","paired_short65","mont_equal","mont_native")),
                             ("denseN",("primitiveN","scaledN")),("mont_equal",("primes65","paired65","paired_short65","scaledN")),
                             ("paired65",("paired_short65",))]:
        for cand in replacements:
            rng=random.Random("covered-stage-ratio-"+ref+cand);draws=[]
            strata=defaultdict(list)
            for i in ids:strata[i.split("-")[0]].append(i)
            for _ in range(4000):
                draw=[i for cell in strata.values() for i in rng.choices(cell,k=len(cell))]
                draws.append(sum(times[ref][i] for i in draw)/sum(times[cand][i] for i in draw))
            draws.sort()
            ratios.append(dict(reference=ref,candidate=cand,ratio=sum(times[ref].values())/sum(times[cand].values()),
                         lo95=draws[99],hi95=draws[3899],wins=sum(times[ref][i]>times[cand][i] for i in ids)))
    save_rows(HERE/"cover_clock_summary.tsv",summary);save_rows(HERE/"cover_clock_ratios.tsv",ratios)
    print(summary)
if __name__=="__main__":
    {"build":build,"run":run,"analyse":analyze}[sys.argv[1]]()
