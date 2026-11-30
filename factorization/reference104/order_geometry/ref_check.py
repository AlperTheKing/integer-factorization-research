"""Compare native divisors with independently certified synthetic reference labels."""
import argparse
import csv
import ctypes
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
NAMES = ("smalltecm", "smalledw", "smallone", "smallfour", "smallpre", "smallkmpqs", "smallauto")

def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("library",type=Path)
    cli.add_argument("output",type=Path)
    args = cli.parse_args()
    call = ctypes.CDLL(str(args.library.resolve())).cross_probe
    call.argtypes = (ctypes.c_char_p, ctypes.c_char_p, ctypes.c_char_p)
    call.restype = ctypes.c_int
    corpus = HERE.parent/"pairproof/inputs.tsv"
    with corpus.open() as f:
        rows = [r for r in csv.DictReader(f,delimiter="\t") if r["panel"]=="e" and r["idx"]=="0"]
    assert len(rows)==12
    cases = [(int(r["p_hex"],16),int(r["q_hex"],16)) for r in rows]
    # A small prime outside the common training shapes, and exact powers in the
    # two QS arms (YAFU's naked KMPQS assumes nonpowers).
    cases += [(3,(1<<89)-1),(31,(1<<89)-1),(9973,(1<<89)-1)]
    counts = {s:{"hits":0,"misses":0} for s in NAMES}
    def probe(s,n):
        out = ctypes.create_string_buffer(80)
        rc = call(s.encode(),n.encode(),out)
        return rc, int(out.value,16) if out.value else 0
    for p,q in cases:
        text = format(p*q,"x")
        for stage in NAMES:
            rc, d = probe(stage,text)
            assert (rc==1 and d in (p,q)) or (rc==0 and d==0), (stage,p,q,rc,d)
            assert probe(stage,text)==(rc,d), (stage,p,q)
            if stage in ("smallauto","smallkmpqs"):
                assert rc==1
            if stage=="smallpre":
                assert rc==int(min(p,q)<=9973)
            counts[stage]["hits" if rc else "misses"]+=1
    for p,e in [((1<<61)-1,2),(524287,5)]:
        for stage in ("smallauto","smallkmpqs"):
            rc,d=probe(stage,format(p**e,"x"))
            assert rc==1 and 1<d<p**e and p**e % d==0
    for n in ["","1","103","2"*32,"1"*33,"invalid","54 18"]:
        assert probe("smallauto",n)==(-1,0)
    assert probe("other",format(cases[0][0]*cases[0][1],"x"))==(-1,0)
    assert probe("smallauto",format((1<<89)-1,"x"))==(0,0)
    assert probe("smallkmpqs",format((1<<89)-1,"x"))==(0,0)
    result = {"semiprimes":len(cases),"repeat_calls":2*len(cases)*len(NAMES),"native_results":counts,
              "power_cases":4,"rejected_abi_inputs":8,"prime_cases":2,
              "library_sha256":hashlib.sha256(args.library.read_bytes()).hexdigest(),
              "corpus_sha256":hashlib.sha256(corpus.read_bytes()).hexdigest()}
    args.output.write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result))
if __name__=="__main__":
    main()
