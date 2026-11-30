"""Run two independently implemented scalar sieves and the matched native services."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import tempfile

from extra import direct, run
from measure import HERE, read, save


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path, help="YAFU probe library")
    parser.add_argument("balanced", type=Path, help="directory with the m0 and m3 providers")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    library = args.reference.resolve()
    os.environ["YAFU_PROBE_LIB"] = str(library)
    variants = [direct("balanced0", ["retained1"], root=args.balanced / "m0"),
                direct("balanced3", ["retained1"], root=args.balanced / "m3"),
                direct("sieve", ["sieve"]),
                direct("kleinjung", ["single", "smallkmpqs"]),
                direct("yafu", ["single", "smallauto"])]
    for tag, folder in [("first", HERE), ("replica", HERE / "replication")]:
        for group in ("negative", "unconditional"):
            rows = [row for row in read(folder / "signed_inputs.tsv") if row["group"] == group]
            name = f"{tag}-yafu-{group}"
            with tempfile.TemporaryDirectory() as tmp:
                subset = Path(tmp) / f"{group}.tsv"
                save(subset, list(rows[0]), rows)
                run(variants, subset, args.output / (name + ".tsv.gz"), rounds=6,
                    warmup=HERE / "inputs.tsv")
            pinfile = args.output / (name + "-pins.json")
            pins = json.loads(pinfile.read_text())
            for path in (library, Path(__file__)):
                pins[str(path)] = hashlib.sha256(path.read_bytes()).hexdigest()
            pinfile.write_text(json.dumps(pins, indent=2) + "\n")


if __name__ == "__main__":
    main()
