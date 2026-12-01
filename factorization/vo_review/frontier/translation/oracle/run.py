"""Recompute the exact common in-window marks for every whole-row translation."""
import csv
import gzip
import hashlib
import io
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
FRONT = HERE.parents[1]
PINS = {
    "capture/bases.tsv": "2afe43b21eea029ab2f9f01a402933fdf454da4ee38fdca864b4cad1765dd519",
    "capture/polys.tsv.gz": "da73f3f1964f71cc9ffb46f1d91f78a1aa38ba1085666712f8cf445b500f1526",
    "primary_polynomials.tsv.gz": "164c64aa5e9bf1b99156eed194d0fe2b48f09c593dacf16b13fdaefe0fbadb9a",
    "confirmation_polynomials.tsv.gz": "d3022e99df58350a88bb50a23d5e918b415236bd017de9a17fc8f26769037fab",
}


def rows(name):
    path = FRONT / name
    if hashlib.sha256(path.read_bytes()).hexdigest() != PINS[name]:
        raise ValueError(f"archived input changed: {name}")
    with (gzip.open(path, "rt") if name.endswith(".gz") else path.open()) as f:
        return list(csv.DictReader(f, delimiter="\t"))


def get_input():
    data = io.StringIO()
    writer = csv.writer(data, delimiter="\t", lineterminator="\n")
    for row in rows("capture/bases.tsv"):
        writer.writerow(["b", *(row[k] for k in ("idx", "index", "p", "weight"))])
    grids = {(r["idx"], r["ordinal"]): r for r in rows("capture/polys.tsv.gz")}
    for name in ("primary_polynomials.tsv.gz", "confirmation_polynomials.tsv.gz"):
        for r in rows(name):
            fields = ["p", *(r[k] for k in ("idx", "ordinal", "family", "a", "b", "c", "m", "w", "sieve_start"))]
            grid = grids.pop((r["idx"], r["ordinal"]), None)
            if grid:
                fields.extend(grid[k] for k in ("raw", "para", "tile"))
            writer.writerow(fields)
    assert not grids
    return data.getvalue().encode()


def compute(mode):
    data = get_input()
    with tempfile.TemporaryDirectory() as tmp:
        binary = Path(tmp)/"overlap"
        subprocess.run(["rustc", "--edition=2021", "-Dwarnings", "-O", "-C", "overflow-checks=on",
                        str(HERE/"overlap.rs"), "-o", str(binary)], check=True)
        return subprocess.check_output([binary, mode], input=data)


def main():
    raw = compute("adjacent")
    records = list(csv.DictReader(io.StringIO(raw.decode()), delimiter="\t"))
    assert len(records) == 4494 and sum(int(r["transition"]) for r in records) == 4350
    (HERE/"polynomials.tsv.gz").write_bytes(gzip.compress(raw,mtime=0))
    columns = ("idx", "polynomials", "transitions", "all_marks", "ramified_marks",
               "marks_on_transitions", "shared_zero", "shared_512", "shared_full")
    with (HERE/"summary.tsv").open("w") as f:
        out = csv.writer(f, delimiter="\t", lineterminator="\n")
        out.writerow(columns)
        for idx in [*map(str, range(8)), "all"]:
            group = [r for r in records if idx == "all" or idx == r["idx"]]
            tally = lambda key: sum(int(r[key]) for r in group)
            on_transition = sum(int(r["all_marks"]) for r in group if r["transition"] == "1")
            out.writerow((idx, len(group), tally("transition"), tally("all_marks"),
                          tally("ramified_marks"), on_transition,
                          *(tally(k) for k in columns[-3:])))


if __name__ == "__main__":
    main()
