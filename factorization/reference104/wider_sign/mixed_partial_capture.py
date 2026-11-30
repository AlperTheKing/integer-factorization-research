"""Export all admitted unpaired candidates from the native large-cofactor branch."""
import argparse
from collections import Counter, defaultdict
import csv
from functools import lru_cache
import gzip
import json
from math import gcd, prod
import os
from pathlib import Path
import subprocess

from mixed_native_capture import HERE, compile_objects, primes, save
from build_variant import source_root
from smooth_power_build import weighted_object

FIELDS='bits n_hex sign k half positions seq kind action raw_u u_hex value a red residual base_factors residual_factors factors partner_seq'.split()
SOURCE=r'''
#define PART_RAW(kind,L) gmp_fprintf(stderr,"U %s %Zd %Zd %Zd %u\n",kind,  \
                                *candidate_x,*candidate_y,a_values->data[*candidate_a],(unsigned)(L))
'''


def once(text, old, new):
    if text.count(old)!=1: raise ValueError(('non-unique patch site',old))
    return text.replace(old,new)


def observer(args):
    native=(source_root(args.stock)/'lib/utils/src/bernsteinisms.c').read_text()
    code=weighted_object(native,False)
    pivot=code.index('uint32_t bern_21_rt_pairs_lp_siqs(')
    header,lp=code[:pivot],code[pivot:]
    prefix='uint32_t bern_21_rt_pairs_siqs('
    header=once(header,prefix,'const mpz_array_t *mixed_partial_as;\n'+prefix)
    smooth='            mpz_set(smooth_yi->data[smooth_yi->length], cand_yi->data[k]);'
    header=once(header,smooth,'            gmp_fprintf(stderr,"U full %Zd %Zd %Zd 1\\n",cand_xi->data[k],\n'
                '                        cand_yi->data[k],mixed_partial_as->data[cand_a->data[k]]);\n'+smooth)
    # Retain the large-cofactor branch exactly. The later marker only classifies duplicates.
    lp=once(lp,'            mpz_set(*smooth_y, *candidate_y);',
            '            PART_RAW("full",1);\n            mpz_set(*smooth_y, *candidate_y);')
    marker='                const uint32_t found  = find_in_lp_table(lpt, nsp_ui);'
    lp=once(lp,marker,'                PART_RAW("partial",nsp_ui);\n'+marker)
    for tag,marker in [('duplicate','                    if (0 == mpz_cmpabs(*candidate_x, found_x)) {'),
                       ('noninvertible','                    if (0 == mpz_invert(nsp_inv, nsp, n)) {')]:
        lp=once(lp,marker,marker+f'\n                        fputs("T {tag}\\n",stderr);')
    for tag,marker in [('match','                    *matching_a = *candidate_a;'),
                       ('insert','                    add_to_lp_table(lpt, nsp_ui, *candidate_x, yk);')]:
        lp=once(lp,marker,f'                    fputs("T {tag}\\n",stderr);\n'+marker)
    bern,=compile_objects(args.stock,args.work/'power',{'bernsteinisms.c':'#include <stdio.h>\n'+header+SOURCE+lp})
    plans=json.loads((args.providers/'providers-build.json').read_text())
    for sign,mode in [('positive',1),('negative',2)]:
        parent=args.admitted/sign
        if not (parent/'siqs.c').is_file():
            raise FileNotFoundError('first build the completed native row observer with mixed_native_capture.py')
        work=args.work/sign
        source=(parent/'siqs.c').read_text()
        marker='        keep_relations_with_smooth_gx(context);'
        hook='''        if (!context->power8_active) abort();
        extern const mpz_array_t *mixed_partial_as;
        mixed_partial_as=context->a_values;
        gmp_fprintf(stderr,"B %Zd %u\\n",context->kn,
                    context->factor_base->data[context->factor_base->length-1]);
'''
        obj,=compile_objects(args.stock,work,{'siqs.c':once(source,marker,hook+marker)},[f'-DSIGN_MODE={mode}'])
        cmd=plans['balanced/m1/retained.dylib']['command'].copy()
        start=next(i for i,v in enumerate(cmd) if v.endswith('/funcs.c.o'))
        cmd[start:start+4]=[str(parent/name) for name in ('funcs.c.o','siqs_poly.c.o','siqs_sieve.c.o')]+[str(obj),str(bern)]
        cmd[-1]=str(work/'retained.dylib')
        subprocess.run(cmd,check=True)


