"""Independent affine differential check of the native cm_split_detail object.

Run: python3 check_cm.py CM_OBJECT LIMB2_OBJECT [--gmp-lib-dir DIRECTORY]
"""
import argparse
from collections import Counter
from dataclasses import dataclass
from functools import cache
from itertools import combinations
import os
from pathlib import Path
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "portfolio104"))
from check_torus import LARGE, M, certify


OFFSETS = (1, 7, 11, 13)
M89 = (1 << 89) - 1
SMOOTH = 3731043300642019
FOLD = {2: 17189, 3: 16481}
BRIDGE = r"""
#include <inttypes.h>
#include <stdio.h>
typedef __uint128_t Word;
extern Word CM_FUNCTION(Word, unsigned, CM_MODE, int *);
int main(void) {
    uint64_t hi,lo;
    unsigned seed;
    int fold,stage;
    while (scanf("%u %d %" SCNx64 " %" SCNx64,&seed,&fold,&hi,&lo)==4) {
        Word d = CM_FUNCTION(((Word)hi<<64)|lo,seed,(CM_MODE)fold,&stage);
        printf("%" PRIx64 " %016" PRIx64 " %d\n",(uint64_t)(d>>64),(uint64_t)d,stage);
    }
    return ferror(stdin) || ferror(stdout);
}
"""


