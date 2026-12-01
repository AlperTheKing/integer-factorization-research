"""Keep the coefficients needed for rank and replay without repeating the full byte grids."""
import argparse
import csv
import gzip
import io
from pathlib import Path


def compact(src,dest):
    with gzip.open(src,"rt") as f, dest.open("wb") as out:
        rows=csv.DictReader(f,delimiter="\t")
        names=[k for k in rows.fieldnames if k not in ("raw","para","tile","status")]
        with gzip.GzipFile(filename="",mode="wb",fileobj=out,mtime=0) as compressed:
            with io.TextIOWrapper(compressed,encoding="ascii",newline="") as stream:
                writer=csv.DictWriter(stream,fieldnames=names,extrasaction="ignore",
                                      delimiter="\t",lineterminator="\n")
                writer.writeheader()
                writer.writerows(rows)


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("source",type=Path)
    ap.add_argument("output",type=Path)
    args=ap.parse_args()
    compact(args.source,args.output)
