"""Compare wider classical and exact structured searches with equivalent A4 outputs."""
import argparse
import json
from broad_panels import SEEDS,HERE,read_rows
from run import DRIVER,RUST,A4,IMAGE,BRENT,COMBINED,CAPS,ROTATIONS,freeze,manifest,measure
from refined_run import OUT,NEW
BROAD=OUT/"libbroad.dylib"
SEQ=OUT/"libbroad_sequence.dylib"
WIDE=OUT/"libwide_ref.dylib"
BATCH=OUT/"libwide_batch.dylib"
ARMS={"hybrid":("res1",COMBINED),"refined":("res1",NEW),"brent":("res1",BRENT),
      "broad_modest":("res1",BROAD),"broad_full":("res2",BROAD),
      "broad_modest_brent":("res1",SEQ),"broad_full_brent":("res2",SEQ),"layered":("resimage",SEQ),
      "brent8k":("res1",WIDE),"ecmwide":("res2",WIDE),"prefix28":("resimage",WIDE),
      "gcd16_brent":("res1",BATCH),"gcd28":("res2",BATCH),"pari":("parifull",IMAGE)}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("freeze",*SEEDS))
    a=p.parse_args().action
    files=[DRIVER,RUST,A4,IMAGE,BRENT,COMBINED,NEW,BROAD,SEQ,WIDE,BATCH,HERE/"valuation_build.json",
           HERE/"broad_panels.py",HERE/"broad_protocol.md",HERE/"run.py",HERE/"broad_run.py",
           *(HERE/f"{n}_inputs.tsv.gz" for n in SEEDS)]
    cfg=manifest(files,ARMS,CAPS,ROTATIONS)
    if a=="freeze":
        freeze(HERE/"broad_pins.json",cfg)
    else:
        assert json.loads((HERE/"broad_pins.json").read_text())==cfg
        measure(a,SEEDS[a],ARMS,CAPS,ROTATIONS,read_rows(HERE/f"{a}_inputs.tsv.gz"),HERE,"broad")


if __name__=="__main__":
    main()
