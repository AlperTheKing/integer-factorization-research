"""Freeze, train and validate scalar factoring policies on generated semiprimes."""
import argparse
from collections import defaultdict
import ctypes
import json
import os
from pathlib import Path
import random
import statistics
import sys
import tempfile

HERE = Path(__file__).resolve().parent
PREV = HERE.parent / "cofactor_strategy"
sys.path.insert(0, str(PREV))
from plan import execute
from study_setup import CADO, EMPTY, GRID, INPUT_FIELDS, LIBRARIES, PARI, SHAPES, TRAIN, WIDTHS
from study_setup import Cert, digest, draw_candidate_prime, freeze, read, write
# Avoid the name clash between this module and the published pairproof timing helper.
import importlib.util
spec = importlib.util.spec_from_file_location("pairproof_clock", HERE.parent/"pairproof/study.py")
pairproof = importlib.util.module_from_spec(spec)
sys.path.insert(0, str(HERE.parent/"pairproof"))
spec.loader.exec_module(pairproof)

YAFU = ("smalltecm", "smalledw", "smallone", "smallfour", "smallkmpqs", "smallauto")
NEG = ("negfixed", "negplain", "negjac", "negfixedwheel", "negwheel")
PALETTES = {"reference": CADO+YAFU, "expanded": CADO+YAFU+NEG, "lucas": NEG}
SEEDS = {"k": 942011, "l": 942019, "m": 942031}
ENGINE = Path(os.environ.get("GEOMETRY_ENGINE", "/private/tmp/order-geometry-engine/runner"))
NATIVE = dict(LIBRARIES, CROSS_LIB=Path(os.environ.get("TORUS_LIB", "/private/tmp/order-geometry-torus/libtorus.dylib")),
              YAFU_PROBE_LIB=Path(os.environ.get("YAFU_PROBE_LIB", "/private/tmp/order-geometry-ref/libref.dylib")))
FIXED = ("stock1", "retained1", "msiqs1", "flint1", "parifactor1")


def cpu_ticks():
    if sys.platform != "darwin":
        return None
    lib = ctypes.CDLL(None)
    count = ctypes.c_uint(4)
    values = (ctypes.c_uint * 4)()
    if lib.host_statistics(lib.mach_host_self(), 3, values, ctypes.byref(count)) == 0 and count.value == 4:
        return tuple(values)
    return None


def machine_busy(before, after):
    if before is None or after is None:
        return ""
    delta = [(b-a) % (1 << 32) for a,b in zip(before, after)]
    total = sum(delta)
    return round(100*(1-delta[2]/total), 3) if total else ""


def make_panel(out):
    if (out/"inputs.tsv").exists():
        raise ValueError("input panel already exists")
    history = {row["n_hex"] for p in (TRAIN, PREV/"study-inputs.tsv", PREV/"follow-inputs.tsv")
               for row in read(p)}
    cert = Cert(PARI)
    rows = []
    try:
        for key, seed in SEEDS.items():
            for bits in WIDTHS:
                for shape in SHAPES:
                    pb = bits//2 if shape == "balanced" else int(shape[1:])
                    for idx in range(12):
                        rng = random.Random(f"order-geometry-v1/{seed}/{bits}/{shape}/{idx}")
                        while True:
                            p, q = sorted((draw_candidate_prime(pb,rng),draw_candidate_prime(bits-pb,rng)))
                            n = p*q
                            if n.bit_length()==bits and p!=q and format(n,"x") not in history:
                                break
                        if not (cert.prime(p) and cert.prime(q)):
                            raise ValueError("generated factor failed independent certification")
                        history.add(format(n,"x"))
                        rows.append(dict(zip(INPUT_FIELDS,(key,seed,bits,shape,idx,*map(lambda x:format(x,"x"),(n,p,q))))))
    finally:
        cert.close()
    assert len(rows)==432
    write(out/"inputs.tsv",rows)
    freeze(out/"panel.json", dict(seeds=SEEDS, shapes=SHAPES, widths=WIDTHS, per_cell=12,
           field_condition="distinct primes, exact bitlength; PARI isprime on each",
           hashes={p.name:digest(p) for p in (out/"inputs.tsv",HERE/"protocol.md",Path(__file__))}))


def check_file(path, expected):
    if digest(path) != expected:
        raise ValueError(f"frozen file changed: {path}")


def lock(out):
    for path in (out/"inputs.tsv", HERE/"protocol.md", Path(__file__)):
        check_file(path, json.loads((out/"panel.json").read_text())["hashes"][path.name])
    paths = [ENGINE, ENGINE.with_name("build.json"), GRID, PARI, Path(__file__), HERE/"protocol.md",
             HERE/"build.py", PREV/"plan.py", PREV/"follow-full.plan", TRAIN, out/"inputs.tsv",
             *[p for k,p in NATIVE.items() if k != "PAIRPROOF_REFERENCES"],
             *sorted(NATIVE["PAIRPROOF_REFERENCES"].glob("*.dylib")),
             Path("/private/tmp/shape-race-build-01/libracenative.dylib")]
    freeze(out/"freeze.json", dict(hashes={str(p):digest(p) for p in paths}, model=PALETTES,
           os=list(os.uname()), cpus=os.cpu_count(), repeats=dict(training=3,blind=4), load=os.getloadavg()))


