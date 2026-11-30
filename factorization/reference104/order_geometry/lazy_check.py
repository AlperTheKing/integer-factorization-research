"""Check the eager and lazy CADO adapters in separate resident processes."""
import argparse
import concurrent.futures
import csv
import ctypes as ct
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import threading

HERE = Path(__file__).resolve().parent
PANEL = HERE.parent/"pairproof/inputs.tsv"
STAGES = "p1 pplus27 pplus65 ecm12a ecm12b ecm16 ecmsigma default".split()
MASK = (1<<64)-1

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def rows():
    with PANEL.open() as f:
        chosen = [r for r in csv.DictReader(f,delimiter="\t") if r['panel']=='e' and int(r['idx'])<2]
    assert len(chosen)==24
    pairs = {r['n_hex']:(int(r['p_hex'],16),int(r['q_hex'],16)) for r in chosen}
    return pairs

def in_process(path,variant):
    lib = ct.CDLL(str(path.resolve()))
    word = ct.c_uint64
    wordptr = ct.POINTER(word)
    lib.facul_prepare.argtypes = []
    lib.facul_open.argtypes = [word,word]
    lib.facul_open.restype = ct.c_void_p
    lib.facul_close.argtypes = [ct.c_void_p]
    lib.facul_close.restype = None
    lib.facul_apply.argtypes = [ct.c_void_p,ct.c_char_p,wordptr,wordptr]
    lib.facul_stage.argtypes = [ct.c_char_p,word,word,wordptr,wordptr]
    if variant=="parallel-prepare":
        lib.facul_prepare_default.argtypes = []
        workers=8
        gate=threading.Barrier(workers)
        def prepare(i):
            gate.wait()
            return lib.facul_prepare() if i%2==0 else lib.facul_prepare_default()
        with concurrent.futures.ThreadPoolExecutor(workers) as pool:
            assert list(pool.map(prepare,range(workers)))==[0]*workers
    assert lib.facul_prepare()==0
    assert not lib.facul_open(127,MASK) and not lib.facul_open(128,2)
    results = {}
    for text,(p,q) in rows().items():
        n = int(text,16)
        ctx=lib.facul_open(n>>64,n&MASK)
        assert ctx
        try:
            decisions=[]
            for name in STAGES:
                stage=name.encode()
                hi,lo=word(),word()
                status=lib.facul_apply(ctx,stage,ct.byref(hi),ct.byref(lo))
                d=(hi.value<<64)|lo.value
                assert (status==1 and d in (p,q)) or (status==0 and d==0)
                assert lib.facul_stage(stage,n>>64,n&MASK,ct.byref(hi),ct.byref(lo))==status
                assert (hi.value<<64)|lo.value==d
                decisions.append([status,f'{d:x}'])
            assert lib.facul_apply(ctx,b'no-stage',ct.byref(hi),ct.byref(lo))==-1
            results[text]=decisions
        finally:
            lib.facul_close(ctx)
    return results

def main():
    if len(sys.argv)>1 and sys.argv[1]=='probe':
        print(json.dumps(in_process(Path(sys.argv[2]),sys.argv[3]),sort_keys=True))
        return
    parser=argparse.ArgumentParser(description=__doc__)
    for arg in ('eager','lazy','output'):
        parser.add_argument(arg,type=Path)
    args=parser.parse_args()
    def run(path,variant):
        return json.loads(subprocess.check_output([sys.executable,'-B',str(Path(__file__).resolve()),
                         'probe',str(path),variant],text=True))
    baseline=run(args.eager,'eager')
    assert run(args.lazy,'lazy')==baseline
    assert run(args.lazy,'parallel-prepare')==baseline
    counts={stage:sum(row[k][0] for row in baseline.values()) for k,stage in enumerate(STAGES)}
    results=dict(pinned_eager_sha256=digest(args.eager),lazy_sha256=digest(args.lazy),
                 inputs_sha256=digest(PANEL),checker_sha256=digest(Path(__file__)),
                 historical_semiprimes=len(baseline),stages=STAGES,
                 split_counts=counts,observations_per_process=len(baseline)*len(STAGES)*2,
                 resident_processes=3,distinct_decisions=baseline)
    args.output.write_text(json.dumps(results,indent=2)+'\n')
    print(f'{len(baseline)*len(STAGES)} stage/input outcomes matched in all three processes (cached and fresh each)')

if __name__=='__main__':
    main()
