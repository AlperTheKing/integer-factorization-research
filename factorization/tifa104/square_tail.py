"""Check full physical sieve windows, square residuals, equal residuals and narrow unrestricted rank."""
import argparse
from collections import Counter, defaultdict, deque
import csv
import gzip
import hashlib
import io
from itertools import groupby
from math import gcd, isqrt, prod
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
HALVES = HERE / 'square_tail-halves.tsv'
LOW = HERE / 'cofactor-low8.txt.gz'
COLUMNS = ('n_hex bits positions halves low8 smooth square_extra square_extra_low8 equal_extra '
           'equal_and_square_rows distinct_retained accepted_nullity accepted_split_fill '
           'positions_with_square_divisor squareclass_rows squareclass_nullity squareclass_first_fill '
           'all_distinct all_peeled remaining_full_rows full_nullity full_split_fill full_split_position factor_hex').split()


def records(path):
    with path.open() as stream:
        return list(csv.DictReader(stream, delimiter='\t'))


def load():
    assert hashlib.sha256(HALVES.read_bytes()).hexdigest() == '8ac39b5ff2cb698cbe6c2da642b5f4e7f5172e61726b27a04c17eaeb115d9b0a'
    with gzip.open(LOW, 'rb') as stream:
        raw = stream.read()
    assert hashlib.sha256(raw).hexdigest() == '42c1572b0ab4938055771b6093860c1476becf9cb8b5d95a3ae330516a3fba15'
    cases = {}
    for line in raw.decode().splitlines():
        tag, *args = line.split()
        if tag == 'C':
            hn, k, _, *ps = args
            n = int(hn, 16)
            base = tuple(map(int, ps))
            assert tuple(sorted(set(base))) == base
            cases[n] = (int(k), base, {}, [])
        elif tag == 'B':
            index = int(args[0])
            cases[n][2][index] = set()
        else:
            assert tag == 'R'
            cases[n][2][index].add(int(args[0], 16))
    labels = {int(r['n_hex'],16):(int(r['p_hex'],16), int(r['q_hex'],16)) for r in records(HERE/'joint_holdout-inputs.tsv')}
    frames = io.StringIO()
    for hn, group in groupby(records(HALVES), key=lambda r:r['n_hex']):
        n = int(hn,16)
        k, primes, low, halves = cases[n]
        p, q = labels[n]
        assert p*q == n
        print('C', hn, k, *primes, file=frames)
        for row in group:
            sign, width, d = int(row['sign']), int(row['valid_bytes']), 1+int(row['q2'])
            a,b,c = (int(row[key+'_hex'],16) for key in 'abc')
            assert b*b-a*c == k*n
            assert len(halves)+1 == int(row['fill'])
            small, left = 1, a
            for ell in primes:
                while left%ell == 0:
                    left //= ell
                    small *= ell
            assert small == a and left == 1
            # Exclude nonunit numerators at every position using the known primes.
            # The prime labels enter only this retrospective check and output validation.
            for ell in (p,q):
                root = (-b * pow(d*a,-1,ell)) % ell
                first = root if sign == 1 else ell-1-root
                assert first >= width
            halves.append((sign,width,d,a,b,c))
            print('H',sign,width,d,a,b,c,file=frames)
        print('E',file=frames)
    return cases,labels,frames.getvalue()


