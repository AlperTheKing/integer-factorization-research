"""Give all small-cofactor competitors the same conclusive deterministic prefix."""
import argparse
import json
import random
from pathlib import Path
from study import HERE, WIDTHS, environment, read, run_block, sha, write

ENGINES=("retained1","retained2","switch","replay")
PROOFS=("a4_guard","mr_guard","sqft_guard","gmp_mr_guard","openssl_guard","stock_guard","a4")


def measure(a):
    rows=[]
    arms=[(e,p) for e in ENGINES for p in PROOFS]
    for path in (a.out/"inputs.tsv",a.previous):
        inputs=read(path)
        for rep in range(4):
            for width in WIDTHS:
                selected=[r for r in inputs if int(r["bits"])==width]
                warm=[r for r in selected if r["panel"]=="warm"]
                tests=[r for r in selected if r["panel"]!="warm"]
                cases=warm+random.Random(740011+width+rep).sample(tests,len(tests))
                order=random.Random(740051+width+rep%2).sample(arms,len(arms))
                if rep>=2: order.reverse()
                for engine,proof in order:
                    def request(r):
                        fields=[engine,r["n_hex"]]
                        if engine=="replay": fields.extend([r["p_hex"],r["q_hex"]])
                        return " ".join(fields)+"\n"
                    lines,_=run_block([a.runner,proof],"".join(map(request,cases)),environment(a,width))
                    for r,line in zip(cases,lines,strict=True):
                        tag,n,p,q,ns,cpu=line.split()
                        assert (tag,n,p,q)==(engine,r["n_hex"],r["p_hex"],r["q_hex"])
                        assert int(ns)>0 and int(cpu)>=0
                        if r["panel"]!="warm":
                            rows.append(dict(panel=r["panel"],bits=width,shape=r["shape"],n_hex=n,
                                             p_hex=p,q_hex=q,rep=rep,engine=engine,proof=proof,
                                             wall_ns=ns,cpu_ns=cpu))
    write(a.out/"guarded-calls.tsv.gz",rows[0].keys(),rows)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("freeze","measure"))
    for key in ("out","previous","runner","candidate","stock","a4","reference","grid"):
        parser.add_argument(key,type=lambda s:Path(s).resolve())
    a=parser.parse_args()
    files=[a.previous,a.out/"inputs.tsv",a.runner,a.candidate,a.stock,a.a4,a.grid,
           HERE/"study.py",Path(__file__),*sorted(a.reference.glob("*.dylib"))]
    config=dict(hashes={str(p):sha(p) for p in files},engines=ENGINES,proofs=PROOFS,reps=4,
                question="Does A4 retain an advantage when small conclusive cases skip every probabilistic test?")
    frozen=a.out/"guarded-freeze.json"
    if a.action=="freeze": frozen.write_text(json.dumps(config,indent=2)+"\n")
    else:
        assert json.loads(frozen.read_text())==json.loads(json.dumps(config))
        measure(a)
