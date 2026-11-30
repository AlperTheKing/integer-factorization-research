"""Compare the uncancelled curve order, cancel after completed curves, and trace A4 calls.

Only the Edwards worker's post-signal work is bounded by one curve plus
setup/cleanup. The competing SIQS worker has its own poll points and a
descheduled worker or a blocked caller can delay retirement in wall time.
"""
import argparse
import csv
import ctypes
import hashlib
import json
import os
import platform
import subprocess
import tempfile
import threading
from collections import Counter
from pathlib import Path

HERE=Path(__file__).resolve().parent
CB=ctypes.CFUNCTYPE(ctypes.c_int,ctypes.c_void_p)

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ["reference","race_build","a4"]:
        cli.add_argument(name,type=lambda s:Path(s).resolve())
    args=cli.parse_args()
    out=args.race_build
    apple=platform.system()=="Darwin"
    filename="libedwardsrace.dylib" if apple else "libedwardsrace.so"
    newer=ctypes.CDLL(str(out/filename)).race_edwards
    newer.argtypes=[ctypes.c_char_p,ctypes.c_void_p,CB,ctypes.c_void_p]
    newer.restype=ctypes.c_int
    prior=ctypes.CDLL(str(args.reference)).cross_probe
    prior.argtypes=[ctypes.c_char_p,ctypes.c_char_p,ctypes.c_void_p]
    prior.restype=ctypes.c_int
    corpus=HERE.parent/"pairproof/inputs.tsv"
    with corpus.open() as f:
        rows=[r for r in csv.DictReader(f,delimiter="\t") if r["panel"]=="e" and int(r["idx"])<4]
    assert len(rows)==48
    counts=Counter()
    observed=[]
    for row in rows:
        text=row["n_hex"].encode()
        before=ctypes.create_string_buffer(80)
        old=prior(b"smalledw",text,before)
        polls=[]
        def continuing(_):
            polls.append(None)
            return 0
        after=ctypes.create_string_buffer(80)
        new=newer(text,after,CB(continuing),None)
        assert (new,after.value)==(old,before.value)
        assert (not old and len(polls)==45) or (old==1 and 2<=len(polls)<=45 and after.value.decode() in [row["p_hex"],row["q_hex"]])
        counts[row["bits"],old]+=1
        observed.append((row["n_hex"],len(polls),old))
    prime=format((1<<127)-1,"x").encode()
    full=ctypes.create_string_buffer(80)
    assert newer(prime,full,CB(),None)==0 and not full.value
    # A live worker waits at a recorded poll so a second thread can set the
    # cancellation flag after a known number of fully processed curves.
    stops=[]
    for limit in [1,2,3,4,9,45]:
        waiting,resume=threading.Event(),threading.Event()
        polls=[]
        def hooked(_):
            polls.append(None)
            if len(polls)==limit:
                waiting.set()
                resume.wait(2)
                return 1
            return 0
        result=[]
        factor=ctypes.create_string_buffer(80)
        thread=threading.Thread(target=lambda:result.append(newer(prime,factor,CB(hooked),None)))
        thread.start()
        assert waiting.wait(2)
        resume.set()
        thread.join(2)
        assert not thread.is_alive() and result==[0] and not factor.value and len(polls)==limit,(limit,result,polls)
        stops.append(dict(polls=limit,completed_curves=max(0,limit-2)))
    for bad in [b"",b"abg",b"1",b"2"*32,b"f"*33]:
        f=ctypes.create_string_buffer(80)
        assert newer(bad,f,CB(),None)==-1 and not f.value
    audit=HERE.parent/"cofactor_strategy/engine_audit.c"
    modes={}
    with tempfile.TemporaryDirectory() as name:
        tmp=Path(name)
        interpose=tmp/("audit.dylib" if apple else "audit.so")
        opts=["-dynamiclib"] if apple else ["-shared","-fPIC","-ldl"]
        subprocess.run(["clang","-std=c11",str(audit),*opts,"-o",str(interpose)],check=True)
        picks=[r for r in rows if r["idx"]=="0"]
        text="".join(r["n_hex"]+"\n" for r in picks)
        log=tmp/"log"
        for mode in ["race","switch"]:
            log.write_text("")
            env={**os.environ,"A4PAIR_LIB":str(interpose),"REAL_A4PAIR_LIB":str(args.a4),"CALL_LOG":str(log)}
            run=subprocess.run([str(out/"runner"),mode],input=text,env=env,text=True,capture_output=True,timeout=15,check=True)
            lines=run.stdout.splitlines()
            assert len(lines)==len(picks)
            winners=Counter()
            for row,line in zip(picks,lines):
                label,n,p,q,wall,cpu,winner,hit=line.split()
                assert (label,n,p,q)==(mode,row["n_hex"],row["p_hex"],row["q_hex"])
                assert int(p,16)*int(q,16)==int(n,16)
                assert hit==str(int(winner=="edwards_ec"))
                if mode=="switch" and int(row["bits"])>112: assert winner=="general"
                winners[winner]+=1
            calls=[(int(f,16),int(v)) for f,v in (s.split() for s in log.read_text().splitlines())]
            expect=[int(r[k],16) for r in picks for k in ["p_hex","q_hex"]]
            assert [v for v,_ in calls]==expect and all(s in (1,2) for _,s in calls)
            modes[mode]=dict(requests=len(picks),a4_calls=len(calls),winners=dict(winners))
    report=dict(uncancelled_matches=len(observed),hits_by_width={f"{w}-{h}":c for (w,h),c in sorted(counts.items())},
                callback_boundaries=stops,malformed=5,completed_modes=modes,
                max_schedule_curves=44,callback_polls_with_no_hit=45,
                sha256={str(p):digest(p) for p in [corpus,args.reference,out/filename,out/"runner",args.a4,audit,Path(__file__)]})
    (out/"race-check.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report,indent=2))
if __name__=="__main__":
    main()