def validate(manifest):
    for name, expected in json.loads(manifest.read_text())["hashes"].items():
        check_file(Path(name),expected)


def environment(bits):
    return {**os.environ, **{k:str(v) for k,v in NATIVE.items()},
            "TIFA_TUNING_DIR":str(GRID.parent if int(bits)==96 else EMPTY),
            "OMP_NUM_THREADS":"1","RAYON_NUM_THREADS":"1"}


def fixed_plans(directory):
    plans = {}
    for stage in (*YAFU,*NEG):
        file = directory / (stage+".plan")
        file.write_text("".join(f"{width} {stage}\n" for width in WIDTHS))
        plans[stage] = ["sequence-general",str(file)]
    return plans


def arms(out, directory):
    return {**{a:[a] for a in FIXED}, **fixed_plans(directory),
            **{k:["sequence-general",str(out/(k+".plan"))] for k in PALETTES},
            "previous":["sequence-general",str(PREV/"follow-full.plan")]}


def measure(out, training):
    validate(out/"freeze.json")
    if not training:
        validate(out/"seal.json")
    tag = "train" if training else "blind"
    if (out/f"{tag}.tsv.gz").exists():
        raise ValueError(f"{tag} already recorded")
    warm = [r for r in read(TRAIN) if r["panel"]=="warm"]
    inputs = [r for r in read(TRAIN) if r["panel"]!="warm"] if training else read(out/"inputs.tsv")
    records, blocks = [], []
    with tempfile.TemporaryDirectory() as tmp:
        methods = {s:["probe",s] for s in (*PALETTES["expanded"],"general")} if training else arms(out,Path(tmp))
        for rep in range(3 if training else 4):
            for bits in WIDTHS:
                nums = [r for r in inputs if int(r["bits"])==bits]
                random.Random(805103+bits+29*rep).shuffle(nums)
                rows = [r for r in warm if int(r["bits"])==bits]+nums
                body = "".join(r["n_hex"]+"\n" for r in rows)
                order = list(methods)
                random.Random(801841 + bits + (0 if training else 97*(rep%2))).shuffle(order)
                if training:
                    index = rep*len(order)//3
                    order = order[index:]+order[:index]
                elif rep>=2:
                    order.reverse()
                for slot, name in enumerate(order):
                    args = methods[name]
                    before = cpu_ticks()
                    lines,rss = pairproof.run_block([str(ENGINE),*args],body,environment(bits))
                    busy = machine_busy(before,cpu_ticks())
                    for r,line in zip(rows,lines,strict=True):
                        mode,n,p,q,wall,cpu,winner,hit = line.split()
                        assert mode==args[0] and n==r["n_hex"] and int(wall)>0 and int(cpu)>=0
                        assert hit in ("0","1")
                        if training and hit=="0":
                            assert (p,q,winner)==("0","0","miss") and name!="general"
                        else:
                            assert (p,q)==(r["p_hex"],r["q_hex"]) and int(p,16)*int(q,16)==int(n,16)
                        if r["panel"]!="warm":
                            records.append(dict(n_hex=n,p_hex=p,q_hex=q,bits=bits,shape=r["shape"],
                                 panel=r["panel"],rep=rep,slot=slot,stage=name,hit=hit,winner=winner,
                                 wall_ns=int(wall),cpu_ns=int(cpu)))
                    blocks.append(dict(rep=rep,bits=bits,slot=slot,stage=name,rss_bytes=rss,host_busy_percent=busy))
            print(tag, rep+1, "repetitions complete", flush=True)
    assert len(records)==len(inputs)*len(methods)*(3 if training else 4)
    write(out/f"{tag}.tsv.gz",records)
    write(out/f"{tag}-blocks.tsv",blocks)
    return records


def train(out):
    measured = defaultdict(list)
    for r in measure(out,True):
        measured[r["n_hex"],r["bits"],r["stage"]].append(r)
    medians = []
    for (n,bits,stage),rows in sorted(measured.items()):
        assert len({r["hit"] for r in rows})==1 and len(rows)==3
        medians.append(dict(n_hex=n,bits=bits,stage="sieve" if stage=="general" else stage,
                            hit=rows[0]["hit"],wall_ns=statistics.median(r["wall_ns"] for r in rows)))
    files = [out/"freeze.json",out/"train.tsv.gz"]
    for palette,stages in PALETTES.items():
        training = out/(palette+"-fit-input.tsv.gz")
        write(training,[r for r in medians if r["stage"] in (*stages,"sieve")])
        report,plan = out/(palette+"-fit.tsv"),out/(palette+".plan")
        execute(training,report,plan,4)
        files.extend([training,report,plan])
    freeze(out/"seal.json",dict(hashes={str(p):digest(p) for p in files},
           terminal="general retained TIFA; reserved name sieve in optimizer input"))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("phase",choices=("panel","lock","train","blind"))
    ap.add_argument("out",type=Path)
    args = ap.parse_args()
    args.out = args.out.resolve()
    args.out.mkdir(exist_ok=True,parents=True)
    if args.phase=="blind":
        measure(args.out,False)
    else:
        {"panel":make_panel,"lock":lock,"train":train}[args.phase](args.out)
