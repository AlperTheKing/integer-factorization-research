"""Run frozen whole-input comparisons of early group trials, prepasses and independent solvers."""
import csv,gzip,json,math,os,random,sys
from collections import Counter
from pathlib import Path
from unittest.mock import patch
from fresh_ordinary import HERE,SELECT,STAGES,digest,draw,freeze,read_rows,save_rows
import compare
from compare_results import interval_sets

LIMIT=12_000_000_000
ROTS=range(4)
OUT=compare.STOCK.parent
NATIVE=OUT/"early_factor/driver"; STRIDE=OUT/"early_stride/driver"; MAIN=OUT/"siqs_selection_main/driver"
ARMS={"tifa":(compare.STOCK,{}),"yama":(OUT/"early_yama/driver",{}),
      "msiqs_q9":(MAIN,{"SIQS_MAIN_WORKERS":"1","SIQS_MAIN_Q9":"1"})}
ARMS.update({"pre_"+a:(NATIVE,{"EARLY_FACTOR_MODE":a}) for a in ("stock","skip","pm1","ecm")})
ARMS.update({"stride_"+a:(STRIDE,{"FACTOR_STRIDE":a}) for a in ("off","usual","operand","width")})
PINS=HERE/"service_pins.json"
def cases():
    src=read_rows(HERE/"inputs.tsv.gz")
    expected={r["id"]:r for r in draw()}
    out={}
    for r in src:
        ident=r["id"];n=int(r["n_hex"],16)
        f=[tuple([int(a,16),int(b)]) for a,b in (w.split("^") for w in r["factors"].split(","))]
        assert expected[ident]["n_hex"]==r["n_hex"] and r["bits"]==str(n.bit_length()) and ident not in out
        assert math.prod(p**e for p,e in f)==n and all(e>0 and p>=2 for p,e in f)
        assert f==sorted(f) and len(f)==len({p for p,e in f}) and int(r["max_exponent"])==math.gcd(*(e for p,e in f))
        out[ident]=r
    assert len(out)==len(expected)==96
    return out

def order(group,rot):
    ids=sorted(group);random.Random(f"early-ord-times-v1/{rot}").shuffle(ids)
    for ident in ids:
        arms=list(ARMS);random.Random(f"early-ord-providers-v1/{rot//2}/{ident}").shuffle(arms)
        for a in arms[::(-1 if rot%2 else 1)]:yield ident,a

def path(rot):return HERE/f"service_{rot}.tsv.gz"
def design():
    arm_paths=sorted({p for p,_ in ARMS.values()})
    files=[*(HERE/v for v in ("protocol.md","fresh_ordinary.py","population.json","inputs.tsv.gz","early_bench.py",
                              "early_analysis.py","stride_build.json","stride_check.json","native_build.json","native_check.json",
                              "yama_build.json","yama_check.json")),
           STAGES/"compare.py",STAGES/"compare_results.py",SELECT/"mainline_build.json",compare.RUST,compare.A4,compare.RESIDUAL,*arm_paths]
    for binary in (NATIVE,STRIDE,MAIN,OUT/"early_yama/driver"):
        files+=list(binary.parent.glob("*.dylib"))
    return dict(arms={a:[str(p),env] for a,(p,env) in ARMS.items()},rotations=list(ROTS),deadline_ns=LIMIT,
                hashes={str(p):digest(p) for p in sorted(set(files))})

def run():
    group=cases()
    assert json.loads(PINS.read_text())==design()
    compare.ARMS={a:p for a,(p,env) in ARMS.items()};compare.LIMIT=LIMIT
    for rot in ROTS:
        dest=path(rot);tmp=dest.with_suffix(".partial")
        plan=list(order(group,rot))
        if dest.exists():
            assert [(r["id"],r["arm"]) for r in read_rows(dest)]==plan
            continue
        assert not tmp.exists(),tmp
        s=Counter()
        with gzip.open(tmp,"wt",newline="") as f:
            w=None
            for idx,(ident,a) in enumerate(plan):
                cfg={"EARLY_FACTOR_MODE":"stock","FACTOR_STRIDE":"off","SIQS_MAIN_WORKERS":"1","SIQS_MAIN_Q9":"0"}
                cfg.update(ARMS[a][1])
                with patch.dict(os.environ,cfg):row=compare.request(group[ident],a,rot,idx)
                if w is None:
                    w=csv.DictWriter(f,fieldnames=row.keys(),delimiter="\t",lineterminator="\n");w.writeheader()
                w.writerow(row);s[row["status"]]+=1
                if (idx+1)%len(ARMS)==0:f.flush()
        tmp.replace(dest)
        print("rotation",rot,s,flush=True)

if __name__=="__main__":
    if sys.argv[1]=="freeze":
        cases();freeze(PINS,design())
    elif sys.argv[1]=="run":run()
    else:raise ValueError("unsupported action")
