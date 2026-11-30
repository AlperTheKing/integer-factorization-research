"""Replay instrumented copies of the two frozen direct broad probes outside all timers."""
from collections import Counter, defaultdict
import ctypes as ct
from hashlib import sha256
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys

from broad_panels import HERE, SEEDS, read_rows, save_rows
from sequence_check import Mpz, Z, INT, UINT, function

COUNTERS = ("rules", "residue_requests", "mpz_reductions", "coset_classes", "candidates",
            "filter_survivors", "divisibility_tests", "root_tests", "endpoint_code", "endpoint_degree")
ENDPOINTS = ("miss","wheel-prime","filter-prime","coset-certificate")
METHODS = ("broad_modest","broad_full")
FROZEN_SOURCE = "8e6fb03aaffddca743bbac094536f08c99b0120eaf6fa59751be312e74cf0314"


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def replace_once(source, old, new):
    if source.count(old) != 1:
        raise ValueError(f"instrumentation site changed: {old}")
    return source.replace(old, new)


def instrument(source):
    struct = ("#[repr(C)]\n#[derive(Default)]\npub struct Counters {\n"
              + "".join(f"    {f}: u64,\n" for f in COUNTERS) + "}\n")
    source = replace_once(source, 'unsafe fn proper(n: *const Mpz, candidate: u64) -> bool {',
                          struct+'unsafe fn proper(n: *const Mpz, candidate: u64, stats: *mut Counters) -> bool {')
    source = replace_once(source, '&& __gmpz_divisible_ui_p(n,candidate)!=0',
                          '&& { (*stats).divisibility_tests += 1; __gmpz_divisible_ui_p(n,candidate)!=0 }')
    source = replace_once(source, 'fn pp_hidden(out: *mut Mpz,n: *const Mpz,mode: u32) -> c_int {',
                          'fn pp_broad_trace(out: *mut Mpz,n: *const Mpz,mode: u32,stats: *mut Counters) -> c_int {\n'
                          '    if stats.is_null() { return -1; }\n    *stats = Counters::default();')
    source = replace_once(source, "let mut residue = |slot:", "let residue_stats = stats;\n    let mut residue = |slot:")
    inserts = (
        ('let mut residue = |slot: usize, modulus: u64| -> u64 {', '(*residue_stats).residue_requests += 1;'),
        ('if cache[slot]==u64::MAX {', '(*residue_stats).mpz_reductions += 1;'),
        ('for rule in rules {', '(*stats).rules += 1;'),
        ('for &h in w.image {', '(*stats).coset_classes += 1;'),
        ('while c<=BOUND {', '(*stats).candidates += 1;'),
    )
    for old, counting in inserts:
        source = replace_once(source, old, old+" "+counting)
    for code, test in ((1, "if r % factor == 0 {"),(2, "if a==0 {")):
        old = test+'\n                if proper(n,factor) {'
        new = (test+'\n                if proper(n,factor,stats) {\n'
               +f'                    (*stats).endpoint_code={code}; (*stats).endpoint_degree=w.e;')
        source = replace_once(source, old, new)
    return replace_once(source, '&& proper(n,c) && power_quotient(n,c,w.e) {',
                        '&& { (*stats).filter_survivors+=1; true } && proper(n,c,stats)\n'
                        '                    && { (*stats).root_tests+=1; true } && power_quotient(n,c,w.e) {\n'
                        '                    (*stats).endpoint_code=3; (*stats).endpoint_degree=w.e;')


def build():
    meta = json.loads((HERE/"broad_image_build.json").read_text())
    pins = json.loads((HERE/"broad_pins.json").read_text())["hashes"]
    command = list(meta["command"])
    source = HERE/"broad_image.rs"
    native = Path(command[-1])
    table = native.parent/"broad_tables.rs"
    assert sha(source) == meta["sha256"][source.name] == FROZEN_SOURCE
    assert sha(native) == pins[native.name] == meta["sha256"][native.name]
    assert sha(table) == meta["source_table"]
    out = Path("/tmp").resolve()/"factor-power-sequence-trace"
    out.mkdir(exist_ok=True, parents=True)
    traced_source = out/"broad_trace.rs"
    traced_source.write_text(instrument(source.read_text()))
    diagnostic = out/("libbroad_trace"+native.suffix)
    command[command.index(str(source))] = str(traced_source)
    command[-1] = str(diagnostic)
    subprocess.run(command,env={**os.environ,"BROAD_TABLES":str(table)},check=True)
    provenance = {p.name:sha(p) for p in (source,traced_source,table,native,diagnostic,Path(__file__))}
    return meta, native, diagnostic, provenance


def check_power_quotient(case, divisor, degree):
    d = divisor
    for entry in case["factors"].split(","):
        p, e = entry.split("^")
        p, e = int(p,16), int(e)
        v = 0
        while d%p == 0:
            d //= p
            v += 1
        assert 0 <= v <= e and (e-v)%degree == 0
    assert d == 1


