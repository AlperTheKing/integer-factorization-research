"""Repeat the frozen study when its previously unseen panel is already in the checkout."""
import shutil
from pathlib import Path

import bench
import tune_study


def archived_panel(args, training, destination):
    source = Path(__file__).resolve().with_name("tune-inputs.tsv")
    rows = bench.read_panel(source)
    bench.SEEDS = tune_study.SEEDS
    for expected, (seed, i, bits, n, p, q) in zip(rows, bench.generated_cases(), strict=True):
        values = [str(seed), str(i), str(bits), f"{n:x}", f"{p:x}", f"{q:x}"]
        if values != [expected[k] for k in bench.FIELDS] or n in training:
            raise ValueError("archived panel differs from the sampler or overlaps training")
    shutil.copyfile(source, destination)
    return rows


if __name__ == "__main__":
    tune_study.generate_holdout = archived_panel
    tune_study.main()
