"""Read stock msiqs' own diagnostic counts on the 24 public fixtures, outside timing."""
import csv
import ctypes as c
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

from bench import HERE, FIXTURES, bind


def main():
    lib = Path(sys.argv[1]).resolve()
    with FIXTURES.open() as stream:
        cases = list(csv.DictReader(stream,delimiter="\t"))
    expected = json.loads((HERE/"build.json").read_text())["sha256"]
    if (len(cases)!=24 or hashlib.sha256(FIXTURES.read_bytes()).hexdigest()!=expected["inputs.tsv"] or
        hashlib.sha256(lib.read_bytes()).hexdigest()!=expected["msiqs.dylib"]):
        raise ValueError("unexpected diagnostic input")
    if len(sys.argv)==3:
        row = cases[int(sys.argv[2])]
        entry = bind(c.CDLL(str(lib)),"fixture_unused_cli",[c.c_int,c.POINTER(c.c_char_p)],c.c_int)
        argv = (c.c_char_p*4)(b"msiqs",b"-vvv",row["n"].encode(),None)
        raise SystemExit(entry(3,argv))
    w = csv.writer(sys.stdout,delimiter="\t",lineterminator="\n")
    w.writerow(("idx","k","relations","rank","base_columns","dependencies","trivial","nontrivial",
                "uncertified","partial_refinements","families","polynomials"))
    for row in cases:
        log = subprocess.check_output([sys.executable,"-B",str(Path(__file__).resolve()),str(lib),row["idx"]],text=True)
        prefix = "# siqs BIDS: "
        counts = re.findall(prefix+r"(\d+) relations processed, rank (\d+)/(\d+), (\d+) dependenc(?:y|ies) "
                            r"\((\d+) trivial, (\d+) nontrivial, (\d+) uncertified\)",log)
        work = re.findall(r"# siqs used (\d+) families, (\d+) polynomials",log)
        leaves = [row[f"p{i}"] for i in range(int(row["k"]))]
        if len(counts)!=1 or len(work)!=1 or log.count(prefix+"complete.")!=1 or log.splitlines()[-1]!=row["n"]+": "+" ".join(leaves):
            raise ValueError(("unexpected stock diagnostic",row["idx"],log))
        partial = re.findall(prefix+r"(\d+) partial refinements",log)
        w.writerow((row["idx"],row["k"],*counts[0],partial[0] if partial else 0,*work[0]))


if __name__ == "__main__":
    main()
