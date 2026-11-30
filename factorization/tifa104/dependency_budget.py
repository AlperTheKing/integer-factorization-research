"""Oracle for the first factor-producing positive-square dependency in actual TIFA SIQS batches."""
import argparse
import collections
import csv
import hashlib
import io
import math
from pathlib import Path
import subprocess
import tempfile

from build_variant import compile_objects, link
from tail_build import one

HERE=Path(__file__).resolve().parent
TRACE=r'''
        {
            extern unsigned long long budget_fills, budget_bytes;
            gmp_fprintf(stderr, "B %Zx %llu %llu %u %u %u", context->n, budget_fills,
                        budget_bytes, context->xpool->length, nrels, context->u->length);
            for (uint32_t i=0;i<context->factor_base->length;i++)
                fprintf(stderr, " %u", context->factor_base->data[i]);
            fputc('\n',stderr);
            mpz_t v;
            mpz_init(v);
            for (uint32_t j=nrels;j<context->u->length;j++) {
                const uint32_t aidx=context->a_idx_for_smooth->data[j];
                mpz_mul(v,context->smooth_redgx->data[j],context->a_values->data[aidx]);
                gmp_fprintf(stderr, "R %Zx %Zx %Zx\n", context->u->data[j],v,context->smooth_redgx->data[j]);
            }
            mpz_clear(v);
        }
'''
ROW_DUMP=r'''
        const binary_matrix_t *m=context->matrix;
        gmp_fprintf(stderr, "M %Zx %u %u\n",context->n,m->nrows,m->ncols);
        for (uint32_t i=0;i<m->nrows;i++) {
            gmp_fprintf(stderr, "V %Zx ",context->u->data[i]);
            for (uint32_t j=0;j<m->ncols;j++)
                fputc('0'+get_matrix_bit(i,j,m),stderr);
            fputc('\n',stderr);
        }
'''


def build(args):
    src=args.stock/'tifa_factor-0.5.1/lib'
    if args.expanded:
        solver=(args.expanded/'siqs.c').read_text()
        sieve=(args.expanded/'siqs_sieve.c').read_text()
        shared=[args.expanded/f'{k}.o' for k in ('fill','scan','tail','negative')]
    else:
        solver=(src/'algo/src/siqs.c').read_text()
        sieve=(src/'utils/src/siqs_sieve.c').read_text()
        assert hashlib.sha256(solver.encode()).hexdigest()=='5c47926b8c410e68c57c59d232f3890309482c02610d1e0d200a6a2d58413f35'
        shared=[]
    anchor='            if (((++fills & 15) == 0) && tifa_should_stop()) {'
    solver=one(solver,anchor,'''            {
                extern unsigned long long budget_fills, budget_bytes;
                fprintf(stderr,"H %u %llu %llu\\n",context->xpool->length,budget_fills,budget_bytes);
            }
'''+anchor)
    bern='#include <stdio.h>\n'+(src/'utils/src/bernsteinisms.c').read_text()
    emit='a_for_smooth_gx->length++;'
    assert bern.count(emit)==3
    bern=bern.replace(emit,emit+'''            gmp_fprintf(stderr,"A %u %Zx %Zx\\n",k,xi->data[xi->length-1],smooth_yi->data[smooth_yi->length-1]);
''')
    anchor='        keep_relations_with_smooth_gx(context);'
    solver=one(solver,anchor,anchor+TRACE)
    anchor='        relations = find_dependencies(context->matrix, params->linalg_method);'
    solver=one(solver,anchor,ROW_DUMP+anchor)
    anchor='    START_EXTRA_TIMER(fill);'
    sieve=one(sieve,anchor,anchor+'''
    extern unsigned long long budget_fills, budget_bytes;
    budget_fills++;
    budget_bytes+=sieve->sieve->length;
''')
    args.out.mkdir()
    objs=compile_objects(args.stock,args.out,{'siqs.c':solver,'siqs_sieve.c':sieve,'bernsteinisms.c':bern})
    bridge=(HERE.parent/'hasse104/tifa_driver.c').read_text()
    if args.expanded:
        bridge=one(bridge,'TIFA_FACTOR_RANDOM','TIFA_FACTOR_BALANCED')
    # The stream is cost counters only; service clock outputs are unused.
    init='int main(void)'
    bridge=one(bridge,init,'unsigned long long budget_fills, budget_bytes;\n'+init)
    start='        uint64_t cpu = nanos(CLOCK_THREAD_CPUTIME_ID);'
    bridge=one(bridge,start,'        budget_fills=0; budget_bytes=0; fprintf(stderr,"I %s\\n",hex);\n'+start)
    end='        if (p != expected_p || q != expected_q) abort();'
    bridge=one(bridge,end,end+'\n        fprintf(stderr,"E %llu %llu\\n",budget_fills,budget_bytes);')
    wrapper=args.out/'dependency-budget.c';wrapper.write_text(bridge)
    link(args.stock,args.out/'service',wrapper,objs+shared,args.flint,args.gmp,args.mpfr)


