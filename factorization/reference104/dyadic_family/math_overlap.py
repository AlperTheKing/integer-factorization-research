"""Count distinct absolute numerators in fixed-budget dyadic and anchored schedules."""
import argparse
import csv
from itertools import combinations
from math import isqrt, log2, prod, sqrt
from pathlib import Path
from math_check import first_common, lanes


def mismatch(a, optimum):
    r = a / optimum
    return max(1/r, 2*r-1/r)


def exponents(optimum, m):
    e = max(3, min(59, int(log2(optimum / m))))
    return min((e,e+1), key=lambda j: mismatch(m << j, optimum))


def plan(n, width, anchored):
    d = n*(n % 8)
    optimum = sqrt(d/2)/width
    if anchored:
        split = []
        for p in range(3,8193,2):
            if not all(p%t for t in range(3,isqrt(p)+1,2)):
                continue
            if d%p and pow(d,(p-1)//2,p)==1:
                split.append(p)
            if len(split)==12:
                break
        masks = [()] + [(p,) for p in split] + list(combinations(split,2))
        packets = [(exponents(optimum,prod(s)),s) for s in masks]
        packets.sort(key=lambda row:(mismatch(prod(row[1]) << row[0],optimum),row[1]))
    else:
        e=exponents(optimum,1)
        packets=sorted(((j,()) for j in range(max(3,e-4),min(60,e+4)+1)),
                       key=lambda row:mismatch(1<<row[0],optimum))
    for exponent,mask in packets:
        period, residues = lanes(d,exponent,mask)
        for b in sorted({min(v,period-v) for v in residues}):
            assert (b*b-d) % (2*period) == 0
            yield b,period


def repeats(b, s, prior, width):
    low, high = b-s*width, b+s*(width-1)
    duplicates = set()
    for c,t in prior:
        for sign in (1,-1):
            other_low, other_high = sorted((sign*(c-t*width),sign*(c+t*(width-1))))
            start, end = max(low,other_low), min(high,other_high)
            common=first_common(b,s,sign*c,t)
            if start>end or common is None:
                continue
            z,step=common
            first = start+(z-start)%step
            duplicates.update(range(first,end+1,step))
    return len(duplicates)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input',type=Path)
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    with args.input.open() as source,args.output.open('w') as out:
        w=csv.writer(out,delimiter='\t',lineterminator='\n')
        w.writerow(['n_hex','bits','family','polynomials','physical','distinct_abs','repeated_abs'])
        for row in csv.DictReader(source,delimiter='\t'):
            if (row['panel'],row['seed'],row['shape'],row['id'])!=('train','1172003','balanced','0'):
                continue
            n=int(row['n_hex'],16)
            bits=int(row['bits'])
            width=next(w for hi,w in [(80,1024),(96,3072),(104,4096),(120,8192),(128,12288)] if bits<=hi)
            for anchored in [False,True]:
                total=0
                prior=[]
                for b,s in plan(n,width,anchored):
                    # Folded B is odd and S/2 is even. Hence +/- cannot collide
                    # within one lane: S does not divide 2B.
                    assert 2*b%s
                    total+=repeats(b,s,prior,width)
                    prior.append((b,s))
                    if len(prior)==64:
                        break
                physical=len(prior)*width*2
                if bits<=80:
                    explicit={abs(s*x+b) for b,s in prior for x in range(-width,width)}
                    assert physical-total==len(explicit)
                w.writerow([f'{n:x}',bits,'anchored' if anchored else 'dyadic',
                            len(prior),physical,physical-total,total])
if __name__=='__main__':
    main()
