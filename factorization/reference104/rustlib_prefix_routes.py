"""Recover the upstream automatic route on the original 18 faster cases, outside timing."""
import argparse
import csv
from pathlib import Path
import re
import subprocess

HERE = Path(__file__).resolve().parent


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("ymqs", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    with (HERE/"rustlib_prefix-replay.tsv").open() as f:
        winners = {(r["seed"],r["id"]): int(r["full_hit"]) for r in csv.DictReader(f,delimiter="\t")
                   if r["upstream_auto_won"]=="1"}
    with (HERE.parent/"tifa104/root_product-inputs.tsv").open() as f, args.output.open("x") as dest:
        writer = csv.writer(dest,delimiter="\t",lineterminator="\n")
        writer.writerow(("seed","id","bits","route","curve_number","curves_in_batch"))
        for r in csv.DictReader(f,delimiter="\t"):
            key = (r["seed"],r["id"])
            if key not in winners:
                continue
            cmd = [args.ymqs,"--verbose","info","--threads","1",str(int(r["n_hex"],16))]
            res = subprocess.run(cmd,capture_output=True,text=True,check=True,timeout=30)
            assert sorted(map(int,res.stdout.split()))==[int(r["p_hex"],16),int(r["q_hex"],16)]
            if winners[key]:
                assert re.search(r"Pollard P-1 success with factors \[\d+",res.stderr)
                assert "Attempting ECM" not in res.stderr
                route,curve,total = "p-1", 0, 0
            else:
                assert res.stderr.count("Attempting ECM with ")==1
                assert "Attempting ECM with 8 curves B1=200 B2=7.7e3" in res.stderr
                match = re.search(r"ECM found factors \[\d+\] at curve (\d+)/(\d+)",res.stderr)
                assert match and "Selected multiplier" not in res.stderr
                route,curve,total = "ECM", *map(int,match.groups())
            writer.writerow((*key,r["bits"],route,curve,total))


if __name__ == "__main__":
    main()
