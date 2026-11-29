"""Differential check of live SSS progression, candidate and relation records.

Use a generator object built with -DSSS_TRACE, and the valuation sieve object.
Pass further objects or linker options with --link. All inputs are synthetic.

Hittmeir, https://arxiv.org/pdf/2301.10529, Table 1 and §3.2:
the 19--25 and 26--34 digit settings target 150/30 and 200/40 base sizes.
The reference https://github.com/sbaresearch/smoothsubsumsearch/blob/main/sssif/sss.py
filters the first 300/400 primes and their first fifth, includes 2 in the
small base, and draws six with replacement before deduplicating. It orders
the shifted polynomial roots, uses cumulative flips, takes both signed
representatives of each outer root, and accepts three votes. Its sentinel
adds m=M to the paper's M/q loop. The reference uses a floating ceil root
and a powersmooth batch filter before relation pairing and linear algebra.

Here the base contains 2 plus exactly 72 qualifying odd primes. The first
16 odd primes form S, four distinct indices are drawn, and valuations and
the ceiling root are exact. Mode 0 retains the CRT representative; mode 1
recenters each progression; mode 2 tests the three-vote rule throughout
the fixed centered interval; mode 3 admits every useful value there.
The modulo-2 root has one representative and never votes in the filter.
"""
import argparse
from collections import Counter
from functools import cache
import math
import os
from pathlib import Path
import subprocess
import tempfile


HERE = Path(__file__).resolve().parent
MASK = (1 << 64) - 1
GOLD = 0x9e3779b97f4a7c15
NEAR = 4503599625797880
FIXTURES = (68705320961 * 51538034689, 17592060215297 * 13193812377601,
            4503591171653633 * 3377697707261953, NEAR*NEAR+1)

BRIDGE = r"""
#include "subsum.h"
#include <inttypes.h>
#include <stdio.h>
void sss_trace_progression(unsigned draw,unsigned flip,unsigned dropped,const unsigned selected[4],
                           uint64_t M,uint64_t m,int64_t base) {
    printf("P %u %u %u %u %u %u %u %" PRIu64 " %" PRIu64 " %" PRId64 "\n",
           draw,flip,dropped,selected[0],selected[1],selected[2],selected[3],M,m,base);
}
void sss_trace_candidate(int64_t x,unsigned hits) {
    printf("C %" PRId64 " %u\n",x,hits);
}
static Word emit(void *ctx,Word t,int neg,const uint8_t exp[SSS_FB],unsigned large) {
    (void)ctx;
    printf("E %" PRIx64 " %016" PRIx64 " %d %u ",(uint64_t)(t>>64),(uint64_t)t,neg,large);
    for (unsigned i=0;i<SSS_FB;i++) printf("%02x",(unsigned)exp[i]);
    putchar('\n');
    return 0;
}
int main(void) {
    unsigned mode,draws;uint64_t hi,lo;
    if(scanf("%" SCNx64 " %" SCNx64 " %u %u",&hi,&lo,&mode,&draws)!=4) return 2;
    Word n=(Word)hi<<64|lo;
    SssBase b={0}; SssStats st={0};
    if(sss_base(&b,n)) return 3;
    printf("F %" PRIu64,b.ceil_root);
    for (unsigned i=0;i<SSS_FB;i++) printf(" %u:%u",b.p[i],b.root[i]);
    putchar('\n');
    if(sss_generate(&b,mode,draws,&st,emit,NULL)) return 4;
    printf("S %" PRIu64 " %" PRIu64 " %" PRIu64 " %" PRIu64 " %" PRIu64 "\n",
           st.draws,st.progressions,st.candidates,st.full,st.partial);
    return 0;
}
"""


