"""Certify odd-prime rank of exact QS rational rows using gcd-free atoms and integer minors."""
import argparse
from collections import Counter, deque
import csv
import ctypes
from functools import cache
import gzip
from itertools import groupby, zip_longest
import json
from math import gcd, isqrt, prod
from pathlib import Path
import random


def primes_to(limit):
    sieve = bytearray([1]) * (limit+1)
    sieve[:2] = bytes(2)
    for x in range(2,isqrt(limit)+1):
        if sieve[x]:
            sieve[x*x::x] = bytes((limit-x*x)//x+1)
    return [i for i,v in enumerate(sieve) if v]


TRIAL = primes_to(401)


def iroot(n, e):
    if e == 2:
        return isqrt(n)
    bottom = 1 << ((n.bit_length()-1)//e)
    top = bottom << 1
    while top-bottom > 1:
        middle = (top+bottom)//2
        if pow(middle,e) <= n:
            bottom = middle
        else:
            top = middle
    return bottom


@cache
def primitive_atom(x):
    """Return (b,d) with x=b**d, b not a perfect positive power."""
    assert x>1
    for prime in primes_to(x.bit_length()-1):
        root = iroot(x,prime)
        if root**prime == x:
            base,degree = primitive_atom(root)
            return base,prime*degree
    return x,1


def coprime_basis(numbers):
    """Refine by exact pairwise gcd until every remaining nontrivial block is disjoint."""
    blocks = []
    pending = sorted(set(numbers)-{1})
    while pending:
        z = pending.pop()
        for idx,x in enumerate(blocks):
            g = gcd(x,z)
            if g == 1:
                continue
            while z%x == 0:
                z //= x
            if z == 1:
                break
            g = gcd(x,z)
            if g > 1:
                assert g<x
                blocks.pop(idx)
                pending.extend(f for f in (g,x//g,z//g) if f>1)
                z = 1
                break
        if z>1:
            blocks.append(z)
    return sorted(blocks)


def canonical_rows(n, rows, signed=False):
    seen = set()
    result = []
    duplicates = identities = 0
    for u,v in rows:
        assert u and v and (u*u-v)%n == 0 and gcd(u*v,n)==1
        g = gcd(u*u,v)
        ratio = (u*u//g,v//g)
        if ratio==(1,1):
            identities += 1
        elif ratio in seen:
            duplicates += 1
        else:
            seen.add(ratio)
            result.append((abs(u),v if signed else abs(v)))
    return result,duplicates,identities


def valuations(rows):
    """Exact prime-column lattice, without factoring residual composite atoms."""
    integers = {x for row in rows for x in row}
    fact = {}
    remainders = {}
    for value in integers:
        x = value
        f = {}
        for p in TRIAL:
            if x%p==0:
                e = 0
                while x%p==0:
                    x//=p
                    e+=1
                f[p]=e
        fact[value]=f
        remainders[value]=x
    blocks=coprime_basis(remainders.values())
    atoms=[primitive_atom(b) for b in blocks]
    prior=1
    for base,degree in atoms:
        assert degree>0 and gcd(base,prior)==1
        prior*=base
    for value,x in remainders.items():
        if x>1:
            for block,(base,degree) in zip(blocks,atoms):
                if x%block==0:
                    e=0
                    while x%block==0:
                        x//=block
                        e+=1
                    fact[value][base]=degree*e
                if x==1:
                    break
        assert x==1 and prod(k**v for k,v in fact[value].items())==value
    result=[]
    for u,v in rows:
        powers=Counter({p:2*e for p,e in fact[u].items()})
        powers.subtract(fact[v])
        result.append({p:e for p,e in powers.items() if e})
    return result


class Flint:
    """Only exact integer matrix operations are called through the FLINT C ABI."""

    def __init__(self, path):
        self.lib=ctypes.CDLL(str(Path(path).resolve()))
        lib=self.lib
        ptr=ctypes.c_void_p
        word=ctypes.c_long
        for name,params,ret in (
            ('fmpz_mat_init',[ptr,word,word],None),('fmpz_mat_clear',[ptr],None),
            ('fmpz_mat_entry',[ptr,word,word],ptr),('fmpz_set_si',[ptr,word],None),
            ('fmpz_init',[ptr],None),('fmpz_clear',[ptr],None),('fmpz_get_str',[ptr,ctypes.c_int,ptr],ptr),
            ('flint_free',[ptr],None),('fmpz_mat_det',[ptr,ptr],None),('fmpz_mat_snf',[ptr,ptr],None)):
            fn=getattr(lib,name)
            fn.argtypes=params
            fn.restype=ret

    def integer(self,ptr):
        s=self.lib.fmpz_get_str(None,10,ptr)
        try:
            return int(ctypes.string_at(s))
        finally:
            self.lib.flint_free(s)

    def matrix(self,rows,cols):
        # Opaque storage, aligned to native words. Current FLINT's
        # fmpz_mat_struct has four word fields; allocation leaves extra room.
        data=(ctypes.c_long*8)()
        self.lib.fmpz_mat_init(data,len(rows),len(cols))
        pos={k:j for j,k in enumerate(cols)}
        for i,r in enumerate(rows):
            for k,v in r.items():
                if k in pos:
                    assert -(1<<62)<=v<1<<62
                    self.lib.fmpz_set_si(self.lib.fmpz_mat_entry(data,i,pos[k]),v)
        return data

    def det(self,rows,cols):
        assert len(rows)==len(cols)
        data=self.matrix(rows,cols)
        out=ctypes.c_long()
        self.lib.fmpz_init(ctypes.byref(out))
        try:
            self.lib.fmpz_mat_det(ctypes.byref(out),data)
            return self.integer(ctypes.byref(out))
        finally:
            self.lib.fmpz_clear(ctypes.byref(out))
            self.lib.fmpz_mat_clear(data)

    def smith(self,rows):
        cols=sorted({k for row in rows for k in row})
        data=self.matrix(rows,cols)
        target=self.matrix([{} for _ in rows],cols)
        try:
            self.lib.fmpz_mat_snf(target,data)
            return [self.integer(self.lib.fmpz_mat_entry(target,i,i))
                    for i in range(min(len(rows),len(cols)))]
        finally:
            self.lib.fmpz_mat_clear(target)
            self.lib.fmpz_mat_clear(data)


def modular_columns(rows, prime, attempt):
    """Select a maximal independent column set by row elimination modulo prime."""
    freq=Counter(k for row in rows for k in row)
    cols=sorted(freq)
    if attempt:
        random.Random(1181*attempt+prime).shuffle(cols)
    cols.sort(key=freq.__getitem__)
    index={k:i for i,k in enumerate(cols)}
    piv={}
    for row in rows:
        d={index[k]:v%prime for k,v in row.items() if v%prime}
        while d:
            t=min(d)
            v=d[t]
            if t not in piv:
                inv=pow(v,-1,prime)
                piv[t]={k:w*inv%prime for k,w in d.items()}
                break
            for k,w in piv[t].items():
                a=(d.get(k,0)-v*w)%prime
                if a:
                    d[k]=a
                else:
                    d.pop(k,None)
    return [cols[i] for i in sorted(piv)]


def odd_part(n):
    n=abs(n)
    return n//(n&-n) if n else 0


def direct_minor(raw, columns):
    """Read only named atom columns, and independently recompute their determinant."""
    assert len(columns)==len(raw)
    product=1
    for b in columns:
        # This check certifies gcd of the unknown prime multiplicities in b is 1.
        assert primitive_atom(b)==(b,1) and gcd(product,b)==1
        product*=b
    sparse=[]
    for u,v in raw:
        hit={}
        for i,b in enumerate(columns):
            if u%b and v%b:
                # An incomplete divisor would invalidate the atom projection.
                assert gcd(u*v,b)==1
                continue
            a,c=u,v
            e=0
            while a%b==0:
                a//=b
                e+=2
            while c%b==0:
                c//=b
                e-=1
            assert gcd(a*c,b)==1
            if e:
                hit[i]=e
        sparse.append(hit)
    return cofactor_det(sparse,len(columns))


def cofactor_det(rows, dimension):
    """Expand sparse singleton columns, then use exact fraction-free elimination."""
    active_rows=set(range(dimension))
    active_cols=set(range(dimension))
    neighbors=[set() for _ in range(dimension)]
    for i,row in enumerate(rows):
        for j,v in row.items():
            if v:
                neighbors[j].add(i)
    stack=deque(j for j,c in enumerate(neighbors) if len(c)<=1)
    multiplier=1
    while stack:
        j=stack.pop()
        if j not in active_cols:
            continue
        if not neighbors[j]:
            return 0,len(active_cols)
        i,=neighbors[j]
        sign=sum(k<i for k in active_rows)+sum(k<j for k in active_cols)
        multiplier*=(-1 if sign%2 else 1)*rows[i][j]
        active_rows.remove(i)
        active_cols.remove(j)
        for k in rows[i]:
            if k in active_cols:
                neighbors[k].discard(i)
                if len(neighbors[k])<=1:
                    stack.append(k)
    size=len(active_rows)
    if not size:
        return multiplier,0
    matrix=[[rows[i].get(j,0) for j in sorted(active_cols)] for i in sorted(active_rows)]
    prior=1
    for j in range(size-1):
        pivot=next((r for r in range(j,size) if matrix[r][j]),None)
        if pivot is None:
            return 0,size
        if pivot!=j:
            matrix[j],matrix[pivot]=matrix[pivot],matrix[j]
            multiplier=-multiplier
        a=matrix[j][j]
        for r in range(j+1,size):
            entry=matrix[r][j]
            for k in range(j+1,size):
                numerator=a*matrix[r][k]-entry*matrix[j][k]
                matrix[r][k],rem=divmod(numerator,prior)
                assert rem==0
        prior=a
    return multiplier*matrix[-1][-1],size


def replay(path,traces):
    """Verify minor certificates without FLINT, a gcd-free decomposition, or modular pivots."""
    stats=Counter()
    with gzip.open(path,'rt') as cert:
        actual=(case for data in traces for case in trace(data))
        for record, line in zip_longest(actual,cert):
            assert record is not None and line is not None
            panel,idx,n,raw=record
            row=json.loads(line)
            assert (panel,idx,n)==(row['panel'],row['case'],int(row['n_hex'],16))
            ds,dups,ids=canonical_rows(n,raw)
            assert (len(raw),len(ds),dups,ids)==(row['rows'],row['distinct'],row['duplicates'],row['identity'])
            c=row['certificate']
            assert c['kind']=='minors'
            g=0
            for cols,d in c['minors']:
                actual_det,core=direct_minor(ds,cols)
                assert actual_det==d
                g=gcd(g,d)
                stats['max_dense_core']=max(stats['max_dense_core'],core)
            assert g==c['gcd'] and odd_part(g)==1
            stats['inputs']+=1
            stats['rows']+=len(ds)
    return stats


def repr_rows(n, rows, mode):
    """Generate the three finite representative families by nearest-integer reduction."""
    for u,v in rows:
        yield u,v
        if mode=='native':
            continue
        center=u-n*((u+n//2)//n)
        for anchor in (u,center):
            for j in range(-2,3):
                yield anchor+j*n,v
        if mode=='rational':
            for b in (2,3,5,7,11,13):
                assert gcd(b,n)==1
                numerator=b*u
                center=numerator-n*((numerator+n//2)//n)
                for j in (-1,0,1):
                    yield center+j*n,b*b*v


def strip_shared(value,other):
    while (g:=gcd(value,other))>1:
        value//=g
    return value


def batch_shared(values):
    """gcd(c_i, product(c_j for j != i)), using a product/remainder tree."""
    if not values:
        return []
    tree=[values]
    while len(tree[-1])>1:
        level=tree[-1]
        tree.append([prod(level[i:i+2]) for i in range(0,len(level),2)])
    rem=tree[-1]
    for level in reversed(tree[:-1]):
        rem=[rem[i//2]%(value*value) for i,value in enumerate(level)]
    return [gcd(value,t//value) for value,t in zip(values,rem,strict=True)]


def representatives_check(n,rows,mode,flint,survivor=None):
    signed,_,_=canonical_rows(n,repr_rows(n,rows,mode),signed=True)
    pairs=[(u,abs(v)) for u,v in signed]
    reduced=[]
    for u,v in pairs:
        g=gcd(u*u,v)
        reduced.append((u*u//g,v//g))
    # Use exactly the prime support of the reduced rational denominators.
    den=lcm_many(v for _,v in reduced)
    numerators=[]
    for a,_ in reduced:
        c=strip_shared(a,den)
        # Dividing all multiplicities by two keeps the same odd-unit pivots.
        while c>1 and (r:=isqrt(c))**2==c:
            c=r
        numerators.append(c)
    pending=list(range(len(pairs)))
    passes=[]
    while pending:
        vals=[numerators[i] for i in pending]
        keep=[]
        for i,other in zip(pending,batch_shared(vals),strict=True):
            c=strip_shared(numerators[i],other)
            if c==1 or odd_part(primitive_atom(c)[1])!=1:
                keep.append(i)
        passes.append(len(pending)-len(keep))
        if keep==pending:
            break
        pending=keep
    remainder=[pairs[i] for i in pending]
    if survivor:
        for i in pending:
            numerator,denominator=reduced[i]
            degree=primitive_atom(numerator)[1] if numerator>1 else 0
            survivor(i,numerator,-denominator if signed[i][1]<0 else denominator,degree)
    if remainder:
        cert=certify(valuations(remainder),flint)
        assert cert['kind']=='minors'
        for cols,d in cert['minors']:
            assert direct_minor(remainder,cols)[0]==d
    return [len(pairs),passes[0],sum(passes),len(remainder)]


def lcm_many(values):
    result=1
    for v in set(values):
        result=result//gcd(result,v)*v
    return result


def certify(rows,flint,attempts=8):
    """Return verifiable column selections or a rank obstruction/full SNF."""
    minors=[]
    g=0
    for attempt in range(attempts):
        odd=odd_part(g)
        small=next((p for p in TRIAL[1:] if odd and odd%p==0),None)
        prime=small or (3,5,7,11,13,17,19,23)[attempt%8]
        cols=modular_columns(rows,prime,attempt)
        if len(cols)<len(rows):
            return {'kind':'deficient','prime':prime,'rank_mod_prime':len(cols)}
        d=flint.det(rows,cols)
        assert d%prime
        minors.append((cols,d))
        g=gcd(g,d)
        if odd_part(g)==1:
            return {'kind':'minors','gcd':g,'minors':minors}
    diag=flint.smith(rows)
    return {'kind':'smith','diagonal':diag,'rank':sum(x!=0 for x in diag)}


def trace(path):
    if path.suffix=='.gz':
        with gzip.open(path,'rt') as f:
            reader=csv.DictReader(f,delimiter='\t')
            for (panel,idx,h),group in groupby(reader,key=lambda r:(r['panel'],r['case'],r['n_hex'])):
                raw=[(int(r['u_hex'],16),int(r['v_hex'],16)) for r in group]
                yield panel,int(idx),int(h,16),raw
    else:
        idx=-1
        with path.open() as f:
            for line in f:
                parts=line.split()
                if parts[0]=='I':
                    idx+=1
                    n=int(parts[1],16)
                    raw=[]
                elif parts[0]=='R':
                    raw.append((int(parts[1],16),int(parts[2],16)))
                elif parts[0]=='E':
                    yield path.parent.name,idx,n,raw


def selftest(flint):
    assert primitive_atom(36**15)==(6,30)
    assert coprime_basis([12,18,20,35]) == [2,3,5,7]
    assert valuations([(2**13*449,3*449**2),(2,(-1+1800)**2)])[0]=={2:26,3:-1}
    for mat,diag in [
            ([{2:1,3:1},{2:1,3:-1}],[1,2]),
            ([{2:2,3:3,5:5}],[1]),
            ([{2:6},{3:3}],[3,6]),
            ([{2:-12},{3:4}],[4,12]),
            ([{2:1,3:2},{2:2,3:4}],[1,0])]:
        assert flint.smith(mat)==diag
        cert=certify(mat,flint)
        assert (cert['kind']=='minors')==(all(odd_part(v)==1 for v in diag))
    rng=random.Random(811)
    for size in range(1,9):
        for _ in range(4):
            rows=[{j:v for j in range(size) if (v:=rng.randrange(-2,3))} for _ in range(size)]
            assert cofactor_det(rows,size)[0]==flint.det(rows,list(range(size)))
    for _ in range(20):
        sample=[rng.randrange(1,128) for _ in range(rng.randrange(2,15))]
        assert batch_shared(sample)==[gcd(x,prod(sample)//x) for x in sample]


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--flint',type=Path)
    ap.add_argument('--verify',type=Path,help='verify saved minors directly with the Python standard library')
    ap.add_argument('--representatives',action='store_true',
                    help='check first 72-, 88-, 104-bit case of each panel in all three modes')
    ap.add_argument('--exceptions',type=Path,
                    help='check all panel/case/mode records with positive local-pivot count in a TSV')
    ap.add_argument('--survivors',type=Path,
                    help='write signed reduced values of every row left after fixed-support private elimination')
    ap.add_argument('--limit',type=int)
    ap.add_argument('--certificate',type=Path,help='write replayable integer column minors as JSONL.GZ')
    ap.add_argument('traces',type=Path,nargs='*')
    args=ap.parse_args()
    if args.verify:
        print(dict(replay(args.verify,args.traces)))
        return
    if args.flint is None:
        ap.error('supply --flint for certificate generation')
    flint=Flint(args.flint)
    selftest(flint)
    if args.representatives or args.exceptions:
        import sys
        writer=csv.writer(sys.stdout,delimiter='\t',lineterminator='\n')
        writer.writerow('panel case n_hex bits mode physical distinct first_private all_private residual_certified'.split())
        left=[]
        seen=set()
        targets={}
        if args.exceptions:
            with args.exceptions.open() as f:
                targets={(r['panel'],int(r['case']),r['mode']):int(r['unique'])
                         for r in csv.DictReader(f,delimiter='\t') if int(r['local'])>0}
            assert targets
        checked=set()
        for path in args.traces:
            for panel,idx,n,raw in trace(path):
                bits=n.bit_length()
                if targets:
                    modes=[m for m in ('native','shift','rational') if (panel,idx,m) in targets]
                else:
                    if bits not in (72,88,104) or (panel,bits) in seen:
                        continue
                    seen.add((panel,bits))
                    modes=('native','shift','rational')
                for mode in modes:
                    def record_left(i,num,den,deg):
                        left.append([panel,idx,format(n,'x'),mode,i,
                                     format(num,'x'),format(den,'x'),deg])
                    counts=representatives_check(n,raw,mode,flint,record_left if args.survivors else None)
                    if targets:
                        assert targets[panel,idx,mode]==counts[0]
                        checked.add((panel,idx,mode))
                    writer.writerow([panel,idx,format(n,'x'),bits,mode,len(raw),
                                     *counts])
                    sys.stdout.flush()
        if targets:
            assert checked==targets.keys()
        else:
            assert all((p,bits) in seen for p,_ in seen for bits in (72,88,104))
        if args.survivors:
            with args.survivors.open('x') as f:
                w=csv.writer(f,delimiter='\t',lineterminator='\n')
                w.writerow('panel case n_hex mode generator_index numerator_hex signed_denominator_hex numerator_content'.split())
                w.writerows(left)
        return
    out=gzip.open(args.certificate,'xt') if args.certificate else None
    try:
        for path in args.traces:
            totals=Counter()
            for panel,idx,n,raw in trace(path):
                if args.limit is not None and idx>=args.limit:
                    continue
                unique,dups,ids=canonical_rows(n,raw)
                mat=valuations(unique)
                cert=certify(mat,flint)
                cols={k for r in mat for k in r}
                if out:
                    out.write(json.dumps({'panel':panel,'case':idx,'n_hex':hex(n)[2:],
                         'rows':len(raw),'distinct':len(mat),'duplicates':dups,'identity':ids,
                         'columns':len(cols),'certificate':cert},separators=(',',':'))+'\n')
                totals['inputs']+=1
                totals['rows']+=len(raw)
                totals['distinct']+=len(mat)
                totals[cert['kind']]+=1
                totals['max_minors']=max(totals['max_minors'],len(cert.get('minors',[])))
                if cert['kind']=='smith':
                    totals['smith_full_odd']+=len(cert['diagonal'])==len(mat) and all(odd_part(d)==1 for d in cert['diagonal'])
            print(path,dict(totals),flush=True)
    finally:
        if out:
            out.close()


if __name__=='__main__':
    main()
