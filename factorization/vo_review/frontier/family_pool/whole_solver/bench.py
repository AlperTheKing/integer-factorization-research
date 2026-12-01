"""Single-request latency on the eight archived fixed products."""
import argparse
import csv
import ctypes as C
import hashlib
import importlib.util
import json
from pathlib import Path
import random
import statistics

HERE = Path(__file__).resolve().parent
REVIEW = HERE.parents[2]
spec = importlib.util.spec_from_file_location("widthbench", REVIEW/"width130/bench.py")
widthbench = importlib.util.module_from_spec(spec)
spec.loader.exec_module(widthbench)
Words, bind, measure = widthbench.Words, widthbench.bind, widthbench.measure


class Yama:
    def __init__(self, call, workers):
        self.solve, self.workers = call, workers
        self.audit = False
        self.distinct = C.c_uint32()

    def call(self, n):
        return self.solve(n, self.workers, self.audit, C.byref(self.distinct))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    for name in ("yama", "a4", "vo", "build"):
        ap.add_argument("--"+name, required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path)
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    digest = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    prior_hashes = json.loads((REVIEW/"width130/build.json").read_text())["sha256"]
    if digest(args.vo) != prior_hashes["full_scalar"] or digest(args.a4) != prior_hashes["a4"]:
        raise ValueError("reference build differs")
    build = json.loads(args.build.read_text())
    if digest(args.yama) != build["lib_sha256"]:
        raise ValueError("Rust build differs")
    fn = bind(C.CDLL(str(args.yama.resolve())), "fixture_siqs",
              [Words,C.c_uint32,C.c_bool,C.POINTER(C.c_uint32)],Words)
    vo = widthbench.Entry("full_scalar", args.vo)
    arms = {"vo_scalar":vo, **{f"rust_{k}":Yama(fn,k) for k in (1,2,4)}}
    a4 = bind(C.CDLL(str(args.a4.resolve())), "a4pair_verdict",[C.c_uint64,C.c_uint64],C.c_int)
    with (REVIEW/"measure/gate_inputs.tsv").open() as f:
        fixtures = [(int(r["idx"]),int(r["n"]),int(r["p"]),int(r["q"]))
                    for r in csv.DictReader(f,delimiter="\t") if r["bits"]=="130"]

    def checked(arm, row):
        idx,n,p,q = row
        got_a,got_b,va,vb,extract,full = measure(arm,n,a4)
        if n != p*q or (got_a,got_b)!=(p,q) or va not in (1,2) or vb not in (1,2):
            raise ValueError(("incorrect result",idx,got_a,got_b,va,vb))
        return got_a,got_b,va,vb,extract,full

    evidence = []
    calls = []
    try:
        for name, arm in arms.items():
            checked(arm,fixtures[0])
            if name != "vo_scalar":
                arm.audit=True
                for row in fixtures:
                    checked(arm,row)
                    evidence.append((name,row[0],arm.workers,arm.distinct.value))
                arm.audit=False
        keys = list(arms)
        for rep in range(4):
            rows=fixtures.copy()
            random.Random(44291+rep).shuffle(rows)
            for row in rows:
                for slot,offset in enumerate((0,1,3,2)):
                    name=keys[(row[0]+rep+offset)%4]
                    calls.append((row[0],rep,slot,name,*checked(arms[name],row)))
    finally:
        vo.close()
    def write(name, header, rows):
        with (args.out/name).open("w",newline="") as f:
            w=csv.writer(f,delimiter="\t",lineterminator="\n")
            w.writerow(header)
            w.writerows(rows)
    write("calls.tsv",("idx","rep","slot","arm","p","q","a4_p","a4_q","extract_ns","full_ns"),calls)
    write("workers.tsv",("arm","idx","requested","distinct_callback_threads"),evidence)
    build.update({"vo_scalar_sha256":digest(args.vo),"a4_sha256":digest(args.a4),
                  "mean_of_input_medians_ms": {name:statistics.mean(
                    statistics.median(r[-1] for r in calls if r[0]==idx and r[3]==name)
                    for idx,_,_,_ in fixtures)/1e6 for name in arms}})
    (args.out/"results.json").write_text(json.dumps(build,indent=2)+"\n")
    print(build["mean_of_input_medians_ms"],flush=True)


if __name__=="__main__":
    main()
