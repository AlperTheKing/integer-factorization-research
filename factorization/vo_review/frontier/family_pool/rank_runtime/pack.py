"""Pack the two published GF(2) matrices per fixture, with exterior columns separate."""
import argparse
import csv
import gzip
from pathlib import Path
import struct

FRONTIER = Path(__file__).resolve().parents[2]


def read_tsv(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt") as f:
        yield from csv.DictReader(f, delimiter="\t")


def pack(out):
    out.mkdir(parents=True, exist_ok=True)
    for prefix, truth, rank_file in (("primary", "complete", "full_rank.tsv"),
                                     ("confirmation", "confirmation", "confirmation_rank.tsv")):
        family = {(int(r["idx"]), int(r["ordinal"])): int(r["family"])
                  for r in read_tsv(FRONTIER / f"{prefix}_polynomials.tsv.gz")}
        reference = {(int(r["idx"]), r["mode"]): (int(r["rows"]), int(r["rank"]))
                     for r in read_tsv(FRONTIER / rank_file)}
        rows = {}
        for r in read_tsv(FRONTIER / "truth" / truth / "eligible.tsv.gz"):
            idx, poly = int(r["idx"]), int(r["ordinal"])
            base = [-1] if int(r["negative"]) else []
            for term in r["exponents"].split(","):
                p, e = map(int, term.split("^"))
                if e % 2:
                    base.append(p)
            item = family[idx, poly], int(r["outside"]), base
            rows.setdefault((idx, "all"), []).append(item)
            if int(r["status"]) & 28:
                rows.setdefault((idx, "stored"), []).append(item)
        for (idx, mode), items in rows.items():
            labels = sorted({p for _, _, base in items for p in base})
            ext = sorted({p for _, p, _ in items if p != 1})
            if set(labels).intersection(ext):
                raise ValueError("Exterior and factor-base column overlap")
            bmap = {p:i for i,p in enumerate(labels)}
            emap = {p:i+1 for i,p in enumerate(ext)}
            count, rank = reference[idx, mode]
            if count != len(items):
                raise ValueError("Archived row count differs")
            size = 8 * ((len(labels) + 63)//64)
            with (out / f"{idx}-{mode}.bin").open("wb") as f:
                f.write(b"RANKFIX1")
                f.write(struct.pack("<4I", len(labels), len(ext), count, rank))
                for fam, extra, base in items:
                    mask = sum(1 << bmap[p] for p in base)
                    f.write(struct.pack("<II", fam, emap.get(extra, 0)))
                    f.write(mask.to_bytes(size, "little"))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("out", type=Path)
    pack(ap.parse_args().out)
