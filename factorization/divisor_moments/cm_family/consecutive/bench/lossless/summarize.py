"""Run the same validation and measurement definitions as the previous paired study."""
from pathlib import Path
import hashlib
import csv
import gzip

here = Path(__file__).resolve().parent
source = (here.parent/"summarize.py").read_text()
assert hashlib.sha256(source.encode()).hexdigest() == "61e022a230c4d96e7dee9e949142fe442aa00bc67ba307a9a7ae0643a915bf2b"
source = source.replace("../../../octahedral", "../../../../octahedral").replace('"confirmation","labels.tsv"', '"confirmation","../labels.tsv"')
source = source.replace("sparse", "safe")
assert 'f"safe{k}"' in source
exec(compile(source, "paired-summary", "exec"), {"__file__":str(here/"summarize.py")})
for panel in ("primary","confirmation"):
    with gzip.open(here/f"{panel}_audit.tsv.gz","rt") as f:
        for row in csv.DictReader(f,delimiter="\t"):
            for size in ("24","48"):
                full = row[f"full{size}"]
                safe = row[f"safe{size}"]
                assert (full=="-") == (safe=="-")
                assert full.split("/")[0] == safe.split("/")[0]
