"""Verify the published ECPP chain hash and primality for each wide input off the clock."""
import argparse
import gzip
import hashlib
import subprocess
from pathlib import Path
from study import read, write


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ("inputs","chains","verifier","out"):
        parser.add_argument(key,type=lambda s:Path(s).resolve())
    args=parser.parse_args()
    rows=[]
    for r in read(args.inputs):
        width=r["bits"]
        label=f"holdout_{width}-{int(r['source_line']):03d}.json.gz"
        chain=gzip.decompress((args.chains/label).read_bytes())
        assert hashlib.sha256(chain).hexdigest()==r["chain_sha256"]
        q=int(r["q_hex"],16)
        checked=subprocess.run([args.verifier,str(q)],input=chain,capture_output=True,check=True)
        assert checked.stdout.strip()==b"valid"
        rows.append(dict(bits=width,idx=r["idx"],source_line=r["source_line"],
                         q_hex=r["q_hex"],chain_sha256=r["chain_sha256"],verdict="valid"))
    write(args.out,rows[0].keys(),rows)
    print(f"Checked {len(rows)} ECPP chains.")
