"""Independent input throughput with persistent one- and two-worker services."""
import csv
import subprocess
import sys
from pathlib import Path
from time import perf_counter_ns

here = Path(__file__).resolve().parent
binary = sys.argv[1]
special = len(sys.argv)>2 and sys.argv[2]=="location"
file = "location_labels.tsv" if special else "confirmation_labels.tsv"
with (here/file).open() as f:
    labels = {int(r["n"]):(int(r["p"]),int(r["q"])) for r in csv.DictReader(f,delimiter="\t")}
panel = [n for n in labels if not special or n.bit_length()==40]
mask = (1<<64)-1

def checksum(factors):
    val = 0
    for p,q in factors:
        val = (((val<<13) | (val>>51)) & mask) ^ p ^ (((q<<31) | (q>>33)) & mask)
    return val

def send(p, arm, ns):
    p.stdin.write(" ".join(map(str,[arm,*ns]))+"\n")
    p.stdin.flush()

def receive(p,ns):
    expected = [(1009,1013)] if ns == [1009*1013] else [(65519,65521)] if ns==[65519*65521] else [labels[n] for n in ns]
    assert list(map(int,p.stdout.readline().split()))==[len(ns),checksum(expected)]

procs=[subprocess.Popen([binary,"worker"],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True) for _ in range(2)]
arms = [(0,"cover128"),(1,"cover512"),(5,"Hart480_512"),(7,"Edwards")]
if special:
    arms = [(7,"shape512"),(8,"shapeFiltered"),(2,"Hart2full"),(1,"model512")]
try:
    for p in procs:
        for arm,_ in arms:
            ns=[65519*65521] if special else [1009*1013]
            send(p,arm,ns)
            receive(p,ns)
    print("pass\tarm\tworkers\tinputs\twall_ns")
    for iteration in range(9 if special else 3):
        ordered=[panel[(13*k+17*iteration)%len(panel)] for k in range(len(panel))]
        for slot in range(8):
            cell=(slot+3*iteration)%8
            arm,name=arms[cell//2]
            workers=1+cell%2
            chunks=[ordered[w::workers] for w in range(workers)]
            start=perf_counter_ns()
            for proc,chunk in zip(procs,chunks): send(proc,arm,chunk)
            replies=[list(map(int,p.stdout.readline().split())) for p in procs[:workers]]
            ns=perf_counter_ns()-start
            for chunk,reply in zip(chunks,replies):
                assert reply==[len(chunk),checksum([labels[n] for n in chunk])]
            print(iteration,name,workers,len(panel),ns,sep="\t")
finally:
    for p in procs:
        p.stdin.close()
        assert p.wait()==0
