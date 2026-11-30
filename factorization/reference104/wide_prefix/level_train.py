"""Collect complete isolated ECM-level outcomes on the predeclared training inputs."""
import argparse
import ctypes as c
import json
import os
import random
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from wider_sign.study import A4, read, save, sha


class Mpz(c.Structure):
    _fields_ = [("alloc", c.c_int), ("size", c.c_int), ("limbs", c.c_void_p)]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("scratch", type=Path)
    ap.add_argument("--levels", type=Path, default=Path("/private/tmp/qs-wide-levels/levels.dylib"))
    ap.add_argument("--router", type=Path, default=Path("/private/tmp/qs-wide-hybrid/none/retained.dylib"))
    ap.add_argument("--gmp", type=Path, default=Path("/opt/homebrew/opt/gmp/lib/libgmp.dylib"))
    args = ap.parse_args()
    args.scratch.mkdir(parents=True, exist_ok=True)
    tifa = Path("/private/tmp/qs-widersign-moment/balanced/retained.dylib")
    mainline = Path("/private/tmp/qs-mainline-rust/quarter/retained.dylib")
    os.environ.update(WIDE_HYBRID_TIFA=str(tifa),WIDE_HYBRID_MAIN=str(mainline),OMP_NUM_THREADS="1")
    files = [Path(__file__), HERE/"level_protocol.md", HERE/"level_training_inputs.tsv",
             args.levels,args.router,args.gmp,A4,tifa,mainline]
    pins = {str(p.resolve()):sha(p) for p in files}
    freeze = args.scratch/"sources.json"
    if freeze.exists() and json.loads(freeze.read_text()) != pins:
        raise RuntimeError("Different training configuration")
    freeze.write_text(json.dumps(pins,indent=2,sort_keys=True)+"\n")
    gmp = c.CDLL(str(args.gmp))
    ptr = c.POINTER(Mpz)
    init,clear,parse,fmt = [getattr(gmp,"__gmpz_"+fn) for fn in ("init","clear","set_str","get_str")]
    fmt.argtypes = [c.c_void_p,c.c_int,ptr]
    fmt.restype = c.c_void_p
    parse.argtypes = [ptr,c.c_char_p,c.c_int]
    a4 = c.CDLL(str(A4)).a4pair_mpz
    a4.argtypes = [ptr]
    factor = c.CDLL(str(args.router)).parallel_factor
    factor.argtypes = [ptr,ptr,ptr,c.c_uint]
    level = c.CDLL(str(args.levels)).level_factor
    level.argtypes = [ptr,ptr,ptr,c.c_uint,c.c_uint,c.POINTER(c.c_uint)]
    inp,p,q = Mpz(),Mpz(),Mpz()
    for value in (inp,p,q):
        init(c.byref(value))
    def integer(value):
        buf = c.create_string_buffer(100)
        fmt(buf,16,c.byref(value))
        return int(buf.value,16)
    def run(row,workers,idx,rep):
        assert parse(c.byref(inp),row["n_hex"].encode(),16)==0
        stage = c.c_uint()
        args4 = (c.byref(inp),c.byref(p),c.byref(q),workers)
        start = time.perf_counter_ns()
        hit = factor(*args4) if idx<0 else level(*args4,idx,c.byref(stage))
        ns = time.perf_counter_ns()-start
        assert hit in (0,1) and (idx>=0 or hit) and ns>0
        if idx>=0:
            assert bool(hit) == bool(stage.value)
        if hit:
            real = sorted((integer(p),integer(q)))
            assert real==[int(row["p_hex"],16),int(row["q_hex"],16)] and real[0]*real[1]==int(row["n_hex"],16)
            assert all(a4(c.byref(v)) in (1,2) for v in (p,q))
        return dict(bits=row["bits"],group=row["group"],n_hex=row["n_hex"],workers=workers,
                    level=idx,repeat=rep,hit=hit,stage=stage.value,ns=ns)
    panel = read(HERE/"level_training_inputs.tsv")
    all_rows = []
    try:
        for bits,depth in ((144,5),(168,7),(192,9)):
            cases = [r for r in panel if int(r["bits"])==bits and r["group"]!="warm"]
            warm = next(r for r in panel if int(r["bits"])==bits and r["group"]=="warm")
            for cap in (1,2):
                file = args.scratch/f"train-{bits}-{cap}.json"
                if not file.exists():
                    tick = time.monotonic()
                    for idx in range(-1,depth):
                        run(warm,cap,idx,-1)
                    data = []
                    for rep in range(2):
                        todo = [(r,idx) for r in cases for idx in range(-1 if rep==0 else 0,depth)]
                        random.Random(f"wide-level-training/{bits}/{cap}/{rep}").shuffle(todo)
                        for r,idx in todo:
                            data.append(run(r,cap,idx,rep))
                    tmp = file.with_suffix(".tmp")
                    tmp.write_text(json.dumps(dict(seconds=time.monotonic()-tick,rows=data)))
                    tmp.replace(file)
                block = json.loads(file.read_text())
                all_rows.extend(block["rows"])
                print(bits,cap,len(block["rows"]),"verified training calls",flush=True)
    finally:
        for v in (inp,p,q):
            clear(c.byref(v))
    save(HERE/"level_training_calls.tsv.gz",all_rows[0].keys(),all_rows)
    training_seconds = sum(json.loads(p.read_text())["seconds"] for p in args.scratch.glob("train-*.json"))
    (HERE/"level_training_build.json").write_text(json.dumps(dict(pins=pins,training_seconds=training_seconds),
                                                             indent=2,sort_keys=True)+"\n")


if __name__ == "__main__":
    main()
