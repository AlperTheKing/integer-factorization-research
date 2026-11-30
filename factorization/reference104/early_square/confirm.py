"""Freeze and run the four-arm independent confirmation with a common A4 driver."""
import argparse
import gzip
import json
import os
from pathlib import Path
import random
import sys
import time

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from wider_sign.study import A4, EMPTY, child, read, save, sha
from confirm_panel import WIDTHS

ARMS=("stock","deferred","tifa","yama")
KEYS=("repeat","bits","workers","arm")
CALL=(*KEYS,"seed","group","index","n_hex","p_hex","q_hex","wall_ns","cpu_ns","p_status","q_status","factor_ns","a4_ns")
BLOCK=(*KEYS,"requested","returned","valid","status","block_ns","peak_rss_bytes","host_busy_pct","diagnostic")
FAIL=(*KEYS,"seed","group","n_hex","reason")


def schedule(panel):
    for rep in range(3):
        for wi,bits in enumerate(WIDTHS):
            group=[r for r in panel if int(r["bits"])==bits]
            cases=[r for r in group if r["group"]=="balanced"]
            warm=sorted((r for r in group if r["group"]=="warm"),key=lambda r:r["seed"])
            assert len(cases)==6 and len(warm)==2
            random.Random(f"confirm-input/{bits}/{rep}").shuffle(cases)
            rows=[warm[(rep+wi)%2],*cases]
            for cap in ((1,2) if (rep+wi)%2==0 else (2,1)):
                arms=list(ARMS)
                random.Random(f"confirm-method/{bits}/{cap}/{rep}").shuffle(arms)
                for arm in arms:
                    yield dict(repeat=rep,bits=bits,workers=cap,arm=arm),rows


def parse(block, rows, lines):
    calls,failures=[],[]
    for i,r in enumerate(rows):
        try:
            if i>=len(lines): raise ValueError("missing")
            mode,n,p,q,wall,cpu,ps,qs,factor,a4=lines[i].split()
            if mode!=f"retained{block['workers']}" or [n,p,q]!=[r[k] for k in ("n_hex","p_hex","q_hex")]:
                raise ValueError("unexpected mode, input or factors")
            if int(p,16)*int(q,16)!=int(n,16) or ps not in ("1","2") or qs not in ("1","2"):
                raise ValueError("product or A4 check")
            wall,cpu,factor,a4=map(int,(wall,cpu,factor,a4))
            if min(cpu,factor,a4)<=0 or factor+a4>wall:
                raise ValueError("timer mismatch")
            calls.append(dict(**block,seed=r["seed"],group=r["group"],index=r["index"],n_hex=n,p_hex=p,
                              q_hex=q,wall_ns=wall,cpu_ns=cpu,p_status=ps,q_status=qs,factor_ns=factor,a4_ns=a4))
        except ValueError as e:
            failures.append(dict(**block,seed=r["seed"],group=r["group"],n_hex=r["n_hex"],reason=str(e)))
    if len(lines)>len(rows):
        failures.append(dict(**block,seed="",group="",n_hex="",reason="extra lines"))
    return calls,failures


def dispatch(runner,provider,block,rows,reason):
    if reason:
        return dict(lines=[],status="unavailable",diagnostic=reason,block_ns=0,peak_rss_bytes=0,host_busy_pct="")
    env=dict(os.environ,PAIRPROOF_REFERENCES=str(provider),A4PAIR_LIB=str(A4),
             OMP_NUM_THREADS="1",TIFA_TUNING_DIR=str(EMPTY))
    start=time.perf_counter_ns()
    lines,status,diag,peak,busy=child([str(runner),f"retained{block['workers']}"],env,rows)
    return dict(lines=lines,status=status,diagnostic=diag or "none",block_ns=time.perf_counter_ns()-start,
                peak_rss_bytes=peak,host_busy_pct=busy)