def bit_positions(mask):
    while mask:
        bit=mask & -mask
        yield bit.bit_length()-1
        mask-=bit


def gf_basis(value, mask, basis, low=False):
    while value:
        pivot=(value & -value if low else value).bit_length()-1
        if pivot not in basis:
            basis[pivot]=(value,mask)
            return 0
        a,b=basis[pivot]
        value^=a
        mask^=b
    return mask


def parity(v,fb):
    assert v
    bits=int(v<0)
    remain=abs(v)
    for j,p in enumerate(fb,1):
        while remain%p==0:
            remain//=p
            bits ^= 1<<j
        if remain==1:
            break
    assert remain==1
    return bits


def jacobi(a,n):
    a%=n
    sign=1
    while a:
        while a%2==0:
            a//=2
            if n%8 in (3,5): sign=-sign
        if a%4==n%4==3:sign=-sign
        a,n=n%a,a
    return sign if n==1 else 0


def split(mask,rows,n):
    x=1; s=1
    for j in bit_positions(mask):
        u,v=rows[j]
        x=x*u%n
        s*=v
    assert s>0
    y=math.isqrt(s)
    assert y*y==s and (x*x-y*y)%n==0
    g=math.gcd(x-y,n)
    assert math.gcd(x+y,n)==n//g
    return 1<g<n


