"""Generate the complete-service panel using FLINT-proven 100-bit prime labels."""
import csv
from pathlib import Path
import random
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/"measure"))
from panel import prime


def main():
    used=set()
    with (HERE.parent/"measure/gate_inputs.tsv").open() as src:
        known=[r for r in csv.DictReader(src,delimiter="\t") if r["bits"]=="200"]
    assert len(known)==8
    for name in ("gate_inputs.tsv","first.tsv","second.tsv"):
        with (HERE.parent/"measure"/name).open() as src:
            for row in csv.DictReader(src,delimiter="\t"):
                used.update((int(row["p"]),int(row["q"])))
    def draw(rng):
        while True:
            p,q=sorted((prime(rng,100),prime(rng,100)))
            if p!=q and p not in used and q not in used and (p*q).bit_length()==200:
                used.update((p,q))
                return p*q,p,q
    out=csv.writer(sys.stdout,delimiter="\t",lineterminator="\n")
    out.writerow(("idx","split","n","p","q"))
    for r in known:
        out.writerow((r["idx"],"archive",r["n"],r["p"],r["q"]))
    rng=random.Random(0x200A73C9)
    for idx in range(8,16):
        out.writerow((idx,"fresh",*draw(rng)))
    out.writerow((16,"warm",*draw(rng)))


if __name__=="__main__":
    main()
