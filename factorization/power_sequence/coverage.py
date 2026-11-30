"""Check finite-group guarantees against the exact returned divisor on each panel."""
from collections import defaultdict
import json
from broad_panels import HERE,SEEDS,read_rows,save_rows
from broad_run import ARMS


def main():
    meta=json.loads((HERE/"broad_image_build.json").read_text())
    result=[]
    for name in SEEDS:
        labels={r["id"]:r for r in read_rows(HERE/f"{name}_inputs.tsv.gz")}
        calls=read_rows(HERE/f"{name}_calls.tsv.gz")
        values=defaultdict(set)
        for row in calls:
            if row["method"] in ("broad_modest","broad_full"):
                values[row["id"],row["method"]].add(int(row["divisor_hex"],16))
        assert all(len(ds)==1 for ds in values.values())
        for mode,method in enumerate(("broad_modest","broad_full")):
            es=meta["schedules"][mode]["degrees"]
            assert {i for i in range(2,129) if any(i%e==0 for e in es)}==set(meta["schedules"][mode]["covered"])
            totals=defaultdict(lambda:dict(inputs=0,theorem=0,any_hits=0,multiplier_hits=0,other_hits=0))
            for ident,c in labels.items():
                if c["role"]!="formal":
                    continue
                s,k=int(c["s"]),int(c["k"])
                if not (s>1 and k>=2 and int(c["max_exponent"])==1):
                    continue
                assert int(c["n_hex"],16)==s*int(c["b"])**k
                guaranteed=s<1<<28 and any(k%e==0 for e in es)
                divisor,=values[ident,method]
                assert not guaranteed or divisor, (name,ident,method)
                t=totals[c["family"]]
                t["inputs"]+=1
                t["theorem"]+=guaranteed
                t["any_hits"]+=int(divisor!=0)
                t["multiplier_hits"]+=int(divisor==s)
                t["other_hits"]+=int(divisor!=s and divisor!=0)
            for f,t in totals.items():
                result.append(dict(panel=name,mode=method,family=f,**t))
    save_rows(HERE/"coverage.tsv",result)


if __name__=="__main__":
    main()