@cache
def factor_base(n):
    b = math.isqrt(n)+1
    primes,roots = [2], [((1-b) % 2,)]
    p = 1
    while len(primes) < 73:
        p += 2
        if any(p % j == 0 for j in range(3,math.isqrt(p)+1,2)):
            continue
        assert n % p
        pair = tuple(x for x in range(p) if (x+b)**2 % p == n % p)
        if pair:
            assert len(pair) == 2
            primes.append(p)
            roots.append(pair)
    return b, tuple(primes), tuple(roots)


def draws(n, limit):
    state = (n ^ ((n>>64)*GOLD) ^ 0xd1b54a32d192ed03) & MASK
    for _ in range(limit):
        selected = []
        while len(selected) < 4:
            state = (state+GOLD) & MASK
            z = ((state ^ (state>>30))*0xbf58476d1ce4e5b9) & MASK
            z = ((z ^ (z>>27))*0x94d049bb133111eb) & MASK
            i = 1 + ((z ^ (z>>31)) & 15)
            if i not in selected:
                selected.append(i)
        yield selected


def progressions(n, mode, limit):
    _,primes,roots = factor_base(n)
    for draw,selected in enumerate(draws(n,limit)):
        M = math.prod(primes[i] for i in selected)
        for flip in range(4):
            # Construct each flipped CRT root afresh by successive lifting.
            root, step = 0, 1
            for j,i in enumerate(selected):
                p, z = primes[i], roots[i][int(j<=flip)]
                root += step * ((z-root)*pow(step,-1,p) % p)
                step *= p
            assert 0 <= root < M
            for dropped in (0,*selected):
                if dropped == selected[flip]:
                    continue
                m = M if dropped == 0 else M//primes[dropped]
                shift = root
                if mode:
                    shift = (root + m//2) % m - m//2
                yield (draw,flip,dropped,*selected,M,m,shift)


@cache
def possible_primes(outer, limit):
    return math.prod(p for p in outer if p >= limit)


@cache
def is_prime_small(n):
    return n > 1 and all(n % d for d in range(2,math.isqrt(n)+1))


def expected(n, mode, progression):
    b,primes,_ = factor_base(n)
    _,m,x = progression[-3:]
    outer = primes[17:]
    support = math.prod(outer)
    cut = math.prod(outer[:3])  # Three distinct outer primes are necessary.
    alpha_range = range(-256,257) if mode >= 2 else range(-outer[-1],outer[-1])
    candidates, relations = [], []
    for alpha in alpha_range:
        t = x + alpha*m
        f = (b+t)**2 - n
        assert f and f % m == 0
        if mode <= 2:
            # Direct divisibility of f, independent of native root transforms.
            # For modes 0/1 each prime p emits roots in [-p,p-1]. For
            # mode 2 every matching residue in the fixed interval counts.
            bound = -alpha if alpha < 0 else alpha+1
            allowed = possible_primes(outer,bound) if mode < 2 else support
            g = math.gcd(f, allowed)
            if g < cut:
                continue
            votes = sum(g % p == 0 for p in outer)
            if votes < 3:
                continue
            candidates.append((t,votes))
        # Factor the entire signed f(t), including the known factor m.
        # Mode 3 inspects every t, irrespective of its outer-prime votes.
        rem, powers = abs(f), bytearray(73)
        for i,p in enumerate(primes):
            while rem % p == 0:
                rem //= p
                powers[i] += 1
        if rem < 128*primes[-1]:
            assert rem == 1 or (rem > primes[-1] and is_prime_small(rem))
            relations.append(((b+t)%n,int(f<0),rem,bytes(powers)))
    return candidates, relations


def native(exe, n, mode, limit):
    query = f"{n>>64:x} {n&MASK:x} {mode} {limit}\n"
    run = subprocess.run([exe],input=query,capture_output=True,text=True,check=True)
    entries, groups = run.stdout.splitlines(), []
    head = entries[0].split()
    assert head[0] == "F"
    b,primes,roots = factor_base(n)
    assert int(head[1]) == b and [tuple(map(int,z.split(":"))) for z in head[2:]] == [
        (p,r[0]) for p,r in zip(primes,roots)]
    for line in entries[1:-1]:
        typ,*v = line.split()
        if typ == "P":
            groups.append((tuple(map(int,v)),[],[]))
        elif typ == "C":
            groups[-1][1].append(tuple(map(int,v)))
        elif typ == "E":
            hi,lo,neg,large,exp = v
            groups[-1][2].append((int(hi,16)<<64 | int(lo,16),int(neg),int(large),bytes.fromhex(exp)))
        else:
            raise ValueError(f"unexpected native record {typ}")
    tag,*stats = entries[-1].split()
    assert tag == "S"
    return groups, tuple(map(int,stats))


def check(exe, n, mode, limit):
    groups, stats = native(exe,n,mode,limit)
    totals = Counter()
    observed = []
    for prog, (actual, candidates, relations) in zip(progressions(n,mode,limit),groups,strict=True):
        assert prog == actual, (n,mode,prog,actual)
        want, useful = expected(n,mode,prog)
        if mode < 3:
            assert candidates == want, (n,mode,prog,"collision votes")
        assert relations == useful, (n,mode,prog,"relation mismatch",useful[:1],relations[:1])
        observed.extend(useful)
        totals["progressions"] += 1
        if mode < 3:
            totals["threshold_candidates"] += len(want)
            totals["exactly_three"] += sum(v == 3 for _,v in want)
        else:
            totals["exhaustive_arguments"] += 513
        totals["negative"] += sum(neg for _,neg,_,_ in useful)
        totals["full"] += sum(large == 1 for _,_,large,_ in useful)
        totals["partial"] += sum(large > 1 for _,_,large,_ in useful)
    assert stats[:2] == (limit, totals["progressions"])
    assert stats[2] == totals["threshold_candidates" if mode < 3 else "exhaustive_arguments"]
    assert stats[3:] == (totals["full"],totals["partial"])
    return totals, Counter(observed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("objects", nargs="+", type=Path, help="trace-enabled generator and valuation objects")
    parser.add_argument("--draws",type=int,default=2)
    parser.add_argument("--gmp-include",type=Path)
    parser.add_argument("--link",action="append",default=[])
    args = parser.parse_args()
    if args.draws < 1:
        parser.error("--draws must be positive")
    assert FIXTURES[-1] % 65537 == 0 and math.isqrt(FIXTURES[-1]) == NEAR
    total = [Counter() for _ in range(4)]
    lost, gained, extra = Counter(), Counter(), Counter()
    with tempfile.TemporaryDirectory() as tmp:
        source,exe = Path(tmp)/"check.c",Path(tmp)/"check"
        source.write_text(BRIDGE)
        includes = [f"-I{args.gmp_include}"] if args.gmp_include else []
        subprocess.run([os.environ.get("CC","cc"),"-std=c11",f"-I{HERE}",*includes,str(source),
                        *(str(p) for p in args.objects),*args.link,"-o",str(exe)],check=True)
        for n in FIXTURES:
            emitted = []
            for mode in range(4):
                counts, rows = check(exe,n,mode,args.draws)
                total[mode].update(counts)
                emitted.append(rows)
            lost.update(emitted[0] - emitted[1])
            gained.update(emitted[1] - emitted[0])
            assert not emitted[2] - emitted[3]
            extra.update(emitted[3] - emitted[2])
    assert lost and gained and extra
    for mode,counts in enumerate(total):
        assert counts["full"] and counts["partial"] and counts["negative"]
        if mode < 3:
            assert counts["exactly_three"]
        print(f"mode {mode}: {dict(counts)}")
    print(f"Native relation occurrences on {len(FIXTURES)} fixtures: centering +{sum(gained.values())}"
          f"/-{sum(lost.values())}; complete interval adds {sum(extra.values())} over its threshold filter.")


if __name__ == "__main__":
    main()
