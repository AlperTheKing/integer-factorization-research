"""Serial paired batches with one or two persistent worker processes. Measure completed calls."""
import csv
import itertools
from pathlib import Path
import subprocess
import sys
import time

here=Path(__file__).resolve().parent
bindir=Path(sys.argv[1]).resolve()
paths=[here/"../../../octahedral/wide",here/"../bench"]
names=["pristine","skip","orient"]
panels=[]
for path in paths:
    with (path/"inputs.tsv").open() as f:
        ns=[int(r["n"]) for r in csv.DictReader(f,delimiter="\t")]
    with (path/"labels.tsv").open() as f:
        labels={int(row["n"]):(int(row["p"]),int(row["q"])) for row in csv.DictReader(f,delimiter="\t")}
    panels.append([labels[n] for n in ns])
def expected(panel,offset,count,reps):
    v=0
    data=panels[panel]
    for r in range(reps):
        for i in range(offset,len(data),count):
            for f in data[(i+38*r)%len(data)]:
                v=(((v<<9)|(v>>55))&((1<<64)-1))^f
    return v
expected_hash={(panel,i,w,reps):expected(panel,i,w,reps) for panel in range(2) for w in [1,2] for i in range(w) for reps in [1,12]}
children={}
def run(panel,name,workers,reps):
    procs=children[name][:workers]
    start=time.perf_counter_ns()
    for i,proc in enumerate(procs):
        proc.stdin.write(f"{panel} {i} {workers} {reps}\n")
        proc.stdin.flush()
    hashes=[int(proc.stdout.readline()) for proc in procs]
    elapsed=time.perf_counter_ns()-start
    assert hashes==[expected_hash[panel,i,workers,reps] for i in range(workers)]
    return elapsed
try:
    for name in names:
        children[name]=[]
        for _ in range(2):
            p=subprocess.Popen([str(bindir/name),*[str(p/"inputs.tsv") for p in paths]],
                               stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1)
            children[name].append(p)
            assert p.stdout.readline().strip()=="ready"
    for name in names:
        for panel in range(2):run(panel,name,2,1)
    print("block\tslot\tpanel\tworkers\tmethod\tcalls\twall_ns",flush=True)
    strata=list(itertools.product(range(2),[1,2]))
    for block in range(9):
        for s in range(4):
            idx=(s+block)%4
            panel,w=strata[idx]
            direction=-1 if block%2 else 1
            for slot in range(3):
                name=names[(idx+block+direction*slot)%3]
                ns=run(panel,name,w,12)
                print(block,slot,["primary","confirmation"][panel],w,name,len(panels[panel])*12,ns,sep="\t",flush=True)
finally:
    for pool in children.values():
        for proc in pool:
            proc.stdin.close()
            proc.wait()
