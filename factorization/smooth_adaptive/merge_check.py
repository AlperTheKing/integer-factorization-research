"""Check the merged certificate, its original scalar delegate and both parallel releases."""
from concurrent.futures import ThreadPoolExecutor
import ctypes as c
import csv
import gzip
import json

from kernel_build import HERE, OUT, sha
from kernel_check import bind, generated
from ref_check import P, PRIMES, U, Z, read_z, set_z

MERGED = OUT / "libsa_merge.dylib"


def binding():
    lib = c.CDLL(str(MERGED))
    for name, types, ret in [
        ("sa_new",[U],P),("sa_free",[P],None),
        ("sa_extract",[P,P,c.POINTER(U),P,U],c.c_int),
        ("sa_merge_stats",[P,c.POINTER(c.c_uint64)],None),
    ]:
        f = getattr(lib,name)
        f.argtypes, f.restype = types,ret
    return lib


def panel_cases():
    cases = []
    for panel in ("discovery","confirmation"):
        with gzip.open(HERE/f"{panel}_inputs.tsv.gz","rt") as f:
            for row in csv.DictReader(f,delimiter="\t"):
                if row["role"] != "formal":
                    continue
                factors = {int(p,16):int(e) for p,e in (s.split("^") for s in row["factors"].split(","))}
                n = int(row["n_hex"],16)
                r = n
                es = []
                for p in PRIMES:
                    es.append(factors.get(p,0))
                    r //= p**es[-1]
                cases.append((n,es,r))
    return cases


def run_set(g, base, lib, cases, cap, check_errors=False):
    gz_init = getattr(g,"__gmpz_init")
    gz_clear = getattr(g,"__gmpz_clear")
    source, result = Z(), Z()
    gz_init(c.byref(source))
    gz_init(c.byref(result))
    ctx = lib.sa_new(4)
    old = base.sa_new(4)
    assert ctx and old
    out = (U*168)()
    try:
        for i,(n,es,remain) in enumerate(cases):
            alias = i%17 == 0
            target = c.byref(source if alias else result)
            for candidate, state in ((lib,ctx),(base,old)):
                set_z(g,source,n)
                assert candidate.sa_extract(state,c.byref(source),out,target,cap)==1,(i,cap,n.bit_length())
                assert list(out)==es and read_z(g,target)==remain,(i,cap,n.bit_length())
                if not alias:
                    assert read_z(g,c.byref(source))==n
        if check_errors:
            for x in (0,-9):
                set_z(g,source,x)
                assert lib.sa_extract(ctx,c.byref(source),out,c.byref(result),cap)==0
            set_z(g,source,77)
            assert lib.sa_extract(ctx,c.byref(source),out,c.byref(result),3)==0
        counters = (c.c_uint64*5)()
        lib.sa_merge_stats(ctx,counters)
        low,high,fallback,small,jobs = counters
        if cap==1:
            assert tuple(counters)==(0,0,0,0,0)
        else:
            assert low+high+fallback==jobs and jobs+small==len(cases)
        return dict(calls=len(cases), merged_low=low,merged_interval=high,
                    merged_fallback=fallback,word=small,parallel_jobs=jobs)
    finally:
        lib.sa_free(ctx)
        base.sa_free(old)
        gz_clear(c.byref(source))
        gz_clear(c.byref(result))


def main():
    g,base = bind()
    lib = binding()
    assert not lib.sa_new(3)
    fixtures = generated()
    all_rows = []
    for name,cases in [("edge",fixtures),("formal_prior_inputs",panel_cases())]:
        for cap in (1,2):
            r = run_set(g,base,lib,cases,cap,True)
            if cap==2:
                assert min(r[k] for k in ("merged_low","merged_interval","merged_fallback"))>0
            all_rows.append(dict(dataset=name,workers=cap,**r))
    sample = panel_cases()[::5]
    with ThreadPoolExecutor(max_workers=2) as executor:
        tasks = [executor.submit(run_set,g,base,lib,sample[i::2],2) for i in range(2)]
        for i,t in enumerate(tasks):
            all_rows.append(dict(dataset="concurrent_"+str(i),workers=2,**t.result()))
    obj = dict(merged_release=sha(MERGED),base_release=sha(OUT/"libsa_kernel.dylib"),
               checker=sha(HERE/"merge_check.py"),checks_per_release=sum(r["calls"] for r in all_rows),
               cases=all_rows)
    (HERE/"merge_check.json").write_text(json.dumps(obj,indent=2)+"\n")
    print(json.dumps(obj,indent=2))


if __name__=="__main__":
    main()
