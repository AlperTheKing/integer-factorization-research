"""Select every lattice position up to the previous two-prime factor witness."""
import argparse
import csv
from pathlib import Path
import sys


def emit(trace, ledger, out):
    stops = {r["n_hex"]: r for r in ledger if r["method"] == "two"}
    done = set()
    for line in trace:
        tag = line.split(maxsplit=1)[0]
        if tag == "I":
            hx = line.split()[4]
            stop = stops[hx]
            if hx in done:
                raise ValueError("repeated input")
            end = int(stop["first_factor_poly"])
            end_i = int(stop["first_factor_index"])
            pol = count = 0
            out.write(line)
        elif tag == "P":
            pol += 1
            if pol <= end:
                length = int(line.split(maxsplit=2)[1])
                size = end_i+1 if pol == end else length
                if not 0 < size <= length:
                    raise ValueError("invalid physical cutoff")
                out.write(f"T {size}\n")
                out.write(line)
                count += size
        elif tag == "Z":
            if line.split()[1] != "2" or pol < end or count != int(stop["positions_to_factor"]):
                raise ValueError("incomplete native trace or incorrect witness offset")
            done.add(hx)
            out.write("Z 2\n")
    if done != set(stops):
        raise ValueError("incomplete panel")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("trace", type=Path)
    p.add_argument("ledger", type=Path)
    args = p.parse_args()
    with args.trace.open() as trace, args.ledger.open() as ledger:
        emit(trace, csv.DictReader(ledger, delimiter="\t"), sys.stdout)