def prime_parities(oracle, residuals):
    values = sorted(set(residuals)-{1})
    assert all(1<x<2**64 for x in values)
    inp = ''.join(f'{x:x}\n' for x in values)
    out = subprocess.run([oracle], input=inp, text=True, capture_output=True, check=True).stdout
    result = {1:()}
    for expected, line in zip(values,out.splitlines(),strict=True):
        x,*parity = (int(v,16) for v in line.split())
        assert x == expected and len(set(parity)) == len(parity)
        kernel = prod(parity)
        assert x % kernel == 0 and isqrt(x//kernel)**2 == x//kernel
        result[x] = tuple(parity)
    return result


def peel(rows, parities):
    sizes, ids = Counter(), defaultdict(int)
    for i,(_,_,r,_) in enumerate(rows):
        for p in parities[r]:
            sizes[p] += 1
            ids[p] ^= i
    queue = deque(p for p,k in sizes.items() if k==1)
    live = bytearray([1])*len(rows)
    while queue:
        p = queue.popleft()
        if sizes[p] != 1:
            continue
        i = ids[p]
        assert live[i]
        live[i] = 0
        for ell in parities[rows[i][2]]:
            sizes[ell] -= 1
            ids[ell] ^= i
            if sizes[ell] == 1:
                queue.append(ell)
    return [row for i,row in enumerate(rows) if live[i]]


def solve(n, primes, rows, external, labels, witness=None):
    # Every earlier dependency remains a dependency of the full matrix. Thus a
    # row peeled using the complete window cannot belong to any prefix witness.
    ids = {}
    pivots = {}
    depth = 0
    first = 0
    factor = 0
    position_u = 0
    for i,(fill,u,r,v) in enumerate(rows):
        value, bit = abs(v), int(v<0)
        for j,p in enumerate(primes,1):
            while value%p == 0:
                value //= p
                bit ^= 1<<j
        assert value == r
        for atom in external[r]:
            col = ids.setdefault(atom,len(primes)+1+len(ids))
            bit ^= 1<<col
        mask = 1<<i
        while bit:
            j = bit.bit_length()-1
            prior = pivots.get(j)
            if prior is None:
                pivots[j] = bit,mask
                break
            bit ^= prior[0]
            mask ^= prior[1]
        if bit:
            continue
        depth += 1
        if first:
            continue
        chosen = []
        x,y2 = 1,1
        while mask:
            next_bit = mask & -mask
            idx = next_bit.bit_length()-1
            chosen.append(idx)
            _,u,_,v = rows[idx]
            x = x*u % n
            y2 *= v
            mask ^= next_bit
        assert y2>0
        y = isqrt(y2)
        assert y*y == y2 and (x*x-y*y)%n == 0
        g = gcd(x-y,n)
        if 1<g<n:
            assert g in labels
            first,factor,position_u = fill,g,rows[i][1]
            if witness is not None:
                witness.extend((rows[j][0],rows[j][1]) for j in chosen)
    return depth,first,factor,position_u


def offset(halves, fill, u):
    if not fill:
        return 0
    sign, width, d, a, b, _ = halves[fill-1]
    x, rem = divmod(u-b,d*a)
    pos = x if sign>0 else -1-x
    assert not rem and 0<=pos<width
    return 1+sum(h[1] for h in halves[:fill-1])+pos


def analyze(n, context, labels, position_rows, expected, oracle, caps, witnesses):
    _,ps,low,halves = context
    rows = []
    observed = set()
    all_r = Counter()
    for fill,pos,r in position_rows:
        sign,width,d,a,b,c = halves[fill-1]
        x = pos if sign>0 else -1-pos
        assert 0<=pos<width
        u = d*a*x+b
        v = a*(a*(d*x)**2+2*b*d*x+c)
        assert v and (u*u-v)%n==0 and abs(v)%r==0
        all_r[r] += 1
        if abs(u) in observed:
            continue
        observed.add(abs(u))
        rows.append((fill,u,r,v))
    squares = {r for r in all_r if isqrt(r)**2 == r}
    policy = [row for row in rows if row[2] in squares or all_r[row[2]]>1]
    external = {r:(() if r in squares else (r,)) for r in all_r if r in squares or all_r[r]>1}
    depth, split, f, _ = solve(n,ps,policy,external,labels)
    npos = sum(h[1] for h in halves)
    assert expected == npos
    if n.bit_length()==80:
        assert len(position_rows) == npos
        parity = prime_parities(oracle, (r for _,_,r,_ in rows))
        base_primes = set(ps)
        assert all(base_primes.isdisjoint(s) for s in parity.values())
        squareclass = {r:prod(odd) for r,odd in parity.items()}
        has_square = sum(count for r,count in all_r.items() if squareclass[r] != r)
        frequencies = Counter(squareclass[r] for _,_,r,_ in rows)
        equivalent = [row for row in rows if squareclass[row[2]] == 1 or frequencies[squareclass[row[2]]]>1]
        class_labels = {r:(() if val == 1 else (val,)) for r,val in squareclass.items()}
        cls_null,cls_fill,_,_ = solve(n,ps,equivalent,class_labels,labels)
        live = peel(rows,parity)
        full,first,div,final_u = solve(n,ps,live,parity,labels)
        for max_odd in (1,2,3,99):
            for bound in (4096,8192,16384,32768,65536,262144,1048576,1<<64):
                allowed = {r for r, w in parity.items() if len(w)<=max_odd and max(w,default=0)<=bound}
                filtered = [row for row in live if row[2] in allowed]
                subset = peel(filtered,parity)
                witness=[] if (max_odd,bound)==(2,16384) else None
                rank_gap,hit,g,last_u = solve(n,ps,subset,parity,labels,witness)
                if witness:
                    slots=sorted(offset(halves,h,u) for h,u in witness)
                    assert slots[-1]==offset(halves,hit,last_u)
                    witnesses.writerow([f'{n:x}',context[0],','.join(map(str,slots)),f'{g:x}'])
                caps.writerow([f'{n:x}',max_odd,bound,len(filtered),sum(all_r[r] for r in allowed),
                               len(subset),rank_gap,hit,offset(halves,hit,last_u),f'{g:x}' if g else '-'])
        assert not split or (first and first<=split)
        assert full >= cls_null >= depth
        assert not cls_fill or (first and first<=cls_fill)
        exact=[has_square,len(equivalent),cls_null,cls_fill,
               len(rows),len(rows)-len(live),len(live),full,first,offset(halves,first,final_u)]
        f = div or f
    else:
        assert all(r in squares or count>=2 for r,count in all_r.items())
        exact = ['-']*10
    extras = sum(k for r,k in all_r.items() if r>1 and r in squares)
    low_extras = sum(r>1 and r in squares and u in low[fill] for fill,u,r,v in rows)
    paired = sum(k for r,k in all_r.items() if r not in squares and k>=2)
    out = [f'{n:x}',n.bit_length(),npos,len(halves),sum(map(len,low.values())),all_r[1],
           extras,low_extras,paired,all_r[1]+extras+paired,len(policy),depth,split,*exact,
           f'{f:x}' if f else '-']
    assert len(out)==len(COLUMNS)
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('sieve',type=Path)
    parser.add_argument('prime_oracle',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('caps',type=Path)
    parser.add_argument('witnesses',type=Path)
    args = parser.parse_args()
    cases,labels,frames = load()
    stream = subprocess.run([args.sieve.resolve(),'--all-narrow'],input=frames, text=True,
                            capture_output=True,check=True).stdout
    with args.output.open('w') as f, args.caps.open('w') as cf, args.witnesses.open('w') as wf:
        witnesses=csv.writer(wf,delimiter='\t',lineterminator='\n')
        witnesses.writerow('n_hex multiplier positions factor_hex'.split())
        caps=csv.writer(cf,delimiter='\t',lineterminator='\n')
        caps.writerow('n_hex max_odd bound rows_after_global_peel qualifying_positions remaining_rows nullity first_fill first_position factor_hex'.split())
        w=csv.writer(f,delimiter='\t',lineterminator='\n')
        w.writerow(COLUMNS)
        n=0
        for line in stream.splitlines()+['E']:
            tag,*args2=line.split()
            if tag in ('C','E'):
                if n:
                    w.writerow(analyze(n,cases[n],labels[n],rows,count,args.prime_oracle.resolve(),caps,witnesses))
                if tag=='C':
                    n,count=int(args2[0],16),int(args2[1])
                    rows=[]
            else:
                assert tag=='R'
                rows.append((int(args2[0]),int(args2[1]),int(args2[2],16)))


if __name__=='__main__':
    main()
