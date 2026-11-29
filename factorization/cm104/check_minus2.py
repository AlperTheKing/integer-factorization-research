"""Independent affine differential test for native cm_minus2_split.

Run: python3 check_minus2.py CM_OBJECT LIMB2_OBJECT [--gmp-lib-dir DIRECTORY]
"""
import argparse
from collections import Counter
from functools import cache
from itertools import combinations
from pathlib import Path
import sys

sys.dont_write_bytecode = True
from check_cm import Events, LARGE, M, M89, OFFSETS, check_native, exceptional
from check_cm import predict, prove_prime, wide_pairs_for


def add(P, Q, p, a, b):
    if P is None:
        return Q
    if Q is None:
        return P
    x, y = P
    u, v = Q
    if x == u:
        if (v+y) % p == 0:
            return None
        slope = (3*x*x + 2*a*x + b) * pow(2*y, -1, p) % p
    else:
        slope = (v-y) * pow(u-x, -1, p) % p
    z = (slope*slope-a-x-u) % p
    return z, (slope*(x-z)-y) % p


def mul(k, P, p, a, b):
    total = None
    while k:
        if k & 1:
            total = add(total, P, p, a, b)
        P = add(P, P, p, a, b)
        k >>= 1
    return total


def abscissa(P):
    return None if P is None else P[0]


def psi(x, p, a, b):
    # Isogeny with kernel {O,(0,0)}, followed by x -> -x/2.
    if x is None or x == 0:
        return None
    return -(x*x+a*x+b) * pow(2*x, -1, p) % p


@cache
def data(p, seed):
    prove_prime(p)
    B = seed**3 + 8*seed**2 + 8*seed
    assert B % p and p % 2
    a, b = 8*B % p, 8*B*B % p
    P = (B*seed % p, B*B % p)
    assert (P[1]**2 - P[0]**3 - a*P[0]**2 - b*P[0]) % p == 0
    Q = mul(M, P, p, a, b)
    # On the Kummer line [−2] and [2] agree. This identity must also
    # hold for poles O and (0,0), where the rational map is extended.
    for point in (None, (0,0), P, Q):
        x = abscissa(point)
        assert psi(psi(x, p, a, b), p, a, b) == abscissa(add(point, point, p, a, b))
    R = mul(30, Q, p, a, b)
    babies = [mul(j, Q, p, a, b) for j in OFFSETS]
    images = [psi(abscissa(h), p, a, b) for h in babies]
    for image, H in zip(images, babies):
        assert psi(image, p, a, b) == abscissa(add(H, H, p, a, b))
    giants = {}
    G = add(R, R, p, a, b)
    for k in range(2, 102):
        giants[k] = abscissa(G)
        G = add(G, R, p, a, b)
    return a,b,Q,R,babies,images,giants


@cache
def events(p, seed, mode):
    a,b,Q,R,babies,images,giants = data(p, seed)
    out = Events(exceptional(Q), exceptional(R), set(), set(), set())
    if out.q:
        return out
    baby_x = [abscissa(H) for H in babies]
    columns = baby_x + images if mode == 1 else baby_x
    out.infinite.update(i for i,v in enumerate(columns) if v is None)
    for k, x in giants.items():
        if k > 51 and mode != 2:
            break
        if x is None:
            out.infinite.add(len(columns)+k-2)
            continue
        for j,y,image in zip(OFFSETS, baby_x, images):
            if x == y:
                out.ordinary.add((k,j))
            if mode == 1 and x == image:
                assert mul((30*k)**2 + 2*j*j, Q, p, a, b) is None
                out.folded.add((k,j))
    return out


def expected(p, q, seed, mode):
    def local(t, s):
        return events(t,s,mode)
    return predict(p,q,seed,mode==1,local,101 if mode==2 else 51)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cm_object", type=Path)
    parser.add_argument("limb2_object", type=Path)
    parser.add_argument("--gmp-lib-dir", type=Path)
    args = parser.parse_args()
    cases, counts = [], Counter()
    for seed, marked in ((2,20051),(3,17539)):
        # The CM norm condition alone is insufficient. At p=277 it holds
        # for u=840,v=11 but the abscissas of [u]Q and psi([v]Q) differ.
        p = 277
        a,b,Q,_,_,images,giants = data(p,seed)
        assert giants[28] is not None and images[2] is not None
        assert giants[28] != images[2] and mul(840**2+2*11**2, Q, p, a, b) is None
        primes = sorted({43,47,157,163,179,211,241,277,331,353,3163,3253,3307,
                         3517,6133,6373,6571,6619,13033,15619,16369,17539,
                         18947,20051,21563,21601,22691,LARGE[-1],M89})
        pairs = {(p,q) for p,q in combinations(primes,2) if p*q < 1 << 104}
        def distinctive(q):
            return [expected(marked,q,seed,m)[0] for m in range(3)] == [(0,0),(marked,4),(0,0)]
        pairs.update(wide_pairs_for(marked,distinctive))
        for p,q in sorted(pairs):
            answers = []
            for mode in range(3):
                ans, kind = expected(p,q,seed,mode)
                cases.append((seed,mode,p*q,{ans}))
                counts[kind] += 1
                answers.append(ans)
            if answers[0] == answers[2] == (0,0) and answers[1][1] == 4:
                counts["psi only vs both controls"] += 1
            if answers[0] == (0,0) and answers[2][1] == 3:
                counts["extended ordinary only vs short"] += 1
        for mode in range(3):
            bad = (7,) if seed == 2 else (3,41)
            for p in (*bad,43,277,marked,LARGE[-1]):
                cases.append((seed,mode,p,{(0,0)}))
                valid = {(p,1)} if p in bad else {(0,0)} | {(p,i) for i in range(1,5 if mode==1 else 4)}
                cases.append((seed,mode,p*p,valid))
            for p in bad:
                cases.append((seed,mode,p*marked,{(p,1)}))
    assert counts["psi only vs both controls"] >= 80 and counts["extended ordinary only vs short"]
    check_native(args,cases,"cm_minus2_split","unsigned")
    print(f"{len(cases)} native calls; additive CM-only fixtures at each width 65..104 and seed; "
          f"{dict(sorted(counts.items()))}")


if __name__ == "__main__":
    main()