def decompose(n, trial_bound, residual_ok):
    if n==0: raise ValueError('zero row')
    x=abs(n)
    out={-1:1} if n<0 else {}
    for p in primes(trial_bound):
        if p*p>x: break
        while x%p==0:
            out[p]=out.get(p,0)+1
            x//=p
    if x>1:
        if not residual_ok and x>trial_bound: raise ValueError(('incomplete smooth part',n,x))
        out[x]=out.get(x,0)+1
    return out


@lru_cache(maxsize=16384)
def residual_factors(n):
    if not 1<=n<=15000000: raise ValueError(('outside native residual table bound',n))
    return decompose(n,3900,True)


def encode(factors):
    return ','.join(f'{p}:{e}' for p,e in sorted(factors.items()))


def load(path):
    with (gzip.open(path,'rt') if path.suffix=='.gz' else path.open()) as f:
        return list(csv.DictReader(f,delimiter='\t'))


def verify_archives(folder, archive):
    expected=defaultdict(list)
    for r in load(archive/'mixed_native_rows.tsv.gz'):
        expected[r['n_hex'],r['sign']].append((int(r['half']),int(r['positions']),int(r['u_hex'],16),int(r['value'])))
    raw=load(folder/'mixed_partial_rows.tsv.gz')
    kept,seen=defaultdict(list),defaultdict(dict)
    for r in raw:
        key=r['n_hex'],r['sign']
        n,u,v=(int(r['n_hex'],16),int(r['raw_u']),int(r['value']))
        L=int(r['residual'])
        def product(field):
            pairs=(s.split(':') for s in r[field].split(',') if s)
            return prod(int(p)**int(e) for p,e in pairs)
        if (product('factors')!=v or product('residual_factors')!=L or product('base_factors')*L!=v
                or u*u-int(r['k'])*n!=v or int(r['u_hex'],16)!=u%n):
            raise ValueError(('raw row factorization',key,r['seq']))
        start=r['action']
        if start=='insert':
            seen[key][int(r['seq'])]=(u,v,L)
        if start=='match':
            u0,v0,L0=seen[key][int(r['partner_seq'])]
            if L!=L0 or (v*v0)%(L*L): raise ValueError(('residual pairing',key,r['seq']))
            u,v=u*u0*pow(L,-1,n),v*v0//(L*L)
        if start in ('full','match'):
            kept[key].append((int(r['half']),int(r['positions']),u%n,v))
    if kept!=expected: raise ValueError('reconstruction differs from native completed rows')
    print('Exactly rebuilt',sum(map(len,kept.values())),'ordered native completed rows from raw constituents.')


