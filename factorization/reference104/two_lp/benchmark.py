"""Compare complete one- and two-large-prime SIQS requests on a fixed balanced panel."""
import argparse
import json
from pathlib import Path
import random
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent),str(HERE.parent/"sieve_norm")]
from sieve_norm.benchmark import timed_block
from two_lp_panel import WIDTHS
from wider_sign.study import A4, REF, read, save, sha


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("scratch",type=Path)
    ap.add_argument("--providers",type=Path,default=Path("/private/tmp/qs-twolp"))
    ap.add_argument("--runner",type=Path,default=Path("/private/tmp/qs-norm-runner/runner"))
    ap.add_argument("--tifa",type=Path,default=Path("/private/tmp/qs-widersign-moment/balanced"))
    args = ap.parse_args()
    args.scratch.mkdir(parents=True,exist_ok=True)
    external = args.scratch/"upstream"
    external.mkdir(exist_ok=True)
    lib = external/"retained.dylib"
    upstream = (REF/"msiqs.dylib").resolve(strict=True)
    if not lib.exists():
        lib.symlink_to(upstream)
    assert lib.resolve(strict=True)==upstream
    names = ("one","two","two_small","rational","narrow","cap2","coarse_one")
    arms = {name:args.providers/name for name in names}
    arms.update(signed_tifa=args.tifa,upstream=external)
    files = {args.runner,A4,Path(__file__),HERE/"protocol.md",HERE/"inputs.tsv",HERE/"two_lp_panel.py",
             HERE/"analyze.py",HERE.parent/"sieve_norm/benchmark.py",HERE/"rational-build.json",
             HERE/"native-build.json"}
    for directory in arms.values():
        files.add((directory/"retained.dylib").resolve(strict=True))
        files.update(directory.glob("*.dylib"))
    config = {str(p.resolve()):sha(p) for p in sorted(files)}
    freeze = args.scratch/"config.json"
    if freeze.exists() and json.loads(freeze.read_text()) != config:
        raise ValueError("changed input, provider or protocol")
    freeze.write_text(json.dumps(config,sort_keys=True,indent=2)+"\n")
    panel = read(HERE/"inputs.tsv")
    obs, receipts = [], []
    for rep in range(3):
        for wi,bits in enumerate(WIDTHS):
            selected = [r for r in panel if int(r["bits"])==bits]
            cases = [r for r in selected if r["group"]=="balanced"]
            random.Random(f"exterior-cases/{rep}/{bits}").shuffle(cases)
            warm = [r for r in selected if r["group"]=="warm"][rep%2]
            for w in ((1,2) if (rep+wi)%2==0 else (2,1)):
                order = list(arms)
                random.Random(f"exterior-arms/{rep}/{bits}/{w}").shuffle(order)
                for arm in order:
                    path = args.scratch/f"block-{rep}-{bits}-{w}-{arm}.json"
                    if not path.exists():
                        info = dict(repeat=rep,bits=bits,workers=w,arm=arm)
                        result = timed_block(args.runner,info,arms[arm],f"retained{w}",[warm]+cases)
                        tmp = path.with_suffix(".tmp")
                        tmp.write_text(json.dumps(result))
                        tmp.replace(path)
                    calls,receipt = json.loads(path.read_text())
                    obs.extend(calls)
                    receipts.append(receipt)
            print(f"Rotation {rep+1}, {bits} bits complete",flush=True)
    save(HERE/"calls.tsv.gz",list(obs[0]),obs)
    save(HERE/"blocks.tsv",list(receipts[0]),receipts)
    (HERE/"measurement-pins.json").write_text(freeze.read_text())
    if any(r["status"]!="0" or r["requested"]!=r["returned"] for r in receipts):
        raise ValueError("incomplete requests in blocks.tsv")


if __name__=="__main__":
    main()