@cache
def prove_prime(p):
    if p == M89:
        s = 4
        for _ in range(89 - 2):
            s = (s*s - 2) % p
        assert s == 0  # Lucas-Lehmer; the exponent 89 is prime.
        return
    v = (p-1) & -(p-1)
    if v*v > p and any(pow(a, (p-1)//2, p) == p-1 for a in (3,5,7,11,13,17,19)):
        return  # Proth primality certificate.
    certify(p)


def add(P, Q, p, A):
    if P is None:
        return Q
    if Q is None:
        return P
    x, y = P
    u, v = Q
    if x == u:
        if (y+v) % p == 0:
            return None
        slope = (3*x*x + A) * pow(2*y, -1, p) % p
    else:
        slope = (v-y) * pow(u-x, -1, p) % p
    z = (slope*slope-x-u) % p
    return z, (slope*(x-z)-y) % p


def mul(k, P, p, A):
    total = None
    while k:
        if k & 1:
            total = add(total, P, p, A)
        P = add(P, P, p, A)
        k >>= 1
    return total


def exceptional(P):
    return "O" if P is None else ("T" if P[0] == 0 else "")


@cache
def sqrt_minus_one(p):
    assert p % 4 == 1
    a = 2
    while pow(a, (p-1)//2, p) == 1:
        a += 1
    i = pow(a, (p-1)//4, p)
    assert i*i % p == p-1
    return i


@dataclass
class Events:
    q: str
    stride: str
    infinite: set
    ordinary: set
    folded: set


@cache
def events(p, seed):
    prove_prime(p)
    b = seed**3 + seed
    assert p % 2 and b % p
    # (x,y) -> (Bx,B²y) turns B*y²=x³+x into Y²=X³+B²X.
    A = b*b % p
    P = seed*b % p, A
    assert (P[1]**2 - P[0]**3 - A*P[0]) % p == 0
    Q = mul(M, P, p, A)
    report = Events(exceptional(Q), "", set(), set(), set())
    if report.q:
        return report
    R = mul(30, Q, p, A)
    report.stride = exceptional(R)
    babies = [mul(j, Q, p, A) for j in OFFSETS]
    report.infinite.update(i for i, H in enumerate(babies) if H is None)
    G = add(R, R, p, A)
    for k in range(2, 52):
        if G is None:
            report.infinite.add(4+k-2)
        for j, H in zip(OFFSETS, babies):
            if G is None or H is None:
                continue
            if G[0] == H[0]:
                assert G[1] == H[1] or (G[1] + H[1]) % p == 0
                report.ordinary.add((k, j))
            if (G[0] + H[0]) % p == 0:
                # Over Fp(i), phi(X,Y)=(-X,iY), phi²=-1. Thus
                # [30k]Q=±phi([j]Q) implies [(30k)²+j²]Q=O.
                if p % 4 == 1:
                    iy = sqrt_minus_one(p) * H[1] % p
                    assert G[1] == iy or (G[1] + iy) % p == 0
                else:
                    assert G[1] == H[1] == 0
                assert mul((30*k)**2+j*j, Q, p, A) is None
                report.folded.add((k, j))
        G = add(G, R, p, A)
    return report


def predict(p, q, seed, folded, events_for=events, last=51):
    a, b = events_for(p, seed), events_for(q, seed)
    for i, (l, r) in enumerate(((a.q, b.q), (a.stride, b.stride)), 1):
        for kind in ("O", "T"):
            hit, other = l == kind, r == kind
            if hit != other:
                return (p if hit else q, i), f"{i}-{kind}"
        if i == 1 and l == r and l:
            return (0, 0), "global exceptional stage1"
    delta = a.infinite ^ b.infinite
    if delta:
        return (p if min(delta) in a.infinite else q, 2), "partial infinity"
    saturated = False
    for start in range(2, last+1, 8):
        for stage, left, right in ((3, a.ordinary, b.ordinary), (4, a.folded, b.folded)):
            if stage == 4 and not folded:
                continue
            terms = [t for t in left ^ right if start <= t[0] < start+8]
            if terms:
                t = min(terms)
                return (p if t in left else q, stage), "after saturation" if saturated else f"event {stage}"
        saturated |= any(start <= k < start+8 for k, _ in a.ordinary & b.ordinary)
        if folded:
            saturated |= any(start <= k < start+8 for k, _ in a.folded & b.folded)
    return (0, 0), "saturated miss" if saturated else "clean miss"


def wide_pairs_for(p, accept):
    # A split available only to the folded test at every width, with largest
    # factor independently proved prime. The control must miss on this pair.
    rows = []
    for bits in range(65, 105):
        target = (3 << (bits-2)) // p
        shift = target.bit_length()//2 + 2
        odd = (target >> shift) | 1
        for c in range(odd, odd + 16000, 2):
            q = (c << shift) + 1
            if c >= 1 << shift or (p*q).bit_length() != bits:
                break
            if not any(pow(a, (q-1)//2, q) == q-1 for a in (3,5,7,11,13,17,19)):
                continue
            if accept(q):
                rows.append((p, q))
                break
        else:
            raise AssertionError(f"no clean Proth cofactor at {bits} bits")
    assert {int.bit_length(p*q) for p, q in rows} == set(range(65, 105))
    return rows


def check_native(args, cases, function, mode_type):
    rows = "".join(f"{s} {f} {n>>64:x} {n & (2**64-1):x}\n" for s,f,n,_ in cases)
    with tempfile.TemporaryDirectory() as tmp:
        source, exe = Path(tmp) / "check.c", Path(tmp) / "check"
        source.write_text(BRIDGE)
        libs = [f"-L{args.gmp_lib_dir}"] if args.gmp_lib_dir else []
        subprocess.run([os.environ.get("CC","cc"), "-std=c11",f"-DCM_FUNCTION={function}",
                        f"-DCM_MODE={mode_type}",str(source),str(args.cm_object),
                        str(args.limb2_object),*libs,"-lgmp","-o",str(exe)],check=True)
        result = subprocess.run([exe],input=rows,capture_output=True,text=True,check=True)
    lines = result.stdout.splitlines()
    assert len(lines) == len(cases)
    for line,(seed,fold,n,valid) in zip(lines,cases):
        hi,lo,stage = line.split()
        d = int(hi,16)<<64 | int(lo,16)
        assert not d or 1 < d < n and n % d == 0
        assert (d,int(stage)) in valid, (seed,fold,n,d,stage,sorted(valid))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cm_object", type=Path)
    parser.add_argument("limb2_object", type=Path)
    parser.add_argument("--gmp-lib-dir", type=Path)
    args = parser.parse_args()
    cases, counts = [], Counter()
    for seed in (2, 3):
        # For p=547 the norm kills Q, while the abscissas are not opposite.
        # A norm divisibility criterion alone would incorrectly accept a hit.
        p, b = 547, seed**3+seed
        A = b*b % p
        Q = mul(M, (seed*b % p, A), p, A)
        G, H = mul(270, Q, p, A), mul(11, Q, p, A)
        assert G and H and (G[0]+H[0]) % p and mul(270**2+11**2, Q, p, A) is None
        primes = sorted({7,11,127,281,283,331,337,353,383,397,457,499,547,647,967,
                         6211,6277,6553,6977,7481,7853,7873,8501,12457,14593,FOLD[seed],
                         SMOOTH,LARGE[-1],M89})
        pairs = {(p,q) for p,q in combinations(primes, 2) if p*q < 1 << 104}
        marked = FOLD[seed]
        pairs.update(wide_pairs_for(marked, lambda q:
                     predict(marked, q, seed, False)[0] == (0,0)
                     and predict(marked, q, seed, True)[0] == (marked,4)))
        for p,q in sorted(pairs):
            plain = predict(p,q,seed,False)[0]
            for fold in (0,1):
                expected, kind = predict(p,q,seed,fold)
                cases.append((seed,fold,p*q,{expected}))
                counts[kind] += 1
                if fold and plain == (0,0) and expected[1] == 4:
                    counts["folded-only proper split"] += 1
        for fold in (0,1):
            for p in (3,5,7,11,6553,SMOOTH):
                cases.append((seed,fold,p,{(0,0)}))
            for p in (5,7,127,6553,SMOOTH):
                good = {(p,1)} if p == 5 else {(0,0)} | {(p,i) for i in range(1,5 if fold else 4)}
                cases.append((seed,fold,p*p,good))
            for p in ((5,3) if seed == 3 else (5,)):
                cases.append((seed,fold,p*6553,{(p,1)}))
    assert counts["folded-only proper split"] >= 80 and counts["saturated miss"]
    check_native(args, cases, "cm_split_detail", "int")
    print(f"{len(cases)} native calls; folded-only fixtures at every 65..104 bits for both seeds; "
          f"{dict(sorted(counts.items()))}")


if __name__ == "__main__":
    main()