def collect(args):
    labels={r['n_hex']:r for r in load(args.panel)}
    completed=defaultdict(list)
    for r in load(args.archive/'mixed_native_rows.tsv.gz'):
        completed[r['n_hex'],r['sign']].append((int(r['half']),int(r['positions']),int(r['u_hex'],16),int(r['value'])))
    export=[]
    for stream in load(args.archive/'mixed_native_streams.tsv'):
        hn,sign=stream['n_hex'],stream['sign']
        label,n=labels[hn],int(hn,16)
        env={**os.environ,'OMP_NUM_THREADS':'1','PAIRPROOF_REFERENCES':str(args.work/sign),'A4PAIR_LIB':str(args.a4),
             'TIFA_TUNING_DIR':str(args.grid)}
        run=subprocess.run([args.runner,'retained1'],input=hn+'\n',text=True,capture_output=True,env=env,check=True,timeout=5)
        if run.stdout.split()[1:4]!=[hn,label['p_hex'],label['q_hex']]: raise ValueError((hn,run.stdout))
        seq=half=positions=0
        disc=bound=None
        accepted=[]
        pending=None
        stored={}
        for line in run.stderr.splitlines():
            f=line.split()
            if f[0]=='H':
                d,chunks,index,count,full,poly,q2,a,b,c=map(int,f[1:])
                if d%n or b*b-a*c!=d or chunks!=1 or abs(index)!=1: raise ValueError(line)
                half+=1
                positions+=count
            elif f[0]=='B':
                disc,bound=map(int,f[1:])
                if disc%n or (disc>0)!=(sign=='positive'): raise ValueError(line)
            elif f[0]=='R':
                mod,disc_r,u,red,a,bound_r=map(int,f[1:])
                if not (mod==n and disc==disc_r and bound==bound_r): raise ValueError(line)
                accepted.append((half,positions,u%n,red*a))
            elif f[0]=='U':
                kind=f[1]
                u,red,a,L=map(int,f[2:])
                if pending or not half or not disc or L<1 or (kind=='partial')!=(L>1): raise ValueError(line)
                value=red*a
                if u*u-disc!=value or red%L: raise ValueError(('raw congruence',line))
                base=decompose(value//L,bound,False)
                res=residual_factors(L)
                factors=Counter(base)+Counter(res)
                seq+=1
                row=dict(bits=stream['bits'],n_hex=hn,sign=sign,k=disc//n,half=half,positions=positions,
                         seq=seq,kind=kind,action=kind,raw_u=u,u_hex=f'{u%n:x}',value=value,a=a,red=red,residual=L,
                         base_factors=encode(base),residual_factors=encode(res),factors=encode(factors),partner_seq=0)
                export.append(row)
                pending=row if kind=='partial' else None
            elif f[0]=='T':
                if not pending: raise ValueError('native action lacks raw admission')
                action=f[1]
                L,u=pending['residual'],pending['raw_u']
                pending['action']=action
                if action=='insert':
                    if L in stored: raise ValueError(('duplicate insert',L))
                    stored[L]=pending
                else:
                    prior=stored[L]
                    pending['partner_seq']=prior['seq']
                    expected=('duplicate' if abs(prior['raw_u'])==abs(u) else
                              'noninvertible' if gcd(L,n)!=1 else 'match')
                    if expected!=action: raise ValueError((action,expected,line))
                pending=None
            else:
                raise ValueError(line)
        if pending or accepted!=completed[hn,sign] or (half,positions)!=(int(stream['half']),int(stream['positions'])):
            raise ValueError(('native trace changed',hn,sign))
    save(args.out/'mixed_partial_rows.tsv.gz',FIELDS,export)
    print(len(export),'raw admissions',dict(Counter(r['action'] for r in export)))
    lp=[r for r in export if r['kind']=='partial']
    print('composite residual admissions',sum(sum(residual_factors(r['residual']).values())>1 for r in lp))
    print('non-coprime residuals',sum(gcd(r['residual'],int(r['n_hex'],16))>1 for r in lp))


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    for name,path in [('work','/private/tmp/qs-widemix-capture/partials'),('archive',HERE),('out',HERE),
        ('admitted','/private/tmp/qs-widemix-capture'),('providers','/private/tmp/qs-widersign'),
        ('stock','/private/tmp/tifa104-release052-study/stock052'),('panel',HERE.parent/'dyadic_family/signed_inputs.tsv'),
        ('runner','/private/tmp/order-geometry-engine/runner'),('a4','/private/tmp/pairproof-a4-01/liba4pair.dylib'),
        ('grid','/private/tmp/tifa104-tune-study/trained/grid')]:
        cli.add_argument('--'+name,type=Path,default=Path(path))
    cli.add_argument('--collect-only',action='store_true')
    cli.add_argument('--check-only',action='store_true',help='reconstruct the accepted rows from existing archives')
    args=cli.parse_args()
    if not args.check_only:
        if not args.collect_only: observer(args)
        collect(args)
    verify_archives(args.out,args.archive)

if __name__=='__main__':
    main()
