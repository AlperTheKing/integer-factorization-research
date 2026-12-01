import csv
from pathlib import Path
import subprocess
import sys
from time import perf_counter_ns

here = Path(__file__).resolve().parent
labels = {}
for panel in ("extra_one", "extra_two"):
    with (here / f"{panel}_labels.tsv").open() as f:
        labels.update({int(r["n"]): (int(r["p"]), int(r["q"])) for r in csv.DictReader(f, delimiter="\t")})
cases = [n for n in labels if n.bit_length() == 40]
assert len(cases) == 128
arms = ("cached315", "cached630", "parity630", "trained", "Edwards")
mask = (1 << 64) - 1

def run_batch(workers, arm, inputs):
    chunks = [inputs[j::len(workers)] for j in range(len(workers))]
    requests = [" ".join(map(str,[arm,*chunk]))+"\n" for chunk in chunks]
    responses = []
    start = perf_counter_ns()
    for worker, req in zip(workers, requests):
        worker.stdin.write(req)
        worker.stdin.flush()
    for worker in workers:
        responses.append(worker.stdout.readline())
    elapsed = perf_counter_ns() - start
    for chunk, response in zip(chunks, responses):
        check = 0
        for n in chunk:
            p, q = labels[n]
            check = (((check << 13) | (check >> 51)) & mask) ^ p ^ (((q << 31) | (q >> 33)) & mask)
        assert list(map(int,response.split())) == [len(chunk),check]
    return elapsed

workers = [subprocess.Popen([sys.argv[1],"worker"], text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE) for _ in range(2)]
try:
    warm = 65519 * 65521
    labels[warm] = (65519, 65521)
    for arm in range(len(arms)):
        run_batch(workers, arm, [warm,warm])
    print("pass","arm","workers","inputs","elapsed_ns",sep="\t")
    for rep in range(9):
        ordered = [cases[(13*k+17*rep) % len(cases)] for k in range(len(cases))]
        for slot in range(2 * len(arms)):
            cell = (slot + 3*rep) % (2*len(arms))
            arm, count = cell//2, 1+cell%2
            elapsed = run_batch(workers[:count], arm, ordered)
            print(rep,arms[arm],count,len(ordered),elapsed,sep="\t")
finally:
    for worker in workers:
        worker.stdin.close()
        assert worker.wait() == 0
