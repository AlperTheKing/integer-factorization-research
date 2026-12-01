"""Draw the fixed panel with the preceding transfer study's generator and two new seeds."""
import csv
from hashlib import sha256
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
VO = HERE.parents[2]
HEAD = "8e13235962d0e369da234d784e716ac594143f63"
sys.path.insert(0, str(VO / "family_order/transfer"))
import fixtures as transfer


def seed(index):
    digest = sha256(f"vo208/holdout/{HEAD}/{index}".encode("ascii")).digest()
    return int.from_bytes(digest[:4], "big") & 0x7fffffff


SEEDS = (seed(0), seed(1))
assert SEEDS[0] != SEEDS[1]


def emit(stream):
    transfer.SEEDS = SEEDS
    writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
    writer.writerow(("seed", "group", "index", "bits", "n_hex", "p_hex", "q_hex"))
    writer.writerows(transfer.generate())


if __name__ == "__main__":
    emit(sys.stdout)
