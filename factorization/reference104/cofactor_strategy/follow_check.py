"""Check the supplemental retained-general driver, including real A4 calls."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile

from engine_check import BALANCED, MIXED, disable_core_dump

HERE = Path(__file__).resolve().parent


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("runner","a4","output"):
        parser.add_argument(name,type=Path)
    args = parser.parse_args()
    runner, a4 = args.runner.resolve(), args.a4.resolve()
    a4_meta = json.loads((a4.parent/"a4-build.json").read_text())
    bridge = HERE.parent/"pairproof/a4_bridge.c"
    assert digest(a4) == a4_meta["library_sha256"] and digest(bridge) == a4_meta["bridge_sha256"]
    assert "a4_decide(n, 128, &result)" in bridge.read_text()
    audit = {}
    with tempfile.TemporaryDirectory() as name:
        work = Path(name)
        log = work/"calls"
        lib = work/"audit.dylib"
        subprocess.run(["clang","-std=c11","-dynamiclib",str(HERE/"engine_audit.c"),"-o",str(lib)],check=True)
        env = {**os.environ,"REAL_A4PAIR_LIB":str(a4),"A4PAIR_LIB":str(lib),"CROSS_LIB":str(lib),"CALL_LOG":str(log)}
        plans = {}
        for key, stages in (("empty",""),("prefix","cross1"),("real_miss","p1"),("real_hit","ecm12a")):
            path = work/key
            path.write_text(f"96 {stages}\n")
            plans[key] = ["sequence-general",str(path)]

        def check(key, mode, pairs, labels, expected_calls, *, extra=None, failure=None):
            log.write_text("")
            data = "".join(f"{p*q:x}\n" for p,q in pairs)
            result = subprocess.run([str(runner),*mode],input=data,env={**env,**(extra or {})},
                                    text=True,capture_output=True,timeout=25,preexec_fn=disable_core_dump)
            got = [(int(v,16),int(s)) for v,s in (row.split() for row in log.read_text().splitlines())]
            assert [v for v,_ in got]==expected_calls, (key,got,expected_calls)
            if failure:
                assert result.returncode!=0 and failure in result.stderr and not result.stdout, (key,result)
            else:
                assert result.returncode==0, (key,result.stderr)
                actual = [r.split() for r in result.stdout.splitlines()]
                assert len(actual)==len(pairs)
                for row, pair, label in zip(actual,pairs,labels,strict=True):
                    assert len(row)==8 and row[0]==mode[0] and tuple(row[6:])==label,(key,row)
                    assert [int(v,16) for v in row[1:4]] == [pair[0]*pair[1],*sorted(pair)],(key,row)
                assert all(code in (1,2) for _,code in got)
            audit[key] = {"status":result.returncode, "winner_hit":labels,
                          "a4_calls":[[f"{v:x}",code] for v,code in got]}

        pairs=[BALANCED,MIXED]
        calls=[v for pair in pairs for v in sorted(pair)]
        for stage in ("general","retained"):
            check("probe_"+stage,["probe",stage],pairs,[(stage,"1")]*2,[])
        check("empty",plans["empty"],pairs,[("retained1","0")]*2,calls)
        check("direct",["retained1"],pairs,[("retained1","0")]*2,calls)
        check("real_miss_fallback",plans["real_miss"],[MIXED],[("retained1","0")],list(MIXED))
        check("real_prefix",plans["real_hit"],[MIXED],[("ecm12a","1")],list(MIXED))
        check("prefix_error",plans["prefix"],[MIXED],[],[],failure="stage cross1 failed with -1")
        check("a4_error",plans["empty"],[MIXED],[],[MIXED[0]],extra={"INJECT_A4_ERROR":"1"},
              failure="invalid A4/MR verdict -1")
        # Reference solver returning failure must never become a successful miss or a valid pair.
        bad = work/"retained.dylib"
        subprocess.run(["clang","-x","c","-std=c11","-dynamiclib","-","-o",str(bad)],
                       input="int parallel_factor(const void *n, void *p, void *q, unsigned workers) {return 0;}\n",
                       text=True,check=True)
        for label,mode in (("probe",["probe","general"]),("fallback",plans["empty"])):
            check("native_error_"+label,mode,[MIXED],[],[],extra={"PAIRPROOF_REFERENCES":str(work)},
                  failure="reference failed")
    args.output.write_text(json.dumps({"runner_sha256":digest(runner), "a4_sha256":digest(a4),
                                      "a4_bridge_sha256":digest(bridge), "cases":audit},indent=2)+"\n")
    print(f"Passed {len(audit)} supplemental checks")


if __name__=="__main__":
    main()