def frozen(a, mounts, unused):
    primary=json.loads((HERE/"pins.json").read_text())
    names=("confirm.py","confirm_analysis.py","confirm_protocol.md","confirm_panel.py","confirm_inputs.tsv",
           "confirm_panel-check.json","pins.json","benchmark_runner-build.json")
    cfg={p:sha(HERE/p) for p in names}
    cfg["A4"]=sha(A4)
    cfg["runner"]=sha(a.runner)
    cfg["child_capture"]=sha(HERE.parent/"wider_sign/study.py")
    assert all(cfg[k]==primary[k] for k in ("A4","runner","child_capture"))
    for arm,folder in mounts.items():
        if arm=="yama" and len(unused)==2: continue
        (folder/"retained.dylib").resolve(strict=True)
        for p in sorted(folder.glob("*.dylib")):
            k=f"{arm}/{p.name}"
            cfg[k]=sha(p)
            if arm!="yama":
                assert cfg[k]==primary[k], (k,cfg[k],primary.get(k))
    if len(unused)<2:
        for filename in a.yama_evidence:
            cfg["yama_evidence/"+filename.name]=sha(filename)
        if not a.yama_evidence:
            raise ValueError("supply pinned Yamaquasi source/build and strict-worker verification records via --yama-evidence")
    return {"hashes":cfg,"unavailable_yama_caps":unused}


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    mode=ap.add_mutually_exclusive_group(required=True)
    for option in ("describe","freeze","run"):
        mode.add_argument("--"+option,action="store_true")
    ap.add_argument("--scratch",type=Path,default=Path("/private/tmp/qs-early-square-confirm-measure01"))
    ap.add_argument("--runner",type=Path,default=Path("/private/tmp/qs-early-square-runner/runner"))
    ap.add_argument("--native",type=Path,default=Path("/private/tmp/qs-early-square"))
    ap.add_argument("--tifa",type=Path,default=Path("/private/tmp/qs-widersign-moment/balanced"))
    ap.add_argument("--yama",type=Path,default=Path("/private/tmp/qs-early-square-yama"))
    ap.add_argument("--yama-evidence",type=Path,nargs="*",default=[])
    ap.add_argument("--unavailable-yama-cap",action="append",nargs=2,metavar=("CAP","REASON"),default=[])
    a=ap.parse_args()
    unused=dict(a.unavailable_yama_cap)
    assert all(c in ("1","2") and msg.strip() for c,msg in unused.items())
    tasks=list(schedule(read(HERE/"confirm_inputs.tsv")))
    assert len(tasks)==72
    if a.describe:
        print("72 seven-input blocks, 432 formal and 72 warm-up requests, 18 formal products, four arms.")
        return
    mounts=dict(stock=a.native/"stock",deferred=a.native/"deferred",tifa=a.tifa,yama=a.yama)
    cfg=frozen(a,mounts,unused)
    pins=HERE/"confirm_pins.json"
    if a.freeze:
        if pins.exists() and cfg!=json.loads(pins.read_text()): raise ValueError("existing confirmation pins differ")
        pins.write_text(json.dumps(cfg,sort_keys=True,indent=2)+"\n")
        print("Frozen",len(cfg["hashes"]),"inputs, sources, tools and build receipts.")
        return
    if json.loads(pins.read_text())!=cfg: raise ValueError("source, unavailable caps or build changed")
    a.scratch.mkdir(parents=True,exist_ok=True)
    stamp=a.scratch/"config.json"
    if stamp.exists() and stamp.read_bytes()!=pins.read_bytes(): raise ValueError("scratch belongs to another run")
    stamp.write_bytes(pins.read_bytes())
    all_calls,receipts,failures,original=[],[],[],[]
    for i,(block,rows) in enumerate(tasks,1):
        rep,bits,cap,arm=(block[k] for k in KEYS)
        path=a.scratch/f"{rep}-{bits}-{cap}-{arm}.json"
        if not path.exists():
            rec=dispatch(a.runner,mounts[arm],block,rows,unused.get(str(cap)) if arm=="yama" else None)
            tmp=path.with_suffix(".partial")
            tmp.write_text(json.dumps(rec))
            tmp.replace(path)
        captured=json.loads(path.read_text())
        original.append(dict(**block,**captured))
        lines=captured.pop("lines")
        calls,bad=parse(block,rows,lines)
        if bad and captured["status"]=="0": captured["status"]="invalid"
        receipts.append(dict(**block,**captured,requested=len(rows),returned=len(lines),valid=len(calls)))
        all_calls.extend(calls);failures.extend(bad)
        if i%8==0: print(f"Archived {i}/72 blocks.",flush=True)
    save(HERE/"confirm_calls.tsv.gz",CALL,[r for r in all_calls if r["group"]=="balanced"])
    save(HERE/"confirm_warm.tsv.gz",CALL,[r for r in all_calls if r["group"]=="warm"])
    save(HERE/"confirm_blocks.tsv",BLOCK,receipts)
    save(HERE/"confirm_failures.tsv",FAIL,failures)
    encoded="".join(json.dumps(r,separators=(",",":"))+"\n" for r in original)
    (HERE/"confirm_raw.jsonl.gz").write_bytes(gzip.compress(encoded.encode(),mtime=0))
    print("Recorded",len(all_calls),"valid warm and formal observations;",len(failures),"failures.")


if __name__=="__main__":
    main()
