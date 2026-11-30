"""Freeze and measure matched post-divisor policies in the unchanged full driver."""
from pathlib import Path
import argparse
import json
from refinement_panels import SEEDS, HERE, read_rows
from run import DRIVER, RUST, A4, IMAGE, BRENT, COMBINED, CAPS, ROTATIONS, freeze, manifest, measure
from study import sha

OUT=Path("/private/tmp/factor-power-sequence")
NEW=OUT/"librefined.dylib"
STOCK=OUT/"librefined_stock.dylib"
ARMS={"hybrid":("res1",COMBINED),"brent":("res1",BRENT),"refined":("res1",NEW),
      "brent_refined":("res2",NEW),"stock_refined":("res1",STOCK),"brent_stock":("res2",STOCK),
      "tree":("trial",IMAGE),"pari":("parifull",IMAGE)}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("freeze",*SEEDS))
    a=parser.parse_args().action
    files=[DRIVER,RUST,A4,IMAGE,BRENT,COMBINED,NEW,STOCK,OUT/"libresidual_brent.dylib",
           HERE/"refinement_protocol.md",HERE/"refinement_panels.py",HERE/"run.py",Path(__file__),
           *(HERE/f"{p}_inputs.tsv.gz" for p in SEEDS)]
    # The refinement provider may be built in a different temporary directory.
    import os
    for key in ("SEQUENCE_REFINE_LIB","SEQUENCE_IMAGE_LIB","SEQUENCE_BRENT_LIB"):
        os.environ.pop(key,None)
    cfg=manifest(files,ARMS,CAPS,ROTATIONS)
    extra=HERE/"valuation_build.json"
    cfg["valuation_build"]=sha(extra.read_bytes())
    if a=="freeze":
        freeze(HERE/"refinement_pins.json",cfg)
    else:
        assert json.loads((HERE/"refinement_pins.json").read_text())==cfg
        measure(a,SEEDS[a],ARMS,CAPS,ROTATIONS,read_rows(HERE/f"{a}_inputs.tsv.gz"),HERE,"refine")


if __name__=="__main__":
    main()
