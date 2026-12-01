"""Check the two log-filter witnesses and optionally replay them in the original engines."""

import argparse
import hashlib
import json
import math
import os
import subprocess
import tempfile
from pathlib import Path


def source_log(engine, q):
    b = q.bit_length() - 1
    if engine == "208":
        return b + ((q >> (b - 3) & 7) >= 4)
    top = (q >> (b - 4)) & 15
    return (3 * b // 2) + (1 + (top >= 8) if b % 2 else (top >= 5))


def verify_numbers(engine, w):
    n, a, b, c, x, q = (w[k] for k in ("n", "a", "b", "c", "x", "q"))
    outside, limit = w["outside"], w["limit"]
    raw = x * (2 * a * x + 2 * b) + c
    assert math.prod(w["label"]) == n
    assert b * b - 2 * a * c == w["k"] * n
    assert (2 * a * x + b) ** 2 - w["k"] * n == 2 * a * raw
    assert abs(raw) % q == 0
    assert math.prod(p ** e for p, e, _ in w["base"]) * outside == q
    assert w["pmax"] < outside <= limit
    assert all(outside % i for i in range(2, math.isqrt(outside) + 1))
    sieve, para, tile = w["sieve_para_tile"]
    score = sum(weight for _, _, weight in w["base"])
    assert sieve >= 128 and sieve - para - tile == score
    scale, slack = (1.5, 4) if engine == "128" else (1, 3)
    assert math.floor(scale * math.log2(limit) + 0.5) + slack == w["threshold"]
    assert source_log(engine, q) == w["guard_log"] > score + w["threshold"]
    print(f"{engine}  N={n}  Q(x)={raw}  post-strip={q}  outside={outside}")
    return 2 * a * abs(raw)


def c_int(value):
    """Express a witness constant without out-of-range C integer literals."""
    hi, lo = divmod(abs(value), 1 << 64)
    magnitude = f"((i128)(((u128){hi}ULL << 64) | {lo}ULL))"
    return ("-" if value < 0 else "") + magnitude


def inject(text, marker, new, count):
    if text.count(marker) != count:
        raise ValueError(f"Unexpected source around {marker!r}")
    return text.replace(marker, new)


def replay(engine, w, src, build, relation_product):
    source = src / f"vo_siqs{engine}.c"
    original = source.read_bytes()
    if hashlib.sha256(original).hexdigest() != w["sha256"]:
        raise ValueError(f"{source} differs from the audited revision")
    source_text = original.decode()
    if engine == "128":
        q, score, log = "q64", "S_rem", "approx_log15_u64(q64)"
        para = "ctx->para[pos]"
        store = "u128 found_fac = use_2lp"
        init_n = "u128 n=0; for(const char *s=argv[2];*s;s++) n=n*10+(*s-'0');"
        copies = 2
    else:
        q, score, log = "Q", "S_sieved", "approx_log1_u128(Q)"
        para = "exact_para_at208(ctx,pos)"
        store = "accept_relation208(ctx, ridx, use_2lp, N, st);"
        init_n = "u256 n=u256_from_dec(argv[2]);"
        copies = 1
    selected = " && ".join(f"{k.upper() if k != 'x' else k}=={c_int(w[k])}"
                           for k in ("a", "b", "c", "x"))
    guard = f"if ({q} > 1 && {log} - {score} > max_cof_log15) continue;"
    diagnostic = f"""
        if ({q} > 1 && {log} - {score} > max_cof_log15) {{
            if (!({selected}) || {q} != (u128){c_int(w["q"])}) continue;
            printf("guard pos=%u sieve=%d para=%d tile=%d score=%d log=%d threshold=%d L1=%llu L2=%llu pmax=%u",
                pos, (int)ctx->sieve[pos], (int){para}, tile_sum, {score}, {log},
                max_cof_log15, (unsigned long long)L1, (unsigned long long)L2, pmax);
            for (int z=sstart; z<F; ++z) {{
                unsigned p=fb_p[z];
                if ((A % p)==0 || ({q} % p)!=0) continue;
                u128 v={q}; int e=0;
                do {{ ++e; v/=p; }} while ((v % p)==0);
                printf(" %u^%d@%u", p, e, (unsigned)fb_log[z]);
            }}
            putchar(10);
            if (!audit_open) continue;
        }}"""
    stored = f"""
        if ({selected}) {{
            printf("stored sign=%u lp1=%u lp2=%u", r->sign_neg, r->lp1, r->lp2);
            for (int z=0; z<r->fac_len; ++z) {{
                uint32_t v=ctx->fac_pool[r->fac_off+z];
                printf(" %u^%u", fb_p[v>>8], v&255);
            }}
            putchar(10); exit(0);
        }}
        """
    source_text = inject(source_text, guard, diagnostic, copies)
    source_text = inject(source_text, store, stored + store, copies)
    edited = build / "observed.c"
    edited.write_text("#include <stdio.h>\nextern int audit_open;\n" + source_text)
    main = build / "main.c"
    main.write_text(f"""#include "vo_siqs{engine}.h"
int audit_open;
int main(int argc, char **argv) {{
    if (argc != 3) return 1;
    audit_open = argv[1][0]=='1';
    vo_siqs{engine}_global_init();
    vo_ctx{engine}_t *ctx=vo_ctx{engine}_create();
    {init_n}
    vo_siqs{engine}_factor(ctx,n,0);
    vo_ctx{engine}_destroy(ctx);
    return 0;
}}""")
    exe = build / "replay"
    subprocess.run([os.getenv("CC", "cc"), "-std=gnu11", "-O1", "-I", str(src),
                    str(main), str(edited), "-lm", "-o", str(exe)], check=True)
    sieve, para_value, tile = w["sieve_para_tile"]
    expected = (f"guard pos={w['pos']} sieve={sieve} para={para_value} tile={tile} "
                f"score={sieve-para_value-tile} log={w['guard_log']} threshold={w['threshold']} "
                f"L1={w['limit']} L2={w['limit']} pmax={w['pmax']}")
    for p, e, weight in w["base"]:
        expected += f" {p}^{e}@{weight}"
    for mode in ("0", "1"):
        trial = subprocess.run([str(exe), mode, str(w["n"])], check=True,
                               capture_output=True, text=True)
        lines = trial.stdout.splitlines()
        assert expected in lines, trial.stdout
        print(f"  {'open' if mode == '1' else 'closed'} {expected}")
        found = [line for line in lines if line.startswith("stored ")]
        if mode == "0":
            assert not found
            continue
        assert len(found) == 1
        row = found[0].split()
        assert row[1:4] == [f"sign={int(engine == '128')}", f"lp1={w['outside']}", "lp2=1"]
        factors = [tuple(map(int, v.split("^"))) for v in row[4:]]
        assert math.prod(p ** e for p, e in factors) * w["outside"] == relation_product
        print(f"  {found[0]}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, help="optional directory containing vo_siqs*.c")
    args = parser.parse_args()
    cases = json.loads(Path(__file__).with_name("cases.json").read_text())
    for engine, w in cases.items():
        product = verify_numbers(engine, w)
        if args.source:
            with tempfile.TemporaryDirectory() as tmp:
                replay(engine, w, args.source.resolve(), Path(tmp), product)


if __name__ == "__main__":
    main()