def main():
    meta, native, diagnostic, provenance = build()
    measured = ct.CDLL(str(native))
    traced = ct.CDLL(str(diagnostic))
    ptr = ct.POINTER(ct.c_ulonglong)
    probe = function(measured,"pp_hidden",[Z,Z,UINT],INT)
    run = function(traced,"pp_broad_trace",[Z,Z,UINT,ptr],INT)
    gmp_dir = next(s.split("=",1)[1] for s in meta["command"] if s.startswith("native="))
    gmp = ct.CDLL(str(Path(gmp_dir)/("libgmp"+native.suffix)))
    init = function(gmp,"__gmpz_init",[Z],None)
    clear = function(gmp,"__gmpz_clear",[Z],None)
    load = function(gmp,"__gmpz_set_str",[Z,ct.c_char_p,INT],INT)
    get = function(gmp,"__gmpz_get_str",[ct.c_void_p,INT,Z],ct.c_void_p)
    n, a, b = Mpz(), Mpz(), Mpz()
    for z in (n,a,b):
        init(z)
    rows, paired = [], Counter()
    paid_clocks = 0
    try:
        for panel in SEEDS:
            seen = defaultdict(dict)
            timed = HERE/f"{panel}_calls.tsv.gz"
            inputs = HERE/f"{panel}_inputs.tsv.gz"
            provenance[inputs.name], provenance[timed.name] = sha(inputs), sha(timed)
            for r in read_rows(timed):
                if r["method"] not in METHODS:
                    continue
                key = int(r["cap"]), int(r["rotation"])
                obs = seen[r["id"],r["method"]]
                assert key not in obs
                obs[key] = int(r["attempt"]), int(r["divisor_hex"],16)
            cases = read_rows(inputs)
            assert len(seen) == 2*len(cases)
            for case in cases:
                operand = int(case["n_hex"],16)
                assert load(n,case["n_hex"].encode(),16) == 0
                eligible = operand.bit_length()>=192 and int(case["max_exponent"])==1
                for mode, method in enumerate(METHODS):
                    readings = seen[case["id"],method]
                    assert set(readings) == {(cap,r) for cap in (1,2) for r in range(3)}
                    paid_clocks += len(readings)
                    counts = (ct.c_ulonglong*len(COUNTERS))()
                    d, endpoint = 0, "solver-bypass"
                    if eligible:
                        assert load(a,b"1",10) == load(b,b"1",10) == 0
                        code = run(a,n,mode,counts)
                        control = probe(b,n,mode)
                        assert code == control and code in (0,1)
                        values = []
                        for z in (a,b):
                            buf = ct.create_string_buffer(32)
                            get(buf,16,z)
                            values.append(int(buf.value,16))
                        assert values[0] == values[1]
                        data = dict(zip(COUNTERS,counts,strict=True))
                        endpoint = ENDPOINTS[data["endpoint_code"]]
                        assert bool(code) == (endpoint != "miss")
                        if code:
                            d = values[0]
                            assert 1<d<operand and d<2**28 and operand%d==0
                            assert data["endpoint_degree"] in meta["schedules"][mode]["degrees"]
                            if endpoint=="coset-certificate":
                                check_power_quotient(case,d,data["endpoint_degree"])
                                assert data["root_tests"]>0
                        else:
                            assert values[0] == 1 and data["endpoint_degree"] == 0
                        bounds=meta["schedules"][mode]
                        assert data["mpz_reductions"] <= min(data["residue_requests"],bounds["max_big_reductions"])
                        assert data["root_tests"] <= data["divisibility_tests"]
                        assert data["root_tests"] <= data["filter_survivors"] <= data["candidates"] <= bounds["visits"]
                        assert data["rules"] <= len(bounds["degrees"])
                        paired[panel,method] += 1
                    assert set(readings.values()) == {(int(eligible),d)}
                    rows.append(dict(panel=panel,id=case["id"],role=case["role"],family=case["family"],method=method,
                                     attempt=int(eligible),divisor_hex=f"{d:x}",endpoint=endpoint,
                                     **dict(zip(COUNTERS,counts,strict=True))))
    finally:
        for z in (n,a,b):
            clear(z)
    groups=defaultdict(list)
    for r in rows:
        if r["role"]=="formal":
            groups[r["panel"],r["family"],r["method"]].append(r)
    summaries=[]
    for (panel,family,method), group in groups.items():
        endpoints=Counter(r["endpoint"] for r in group)
        s=dict(panel=panel,family=family,method=method,inputs=len(group),attempts=sum(r["attempt"] for r in group),
               miss=endpoints["miss"],bypass=endpoints["solver-bypass"],wheel_prime=endpoints["wheel-prime"],
               filter_prime=endpoints["filter-prime"],coset_certificate=endpoints["coset-certificate"])
        for field in COUNTERS[:-2]:
            s[field+"_mean"]=round(statistics.mean(r[field] for r in group),5)
            s[field+"_max"]=max(r[field] for r in group)
        summaries.append(s)
    save_rows(HERE/"broad_trace_rows.tsv.gz",rows)
    save_rows(HERE/"broad_trace_summary.tsv",summaries)
    receipt=dict(sha256=provenance,per_input_mode_rows=len(rows),compared_timed_requests=paid_clocks,
                 native_instrumented_agreements={f"{p}/{m}":v for (p,m),v in paired.items()})
    (HERE/"broad_trace_audit.json").write_text(json.dumps(receipt,indent=2,sort_keys=True)+"\n")
    print(len(rows),"operand-mode observations;",sum(paired.values()),"native/instrumented replays;",paid_clocks,"matched measured calls")


if __name__=="__main__":
    main()