def audit(lines,panel):
    stream=iter(lines)
    output=[]
    for target in panel:
        n=int(target['n_hex'],16)
        tag,integer=next(stream).split()
        assert tag=='I' and int(integer,16)==n
        rows=[]; planes=[]; bases=[{},{}]; first=[None,None]
        batches=0; candidates=0; nullities=[0,0]
        known=set(); solve_sizes=[]; native_first=0; all_j=0; total_singletons=0
        previous=(0,0,0); lower_bound=(0,0,0); exact=(0,0,0)
        chunks=[]; accepted=[]
        physical_bases=[]
        while True:
            parts=next(stream).split()
            if parts[0]=='H':
                chunks.append(tuple(map(int,parts[1:])))
                continue
            if parts[0]=='A':
                accepted.append((int(parts[1]),int(parts[2],16),int(parts[3],16)))
                continue
            if parts[0]=='E':
                totalfills,totalbytes=map(int,parts[1:])
                break
            if parts[0]=='M':
                _,mod,nr,nc=parts
                assert int(mod,16)==n
                native=[]
                for _ in range(int(nr)):
                    label,u,bs=next(stream).split()
                    val=int(bs[::-1],2)
                    assert label=='V' and len(bs)==int(nc) and (int(u,16),val) in known
                    native.append(val)
                if not solve_sizes:
                    bb={}; counts=collections.Counter()
                    for ix,v in enumerate(native):
                        if gf_basis(v,1<<ix,bb) and not native_first:
                            native_first=ix+1
                        counts.update(bit_positions(v))
                    total_singletons=sum(v==1 for v in counts.values())
                solve_sizes.append(len(native))
                continue
            assert parts[0]=='B'
            mod=parts[1]; fills,size,count,old,new=map(int,parts[2:7])
            fb=list(map(int,parts[7:]))
            assert int(mod,16)==n and new>=old and sorted(set(fb))==fb
            # Different contexts can choose a different base. Use actual primes as global labels.
            if not physical_bases or fb!=physical_bases[-1]:
                physical_bases.append(fb)
            if not planes:
                planes={-1:0}
            for prime in fb:
                if prime not in planes: planes[prime]=len(planes)
            sign_char=jacobi(-1,n)
            chars=[jacobi(a,n) for a in fb]; assert 0 not in chars
            char=int(sign_char==-1)+sum((1<<j) for j,x in enumerate(chars,1) if x==-1)
            all_j=max(all_j,int(bool(char)))
            batches+=1;candidates+=count
            assert chunks and chunks[-1]==(count,fills,size)
            assert all(a[0]<=b[0] and a[1]<=b[1] and a[2]<=b[2] for a,b in zip(chunks,chunks[1:]))
            assert all(a[0]<b[0] for a,b in zip(accepted,accepted[1:]))
            positions=iter(accepted)
            for _ in range(old,new):
                r,raw_u,raw_v,raw_red=next(stream).split()
                u,v,red=map(lambda x:int(x,16),(raw_u,raw_v,raw_red))
                k=next(k for k,w,rv in positions if w==u and rv==red)
                assert 0<=k<count
                assert r=='R' and (u*u-v)%n==0 and math.gcd(u*v,n)==1
                bits=parity(v,fb)
                known.add((u,bits))
                assert (bits&char).bit_count()%2==0
                absolute=(bits&1)+sum(1<<planes[fb[j-1]] for j in bit_positions(bits & ~1))
                idx=len(rows);rows.append((u,v))
                for b,base in enumerate(bases):
                    dep=gf_basis(absolute,1<<idx,base,low=bool(b))
                    if dep:
                        nullities[b]+=1
                    if dep and not first[b] and split(dep,rows,n):
                        first[b]=(idx+1,batches,candidates,fills,size,nullities[b])
                        lower_bound=previous
                        _,marked,bytes_used=next(h for h in chunks if h[0]>k)
                        exact=(candidates-count+k+1,marked,bytes_used)
                assert nullities[0]==nullities[1]
            previous=(candidates,fills,size)
            chunks.clear(); accepted.clear()
        assert first[0]==first[1] and (first[0] is not None)==bool(solve_sizes)
        f=first[0] or (0,0,0,0,0,0)
        output.append([target['seed'],target['id'],target['bits'],target['n_hex'],len(solve_sizes),
                       len(rows),batches,candidates,totalfills,totalbytes,*f,all_j,
                       solve_sizes[0] if solve_sizes else 0,native_first,total_singletons,*lower_bound,*exact])
    assert next(stream,None) is None
    return output


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('stock','out','gmp','flint','mpfr','manifest','table'):
        p.add_argument(k,type=Path)
    p.add_argument('--expanded',type=Path)
    a=p.parse_args()
    build(a)
    with tempfile.TemporaryDirectory() as work:
        import os
        source=a.manifest.read_text()
        run=subprocess.run([(a.out/'service').resolve()],input=source,text=True,capture_output=True,check=True,
                           cwd=work,env=dict(os.environ,TIFA_TUNING_DIR=work,OMP_NUM_THREADS='1'))
    panel=list(csv.DictReader(io.StringIO(source),delimiter='\t'))
    got=list(csv.DictReader(io.StringIO(run.stdout),delimiter='\t'))
    for r,s in zip(got,panel,strict=True):
        assert all(r[k]==v for k,v in s.items()) and r['fallback']=='0'
    (a.out/'observations.txt').write_text(run.stderr)
    result=audit(run.stderr.splitlines(),panel)
    with a.table.open('x') as f:
        w=csv.writer(f,delimiter='\t',lineterminator='\n')
        w.writerow('seed id bits n_hex solves total_rows total_batches total_candidates total_fills total_bytes first_split_row first_split_batch first_split_candidates first_split_fills first_split_bytes nullity_at_split jacobi_column_redundant first_matrix_rows first_matrix_first_dep first_matrix_singleton_columns prior_batch_candidates prior_batch_fills prior_batch_bytes earliest_candidate_count earliest_fills earliest_bytes'.split())
        w.writerows(result)


if __name__=='__main__':
    main()
