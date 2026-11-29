"""Check the linked cm_square_index object against independent affine arithmetic.

Run: python3 check_square.py SQUARE_OBJECT LIMB2_OBJECT --limb-include YAFU_SRC/arith/limb
If GMP is outside the compiler search path, add --gmp-include DIR and --gmp-lib-dir DIR.
"""

import argparse
from collections import Counter
from functools import cache
from itertools import combinations
import os
from pathlib import Path
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
from check_cm import FOLD, LARGE, M, OFFSETS, exceptional, mul, prove_prime


# The separate copy exposes only its existing affine comparison inputs. It calls
# the original compare_block, and its return/status must match the timed object.
BRIDGE = r"""
#include <inttypes.h>
#include <stdio.h>
#include "cm_internal.h"
extern Word cm_square_index(Word, unsigned, int *);
static Word capture(Ring *r, const Point *p, const Word *x, const Word *keys,
                    unsigned start, unsigned end, int folded, int *event)
{
    if (start == BABIES) {
        putchar('a');
        for (unsigned i=0; i<POINTS; ++i) {
            if (!p[i].z) fputs(" O",stdout);
            else {
                Word v=mul(r,x[i],1);
                printf(" %" PRIx64 "%016" PRIx64,(uint64_t)(v>>64),(uint64_t)v);
            }
        }
        putchar('\n');
    }
    return compare_block(r,p,x,keys,start,end,folded,event);
}
#define cm_square_index debug_square_index
#define compare_block capture
#include "square_index.c"
#undef compare_block
#undef cm_square_index
int main(void)
{
    unsigned trace,x0;
    uint64_t hi,lo;
    while (scanf("%u %u %" SCNx64 " %" SCNx64,&trace,&x0,&hi,&lo)==4) {
        Word n=((Word)hi<<64)|lo;
        int stage;
        Word d=cm_square_index(n,x0,&stage);
        if (trace) {
            int e;
            if (debug_square_index(n,x0,&e)!=d || e!=stage) return 1;
        }
        printf("r %" PRIx64 "%016" PRIx64 " %d\n",(uint64_t)(d>>64),(uint64_t)d,stage);
    }
    return ferror(stdin)||ferror(stdout);
}
"""

SMALL = (1009,1033,1153,2039,2969,3833,4261,6211,6277,6553,6977,7481,7853,
         7873,8501,12457,14593,16481,17189,65537,65539,65543,(1<<31)-1)
PRIMES = (*SMALL,(1<<61)-1,(1<<89)-1,*LARGE)


def certify_fixtures():
    mersenne = {2**e-1: e for e in (31,61,89)}
    for p in PRIMES:
        if p in mersenne:
            s = 4
            for _ in range(mersenne[p]-2):
                s = (s*s-2) % p
            assert s == 0
        else:
            prove_prime(p)


@cache
def reference(p, x0):
    b = x0**3+x0
    a = b*b % p
    q = mul(M, (b*x0 % p,a), p,a)
    if exceptional(q):
        return None, set(), set()

    def x(index):
        point = mul(index,q,p,a)
        return None if point is None else point[0]

    babies = [x(j*j) for j in OFFSETS]
    plain = [x(j) for j in OFFSETS]
    values = babies.copy()
    folded_hits, square_hits = set(), set()
    for k in range(2,52):
        square = x((30*k)**2)
        values.append(square)
        linear = x(30*k)
        for j in range(len(babies)):
            if babies[j] is not None and babies[j] == square:
                square_hits.add((k,j))
            if plain[j] is not None and linear is not None and (plain[j]**2-linear**2) % p == 0:
                # This implication includes the case where both squared
                # indices land at infinity, represented here by None.
                assert square == babies[j], (p,x0,k,j)
                folded_hits.add((k,j))
    return values, folded_hits, square_hits


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("square_object", type=Path)
    parser.add_argument("limb2_object", type=Path)
    parser.add_argument("--limb-include", required=True, type=Path)
    parser.add_argument("--gmp-include", type=Path)
    parser.add_argument("--gmp-lib-dir", type=Path)
    args = parser.parse_args()
    certify_fixtures()
    cases = [(p,None,x) for x in (2,3) for p in PRIMES]
    for x in (2,3):
        pairs = list(combinations(SMALL,2))
        pairs.extend((p,q) for p in SMALL for q in LARGE[:4])
        pairs.extend((p,p) for p in (FOLD[x],*LARGE[:2]))
        cases.extend((p,q,x) for p,q in pairs)
    rows = []
    for p,q,x in cases:
        n = p if q is None else p*q
        assert n < 1 << 104
        rows.append(f"{int(q is None)} {x} {n>>64:x} {n%(1<<64):x}\n")

    with tempfile.TemporaryDirectory() as tmp:
        source, exe = Path(tmp)/"bridge.c", Path(tmp)/"bridge"
        source.write_text(BRIDGE)
        cmd = [os.environ.get("CC","cc"),"-std=c11","-O2","-I",str(Path(__file__).resolve().parent),
               "-I",str(args.limb_include)]
        if args.gmp_include:
            cmd.extend(["-I",str(args.gmp_include)])
        if args.gmp_lib_dir:
            cmd.extend(["-L",str(args.gmp_lib_dir)])
        cmd.extend([str(source),str(args.square_object),str(args.limb2_object),"-lgmp","-o",str(exe)])
        subprocess.run(cmd,check=True)
        run = subprocess.run([exe],input="".join(rows),text=True,capture_output=True,check=True)

    lines = iter(run.stdout.splitlines())
    coords = folded_count = 0
    stages = Counter()
    for p,q,x in cases:
        values, folded, hits_p = reference(p,x)
        if q is None:
            folded_count += len(folded)
            if values is not None:
                kind,*points = next(lines).split()
                assert kind == "a"
                assert [None if t == "O" else int(t,16) for t in points] == values, (p,x)
                coords += len(points)
        kind,divisor,stage = next(lines).split()
        d,stage = int(divisor,16),int(stage)
        assert kind == "r"
        if q is None:
            assert d == stage == 0, (p,x,d,stage)
            continue
        other, _, hits_q = reference(q,x)
        assert (d in (p,q) and stage in (1,2,3)) if d else stage == 0
        if stage == 3:
            assert hits_p if d == p else hits_q, (p,q,x,d)
        if p != q and values is not None and other is not None and hits_p ^ hits_q:
            assert d, (p,q,x)
        stages[stage] += 1
    assert next(lines,None) is None
    print(f"{len(cases)} calls to linked object; {coords} exact abscissas; "
          f"{folded_count} folded-pair inclusions; composite outcomes by stage {dict(sorted(stages.items()))}")


if __name__ == "__main__":
    main()
