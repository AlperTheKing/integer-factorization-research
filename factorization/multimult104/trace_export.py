"""Write the four independent first-attempt traces and optional unrestricted short prefixes."""
import argparse
import csv
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
SEEDS = (105211, 105223)


def short_prefix(stream, output):
    for line in stream:
        tag = line[0]
        if tag == "I":
            poly = 0
            output.write(line)
        elif tag == "P":
            poly += 1
            if poly <= 4:
                output.write("T "+line.split(maxsplit=2)[1]+"\n")
                output.write(line)
        elif tag == "Z":
            # This header terminates the geometry for the arithmetic oracle.
            # Native success and each stream's true horizon stay in the parent file.
            output.write("Z 2\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("binary",type=Path)
    p.add_argument("output",type=Path)
    p.add_argument("--unrestricted",type=Path)
    args = p.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    with (HERE.parent/"results/adic104-bench-inputs.tsv").open() as f:
        panel = list(csv.DictReader(f,delimiter="\t"))
    for seed in SEEDS:
        selected = [r for r in panel if int(r["seed"])==seed and int(r["id"])<33]
        if [int(r["bits"]) for r in selected] != list(range(72,105)):
            raise ValueError("unexpected public input panel")
        inputs = args.output/f"{seed}.tsv"
        with inputs.open("w") as dest:
            writer=csv.DictWriter(dest,selected[0],delimiter="\t",lineterminator="\n")
            writer.writeheader()
            writer.writerows(selected)
        for rank in range(1,5):
            name=f"{seed}-r{rank}"
            raw = args.output/(name+".txt")
            staging = raw.with_suffix(".txt.part")
            with inputs.open() as src, staging.open("w") as dest:
                subprocess.run([str(args.binary.resolve()),str(rank)], stdin=src,stdout=dest,check=True)
            staging.replace(raw)
            if args.unrestricted:
                plan=args.output/(name+"-u4.in")
                with raw.open() as src, plan.open("w") as dest:
                    short_prefix(src,dest)
                final=args.output/(name+"-u4.txt")
                partial=final.with_suffix(".txt.part")
                with plan.open() as src, partial.open("w") as dest:
                    subprocess.run([str(args.unrestricted.resolve())],stdin=src,stdout=dest,check=True)
                partial.replace(final)
