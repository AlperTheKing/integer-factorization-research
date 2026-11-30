"""Check the complete Auto service, its refusal path and observed thread creation."""
import csv
import gzip
import json
from math import gcd,prod
import os
import subprocess
import sys

from yama_build import HERE,BASE,OUT,digest
sys.path.insert(0,str(BASE/"power_dispatch"))
from tifa_check import A4,RUST,RESIDUAL,validate

def numbers():
    result=[]
    def fixed(name,parts):
        n=prod(p**e for p,e in parts)
        result.append(dict(id=name,n_hex=f"{n:x}",factors=",".join(f"{p:x}^{e}" for p,e in parts),
                           max_exponent=gcd(*(e for p,e in parts)) if parts else 1))
    fixed("unit",[])
    fixed("small_prime",[(3,1)])
    fixed("mixed_repeats",[(2,7),(3,4),(17,3),(65537,2)])
    fixed("odd_repeated_composite",[(1000003,3),(1000033,3)])
    fixed("large_prime",[(2**127-1,1)])
    fixed("upper_supported",[(2,510),(3,1)])
    fixed("over_width",[(2,519),(3,2),(5,1)])
    source=BASE/"siqs_stages/confirmation_inputs.tsv.gz"
    with gzip.open(source,"rt") as f:
        result += [r for r in csv.DictReader(f,delimiter="\t") if r["id"] in {
           "o-192-0","o-192-2","o-196-3","o-200-6","o-204-5","p-192-0","p-196-1","p-200-2","p-204-4"}]
    assert len(result)==16
    return result

def main():
    build=json.loads((HERE/"yama_build.json").read_text())
    assert all(digest(__import__("pathlib").Path(p))==v for p,v in build["sha256"].items())
    observer_src=BASE/"siqs_selection/mainline_threads.c"
    observer=OUT/"thread_observer.dylib"
    subprocess.run(["clang","-O2","-dynamiclib",str(observer_src),"-o",str(observer)],check=True)
    env=dict(os.environ,RESIDUE_LIB=str(RESIDUAL),PROBE_ROTATION_SEED="835129",OMP_NUM_THREADS="1")
    checked_env=dict(env,DYLD_INSERT_LIBRARIES=str(observer))
    # Confirm macOS honoured the observer before attributing zero helper creations to the solver.
    code=OUT/"worker_probe.c"
    code.write_text('#include <pthread.h>\nstatic void *work(void *x){return x;}\nint main(void){'
                    'pthread_t t; return pthread_create(&t,0,work,0) || pthread_join(t,0);}\n')
    subprocess.run(["clang","-O2",str(code),"-o",str(OUT/"worker_probe")],check=True)
    probe=subprocess.run([OUT/"worker_probe"],env=checked_env,capture_output=True,text=True,check=True)
    assert probe.stderr.startswith("MAIN_CREATE\t")
    release=OUT/"driver"
    samples=[]
    def run(path,group,expected_fallback):
        proc=subprocess.run([path,"tifafull","1",RUST,A4],input="".join(c["n_hex"]+"\n" for c in group),
            capture_output=True,text=True,env=checked_env,timeout=30,check=True)
        setup,*raw,rss=proc.stdout.splitlines()
        assert setup.startswith("setup\t") and rss.startswith("rss\t") and len(raw)==len(group)
        assert not proc.stderr,proc.stderr
        for c,line in zip(group,raw,strict=True):
            f=line.split("\t");n=int(c["n_hex"],16)
            validate(f,c["factors"],int(c["max_exponent"]),n,"tifa")
            assert int(f[14])==expected_fallback(c)
            samples.append(dict(id=c["id"],program=path.name,n_hex=c["n_hex"],verified_factors=f[8],
                                a4_calls=int(f[7]),factor_calls=int(f[13]),fallbacks=int(f[14])))
    cases=numbers()
    run(release,cases,lambda c:int(c["id"]=="over_width"))
    # Substitute only an in-range upstream refusal. All release C validation and PARI code is shared.
    stub=OUT/"refusal.c"
    stub.write_text('#include <stdint.h>\n#include <stddef.h>\nint32_t yama_auto(const uint64_t (*w)[8],'
                    'uint64_t (*v)[8],size_t count){(void)w;(void)v;(void)count;return 0;}\n')
    cmd=build["commands"][-1].copy()
    cmd[cmd.index(str(OUT/"libyama_auto.dylib"))]=str(stub)
    cmd[-1]=str(OUT/"refusal_driver")
    subprocess.run(cmd,check=True)
    run(OUT/"refusal_driver",[cases[1],cases[2]],lambda _:1)
    record=dict(cases=samples,ordinary=9,observed_helper_creations=0,positive_observer_control=probe.stderr.strip(),
                audited_input_sha256=digest(BASE/"siqs_stages/confirmation_inputs.tsv.gz"),
                sha256={str(p):digest(p) for p in (HERE/"yama_check.py",HERE/"yama_build.json",release,observer_src,observer,stub)},
                a4_sha256=digest(A4))
    (HERE/"yama_check.json").write_text(json.dumps(record,indent=2)+"\n")
    print(len(samples),"complete checks,",sum(r["a4_calls"] for r in samples),"A4")

if __name__=="__main__":main()
