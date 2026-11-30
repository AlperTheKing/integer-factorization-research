"""Observe A4 calls and errors at the shared-library boundary of the shipped runner."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import resource
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
BALANCED = (0xb1517ec2d5fb, 0xdba12fae52d1)
MIXED = (0xd1b9d, 0xcc8500f5c5537771791)


def disable_core_dump():
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("runner", type=Path)
    cli.add_argument("a4", type=Path)
    cli.add_argument("output", type=Path, help="JSON record including driver and A4 hashes")
    args = cli.parse_args()
    runner, real_a4 = args.runner.resolve(), args.a4.resolve()
    cases = {}
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        lib = work / "audit.dylib"
        subprocess.run(["clang", "-std=c11", "-dynamiclib", str(HERE/"engine_audit.c"), "-o", str(lib)],check=True)
        log = work / "calls.log"
        plan = work / "plan"
        plan.write_text("96 tifa_ec\n")
        miss = work / "fallback"
        miss.write_text("96\n")
        env = {**os.environ, "A4PAIR_LIB":str(lib), "REAL_A4PAIR_LIB":str(real_a4),
               "CROSS_LIB":str(lib), "CALL_LOG":str(log)}

        def check(name, mode, pair, want_calls, *, extra=None, error=None):
            log.write_text("")
            n = pair[0] * pair[1]
            call = subprocess.run([str(runner), *mode], input=f"{n:x}\n", env={**env, **(extra or {})},
                                  capture_output=True, text=True, timeout=25, preexec_fn=disable_core_dump)
            observed = [(int(a,16),int(b)) for a,b in (s.split() for s in log.read_text().splitlines())]
            assert [a for a,_ in observed] == want_calls, (name, observed, want_calls, call.stderr)
            if error:
                assert call.returncode != 0 and not call.stdout and error in call.stderr, (name, call)
            else:
                assert call.returncode == 0, (name, call.stderr)
                result = call.stdout.split()
                assert len(result)==8 and int(result[1],16)==n, (name, result)
                assert [int(k,16) for k in result[2:4]] == sorted(pair), (name, result)
                assert all(v in (1,2) for _,v in observed)
            cases[name] = {"calls": [[f"{k:x}",v] for k,v in observed], "status": call.returncode,
                           "winner": call.stdout.split()[6] if not error else None}
            return [v for _,v in observed]

        for shape,pair in (("balanced",BALANCED),("mixed",MIXED)):
            for name,mode in (("sequence",["sequence",str(plan)]),("parallel",["parallel",str(plan)]),
                              ("empty_sequence",["sequence",str(miss)]), ("single",["single","tifa_ec"])):
                check(f"{shape}_{name}",mode,pair,sorted(pair))
            check(f"{shape}_probe",["probe","sieve"],pair,[])
        for mode in ("stock1","stock2","retained1","retained2","sieve","sieve2","race","switch",
                     "flint1","parifactor1","msiqs1","cado"):
            check(mode,[mode],MIXED,sorted(MIXED))
        # Exact divisibility alone would let a composite cofactor pass here.
        q=(1<<89)-1
        v = check("composite_factor",["single","cross1"],(9,q),[9,q],
                  extra={"INJECT_DIVISOR":"9"}, error="expected two distinct prime factors")
        assert v[0]==0 and v[1] in (1,2)
        p=BALANCED[0]
        check("square_outside_domain",["single","cross1"],(p,p),[p,p],
              extra={"INJECT_DIVISOR":f"{p:x}"},error="expected two distinct prime factors")
        check("native_search_error",["single","cross1"],MIXED,[],error="stage cross1 failed with -1")
        check("invalid_returned_divisor",["single","cross1"],MIXED,[],
              extra={"INJECT_DIVISOR":"2"},error="invalid divisor")
        v = check("native_a4_error",["single","cross1"],MIXED,[MIXED[0]],
                  extra={"INJECT_DIVISOR":f"{MIXED[0]:x}", "INJECT_A4_ERROR":"1"},
                  error="invalid A4/MR verdict -1")
        assert v == [-1]
    record = {"runner_sha256":hashlib.sha256(runner.read_bytes()).hexdigest(),
              "a4_sha256":hashlib.sha256(real_a4.read_bytes()).hexdigest(), "cases":cases}
    args.output.write_text(json.dumps(record,indent=2)+"\n")
    print(f"Passed {len(cases)} checks; wrote {args.output}")


if __name__ == "__main__":
    main()
