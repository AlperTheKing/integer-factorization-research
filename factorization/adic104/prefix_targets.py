"""Bind replayed stopping indices to each complete raw oracle trajectory."""
import argparse
import csv
from pathlib import Path

MASK = (1 << 64) - 1
OFFSET = 14695981039346656037
PRIME = 1099511628211


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    for arg in ("inputs","replay","trace","output"):
        ap.add_argument(arg,type=Path)
    args = ap.parse_args()
    def records(path):
        with path.open() as stream:
            return list(csv.DictReader(stream,delimiter="\t"))
    inputs = records(args.inputs)
    targets = {r["n_hex"]:r for r in records(args.replay) if r["method"] == "all_eligible"}
    if len(inputs) != 132 or len(targets) != len(inputs):
        raise ValueError("wrong cohort")
    expected = iter(inputs)
    rows = []
    target = None
    with args.trace.open() as trace:
        for line in trace:
            if line.startswith("I "):
                if target is not None:
                    raise ValueError("incomplete previous input")
                _,seed,ident,bits,n = line.split()
                actual = next(expected)
                target = targets[n]
                for record in (actual,target):
                    if [record[k] for k in ("seed","id","bits","n_hex")] != [seed,ident,bits,n]:
                        raise ValueError("input or oracle misalignment")
                stop = int(target["first_factor_poly"])
                if not 1 <= stop <= int(target["polys"]):
                    raise ValueError("oracle failed to find dependency")
                pos = polys = totalpos = 0
                h = OFFSET
            elif line.startswith("P "):
                _,length,disp,a,b,k,*_ = line.split(maxsplit=6)
                polys += 1
                length = int(length)
                totalpos += length
                if polys <= stop:
                    pos += length
                    for v in map(int,(length,disp,a,b,k)):
                        h = ((h ^ (v & MASK)) * PRIME) & MASK
                if polys == stop:
                    rows.append([seed,ident,bits,n,actual["p_hex"],actual["q_hex"],
                                 str(stop),str(pos),k,f"{h:016x}"])
            elif line.startswith("Z "):
                if (int(target["polys"]),int(target["positions"]),int(target["native_status"])) != (polys,totalpos,2) or line.strip() != "Z 2":
                    raise ValueError("trace/replay count or outcome mismatch")
                target = None
    if target is not None or next(expected,None) is not None or len(rows) != len(inputs):
        raise ValueError("incomplete trace")
    with args.output.open("w") as dest:
        dest.write("seed\tid\tbits\tn_hex\tp_hex\tq_hex\ttarget\tpositions\tmultiplier\tdigest\n")
        for row in rows:
            dest.write("\t".join(row)+"\n")


if __name__ == "__main__":
    main()
