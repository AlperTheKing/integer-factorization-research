"""Generate the separately seeded deadline confirmation manifest."""
import csv
from pathlib import Path
import random
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from fixtures import sample


def main():
    with (HERE.parent / "inputs.tsv").open() as f:
        seen = {int(row["n"]) for row in csv.DictReader(f, delimiter="\t")}
    with (HERE / "inputs.tsv").open("w", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(("panel", "width", "idx", "n", "p", "q"))
        w.writerow(("warm", 65, 0, *sample(random.Random(0x71DA3601), 65, seen)))
        for panel, seed in (("a", 0xC3852749), ("b", 0x351B09E6)):
            rng = random.Random(seed)
            for width in (18, 28, 38, 48, 58, 65):
                for idx in range(5):
                    w.writerow((panel, width, idx, *sample(rng, width, seen)))


if __name__ == "__main__":
    main()
