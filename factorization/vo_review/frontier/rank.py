"""Retrospective prefix analysis on labelled polynomial streams."""
import argparse
import csv
import gzip
import math
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "subsum104"))
from unrestricted_oracle import signature

MODES = ("stored", "selected", "high_bit", "all")


class Prefix:
    def __init__(self):
        self.vectors = {}
        self.seen_outside = set()
        self.count = self.nullity = self.full = 0
        self.first_dependency = self.first_productive = None

    def add(self, mask, outside, coordinate):
        self.count += 1
        if outside > 1:
            self.seen_outside.add(outside)
        else:
            self.full += 1
        # Least significant bit carries the known-label CRT signature.
        while mask > 1:
            pivot = mask.bit_length() - 1
            if pivot not in self.vectors:
                self.vectors[pivot] = mask
                return
            mask ^= self.vectors[pivot]
        self.nullity += 1
        if self.first_dependency is None:
            self.first_dependency = coordinate
        if mask and self.first_productive is None:
            self.first_productive = coordinate


def read_tsv(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", newline="") as stream:
        yield from csv.DictReader(stream, delimiter="\t")


def polynomial_inputs(polynomials):
    labels = {int(r["idx"]): tuple(int(r[k]) for k in ("n","p","q"))
              for r in read_tsv(HERE.parent/"measure/gate_inputs.tsv") if r["bits"] == "130"}
    polys = {}
    for r in read_tsv(polynomials):
        key = int(r["idx"]),int(r["ordinal"])
        if key in polys or int(r["n"]) != labels[key[0]][0]:
            raise ValueError("unexpected polynomial label")
        polys[key] = tuple(int(r[k]) for k in ("a","b","c","m","k"))
    return labels, polys


def validated_relations(labels, polys, eligible):
    keys = sorted({idx for idx,_ in polys})
    bits = {idx: {} for idx in keys}
    signs = {idx: tuple(signature(p) for p in labels[idx][1:]) for idx in keys}
    previous = {}
    for r in read_tsv(eligible):
        idx,poly,pos = (int(r[k]) for k in ("idx","ordinal","pos"))
        if (poly,pos) <= previous.get(idx,(-1,-1)):
            raise ValueError("duplicate or out-of-order coordinate")
        previous[idx] = poly,pos
        a,b,c,m,k = polys[idx,poly]
        n,_,_ = labels[idx]
        x = pos-m
        val, root = 2*a*x*x+2*b*x+c, 2*a*x+b
        neg = int(r["negative"])
        outside = int(r["outside"])
        fac = [tuple(map(int,part.split("^"))) for part in r["exponents"].split(",") if part]
        if outside > 1:
            fac.append((outside,1))
        if neg != int(val < 0) or len({p for p,e in fac}) != len(fac):
            raise ValueError("inconsistent sign or duplicate base column")
        magnitude = math.prod(p**e for p,e in fac)
        if magnitude != 2*a*abs(val) or root*root - k*n != (-magnitude if neg else magnitude):
            raise ValueError(("incorrect relation",idx,poly,pos))
        sign = signs[idx][0](root,neg,fac) ^ signs[idx][1](root,neg,fac)
        columns = [p for p,e in fac if e%2]
        if neg:
            columns.append(-1)
        vector = sign
        for column in columns:
            vector |= 1 << bits[idx].setdefault(column,len(bits[idx])+1)
        status,raw = int(r["status"]),int(r["raw"])
        keep = (bool(status & 28),bool(status & 1),bool(raw & 128),True)
        if any(keep[j] and not keep[j+1] for j in range(3)):
            raise ValueError("non-nested selection")
        yield idx, poly, pos, outside, vector, keep, root, neg, fac


def analyze(polynomials, eligible, output):
    labels, polys = polynomial_inputs(polynomials)
    keys = sorted({idx for idx,_ in polys})
    cells = {idx: {mode: Prefix() for mode in MODES} for idx in keys}
    for idx,poly,pos,outside,vector,keep,_,_,_ in validated_relations(labels, polys, eligible):
        for mode,include in zip(MODES,keep):
            if include:
                cells[idx][mode].add(vector,outside,(poly,pos))
    with output.open("w") as f:
        w = csv.writer(f,delimiter="\t",lineterminator="\n")
        w.writerow(["idx","mode","polynomials","rows","full","outside_labels","after_outside",
                    "rank","nullity","first_dep_poly","first_dep_pos","first_prod_poly","first_prod_pos"])
        for idx in keys:
            for mode, cell in cells[idx].items():
                rank = len(cell.vectors)
                outside = len(cell.seen_outside)
                assert cell.count == rank+cell.nullity and outside <= rank
                w.writerow([idx,mode,sum(i==idx for i,_ in polys),cell.count,cell.full,outside,
                            cell.count-outside,rank,cell.nullity,
                            *(cell.first_dependency or ("NA","NA")),*(cell.first_productive or ("NA","NA"))])


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    for name in ("polynomials","eligible","output"):
        p.add_argument(name,type=Path)
    o = p.parse_args()
    analyze(o.polynomials,o.eligible,o.output)
