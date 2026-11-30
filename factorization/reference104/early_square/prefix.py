"""Replay prefix ranks of the captured 20 SIQS streams using only emitted rows."""
from collections import Counter
import csv
import gzip
import io
from itertools import groupby
from math import gcd
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parent/"two_lp"


def read(path):
    with (gzip.open(path,"rt") if path.suffix==".gz" else path.open()) as f:
        yield from csv.DictReader(f, delimiter="\t")


def save(path, rows):
    text = io.StringIO()
    w = csv.DictWriter(text,fieldnames=list(rows[0]),delimiter="\t",lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    if path.suffix == ".gz":
        path.write_bytes(gzip.compress(text.getvalue().encode(),mtime=0))
    else:
        path.write_text(text.getvalue())


def jacobi(a,n):
    assert n > 0 and n%2
    a %= n
    sign = 1
    while a:
        while a%2==0:
            a//=2
            if n%8 in (3,5): sign = -sign
        if a%4 == n%4 == 3: sign = -sign
        a,n = n%a,a
    return sign if n==1 else 0


def odd_primes_of_squarefree(k):
    k = abs(k)
    factors=[]
    p=3
    while p*p<=k:
        if k%p==0:
            k//=p
            assert k%p
            factors.append(p)
        p+=2
    if k>1: factors.append(k)
    return factors


class ParityBasis:
    def __init__(self):
        self.pivots={}
        self.seen=0
        self.support=0

    def insert(self,mask):
        self.support |= mask
        self.seen+=1
        while mask:
            bit=mask.bit_length()-1
            if bit not in self.pivots:
                self.pivots[bit]=mask
                return True
            mask ^= self.pivots[bit]
        return False

    def nullity(self):
        return self.seen-len(self.pivots)


class Forest:
    """Spanning forest with FB parity on each edge, compressed by path XOR."""
    def __init__(self):
        self.parent={}
        self.size={}
        self.mask={}

    def find(self,x):
        if x not in self.parent:
            self.parent[x]=x
            self.size[x]=1
            self.mask[x]=0
        path=[]
        while self.parent[x]!=x:
            path.append(x)
            x=self.parent[x]
        m=0
        for v in reversed(path):
            m ^= self.mask[v]
            self.parent[v]=x
            self.mask[v]=m
        return x,m

    def insert(self,a,b,mask):
        a,x=self.find(a)
        b,y=self.find(b)
        mask ^= x^y
        if a==b: return mask
        if self.size[a]>self.size[b]: a,b=b,a
        self.parent[a]=b
        self.size[b]+=self.size[a]
        self.mask[a]=mask
        return None


def raw_mask(row, column):
    m=0
    for term in row["factors"].split(","):
        label,e=map(int,term.split("^"))
        if e%2:
            m |= 1<<column.setdefault(label,len(column))
    return m


def known_characters(columns,n,k):
    assert n%2 and k%2 and gcd(k,n)==1
    d=k*n
    masks=[0]*(2+len(odd_primes_of_squarefree(k))+int(d<0))
    for q,i in columns.items():
        symbols=[int(jacobi(q,n)<0), ((d*d-1)//8 if q==2 else ((q-1)//2)*((d-1)//2))%2]
        for ell in odd_primes_of_squarefree(k):
            a=-d//ell if q==ell else q
            assert a%ell
            symbols.append(int(jacobi(a,ell)<0))
        if d<0: symbols.append(int(q<0))
        for j,bit in enumerate(symbols):
            masks[j] |= bit<<i
    return masks


def condition_rank(characters,support):
    basis=ParityBasis()
    for char in characters: basis.insert(char&support)
    return len(basis.pivots)


def core(masks):
    """Repeated singleton deletion on the parity matrix at this checkpoint."""
    masks=list(masks)
    incidence={}
    xors={}
    for i,m in enumerate(masks):
        while m:
            b=m&-m
            incidence[b]=incidence.get(b,0)+1
            xors[b]=xors.get(b,0)^i
            m^=b
    queue=[b for b in incidence if incidence[b]==1]
    live=bytearray([1])*len(masks)
    while queue:
        b=queue.pop()
        if incidence[b]!=1: continue
        i=xors[b]
        assert live[i]
        live[i]=0
        m=masks[i]
        while m:
            v=m&-m
            m^=v
            incidence[v]-=1
            xors[v]^=i
            if incidence[v]==1: queue.append(v)
    return sum(live),sum(b for b in incidence if incidence[b])


def run_one(h, rows, meta, witness, output):
    n,k=int(h,16),int(meta["signed_k"])
    n_poly=int(meta["poly_count"])
    charged=int(meta["charged_positions"])
    length=charged//n_poly
    assert length*n_poly==charged and length%2==0
    column={}
    all_forest,one_forest=Forest(),Forest()
    all_basis,one_basis=ParityBasis(),ParityBasis()
    all_projected,one_projected=[],[]
    first_seq=first_poly=first_offset=0
    zero_count=0
    row_max={}
    for poly, block in groupby(rows,key=lambda row:int(row["poly"])):
        for row in block:
            assert row["native_kept"]=="1"
            a,b,seq=int(row["lp1"]),int(row["lp2"]),int(row["seq"])
            m=raw_mask(row,column)
            full=all_forest.insert(a,b,m)
            if full is not None:
                all_projected.append(full)
                if not all_basis.insert(full):
                    if not first_seq:
                        first_seq,first_poly,first_offset=seq,poly,int(row["x"])+length//2
                    zero_count+=1
            if a==1:
                one=one_forest.insert(a,b,m)
                if one is not None:
                    one_projected.append(one)
                    one_basis.insert(one)
        row_max[poly]=(seq,all_basis.seen,all_basis.nullity(),one_basis.seen,one_basis.nullity())
    total_seq=int(meta["eval_rows"])
    useful_seq,useful_poly=int(witness["useful_row"]),int(witness["poly"])
    assert (seq,poly)==(useful_seq,useful_poly)==(total_seq,n_poly)
    assert zero_count==int(witness["tested_dependencies"])
    assert first_seq and one_basis.nullity()==0
    final_offset=int(row["x"])+length//2
    assert 0<=final_offset<length
    prev=(0,0,0,0,0)
    for j in range(1,n_poly+1):
        prev=row_max.get(j,prev)
        output.append(dict(n_hex=h,poly=j,charged=j*length,last_admitted_seq=prev[0],
                           all_projected=prev[1],all_nullity=prev[2],
                           one_projected=prev[3],one_nullity=prev[4]))
    chars=known_characters(column,n,k)
    for vector in all_projected+one_projected:
        assert all((vector&c).bit_count()%2==0 for c in chars)
    physical=(useful_poly-1)*length+final_offset+1
    result=dict(bits=int(meta["bits"]),n_hex=h,k=k,eval_rows=total_seq,polys=n_poly,
                painted=charged,width=length,first_dependency_seq=first_seq,
                first_dependency_poly=first_poly,first_dependency_offset=first_offset,
                true_productive_seq=useful_seq,true_productive_poly=useful_poly,
                true_productive_offset=final_offset,point_prefix=physical,
                final_paint_suffix=charged-physical,full_nullity=zero_count,one_nullity=one_basis.nullity())
    for label,basis,masks in (("all",all_basis,all_projected),("one",one_basis,one_projected)):
        s,support=core(masks)
        count=condition_rank(chars,support)
        raw_dim=support.bit_count()
        assert s-(raw_dim-count)<=basis.nullity()
        result.update({label+"_projected":len(masks),label+"_core_rows":s,label+"_core_cols":raw_dim,
                       label+"_core_jacobi":int(bool(chars[0]&support)),label+"_core_char_rank":count,
                       label+"_core_bound":max(0,s-raw_dim+count)})
    return result


def main():
    meta={r["n_hex"]:r for r in read(DATA/"capture_streams.tsv")}
    witnesses={r["n_hex"]:r for r in read(DATA/"theory_witness.tsv") if r["mode"]=="all"}
    outcomes,polys=[],[]
    for n,rows in groupby(read(DATA/"capture_graph.tsv.gz"),key=lambda r:r["n_hex"]):
        outcomes.append(run_one(n,rows,meta[n],witnesses[n],polys))
    assert len(outcomes)==20 and len(polys)==sum(r["polys"] for r in outcomes)
    save(HERE/"prefix_inputs.tsv",outcomes)
    save(HERE/"prefix_polys.tsv.gz",polys)
    for k in ("full_nullity","one_core_char_rank","all_core_char_rank","all_core_bound"):
        print(k,Counter(r[k] for r in outcomes))
    print("total", {k:sum(r[k] for r in outcomes) for k in
                    ("eval_rows","polys","painted","final_paint_suffix","one_projected","all_projected")})


if __name__=="__main__":
    main()
