"""Compare every painted score to the signed-coordinate oracle and verify all factors."""
import argparse
import csv
import io
import os
from pathlib import Path
import subprocess
import tempfile

import bench


def validate(service, rows, table):
    payload = io.StringIO()
    w = csv.DictWriter(payload, fieldnames=bench.FIELDS, delimiter="\t", lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    run = subprocess.run([service], input=payload.getvalue(), text=True, capture_output=True, check=True,
                         env=dict(os.environ, TIFA_TUNING_DIR=str(table), OMP_NUM_THREADS="1"))
    for got, expected in zip(csv.DictReader(io.StringIO(run.stdout), delimiter="\t"), rows, strict=True):
        if any(got[k] != expected[k] for k in bench.FIELDS) or got["fallback"] != "0":
            raise ValueError("incorrect factors or unexpected fallback")
    pos = neg = pos_bytes = neg_bytes = native = 0
    for line in run.stderr.splitlines():
        kind, sign, width = line.split()
        sign, width = int(sign), int(width)
        if kind == "NATIVE":
            native += 1
        elif kind == "MATCH" and sign == 1:
            pos += 1
            pos_bytes += width
        elif kind == "MATCH" and sign == -1:
            neg += 1
            neg_bytes += width
        else:
            raise ValueError(f"unexpected QA line {line}")
    return [len(rows), pos, neg, pos_bytes, neg_bytes, native]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("balanced_check_service", type=Path)
    parser.add_argument("official_grid", type=Path)
    args = parser.parse_args()
    service = args.balanced_check_service.resolve()
    panel = bench.read_panel(bench.DEV)
    print("table\tverified\tpositive_halves\tnegative_halves\tpositive_bytes\tnegative_bytes\tnative_chunks")
    with tempfile.TemporaryDirectory() as tmp:
        tuning = Path(tmp)
        table = args.official_grid.read_text()
        (tuning / "siqs.tuning").write_text(table)
        row = validate(service, panel, tuning)
        if min(row[1:5]) <= 0:
            raise ValueError("both signs must be observed")
        print("official", *row, sep="\t")
        for name, base, width in (("large_base", 307, 8192), ("multiple_chunks", 149, 131072)):
            lines = []
            for line in table.splitlines():
                if line[:1].isdigit():
                    cols = line.split()
                    cols[1], cols[2], cols[4] = str(base), str(width), str(base)
                    line = " ".join(cols)
                lines.append(line)
            (tuning / "siqs.tuning").write_text("\n".join(lines) + "\n")
            row = validate(service, [panel[0], panel[32]], tuning)
            if any(row[1:5]) or row[5] <= 0:
                raise ValueError("the native fallback path was not exercised")
            print(name, *row, sep="\t")


if __name__ == "__main__":
    main()
