"""Record three score cuts on the same early physical halves of the joint SIQS package."""
import argparse
from collections import Counter
import csv
import gzip
import io
import math
import os
from pathlib import Path
import subprocess

from bench import FIELDS, sha, write_table
from build_variant import compile_objects, link
from ext_study import payload
from joint_holdout import ARCHIVED_PANEL, GRID_SHA
from tail_build import one

HERE = Path(__file__).resolve().parent
CUTS = {'stock':0, 'low4':4, 'low8':8}


def build(a):
    for name,digest in {
        'siqs.c':'b2271596756ae45ce56f2129d497eaaa89bc27cd60b7eb8691c5bcc1fe7d776e',
        'siqs_sieve.c':'3b45eff45681546d5584cb51f4e3faff09db6411adb82ff72ac42b68f0685330',
    }.items():
        if sha(a.package/name)!=digest:
            raise ValueError(f'unexpected packaged source {name}')
    siqs = (a.package/'siqs.c').read_text()
    sieve = (a.package/'siqs_sieve.c').read_text()
    anchor = '    set_siqs_sieve_threshold(context->sieve, params->threshold);'
    siqs = one(siqs,anchor,anchor+'''
    extern void cw_start(mpz_srcptr, unsigned, unsigned, const uint32_t *, unsigned);
    cw_start(context->n,context->multiplier,params->use_large_primes,
             context->factor_base->data,context->factor_base->length);''')
    anchor = 'siqs_sieve_t* alloc_siqs_sieve(mpz_t n,'
    sieve = one(sieve,anchor,'#include "cofactor_window.c"\n'+anchor)
    anchor = '    ecode = fill_sieve_chunk(sieve);'
    sieve = one(sieve,anchor,anchor+'\n    if (ecode == SUCCESS) cw_filled(sieve);')
    objs = compile_objects(a.stock,a.out/'obj',{'siqs.c':siqs,'siqs_sieve.c':sieve},
                           ['-I',str(HERE)])
    link(a.stock,a.out/'capture',a.ext/'driver.c',objs,a.flint,a.gmp,a.mpfr,
         archive=a.package/'libtifa-fast.a')


def run(a, rows, caps=None):
    dumped = []
    for width in (80,120):
        group = [r for r in rows if int(r['bits'])==width]
        env = dict(os.environ,OMP_NUM_THREADS='1',
                   TIFA_TUNING_DIR=str(a.grid.resolve().parent if width==80 else a.out.resolve()))
        env.pop('COFACTOR_WINDOW_LIMITS',None)
        if caps is not None:
            env['COFACTOR_WINDOW_LIMITS'] = ','.join(str(caps[r['n_hex']]) for r in group)
        result = subprocess.run([(a.out/'capture').resolve()],env=env,input=payload(group),
                                capture_output=True,text=True,check=True)
        answers = list(csv.DictReader(io.StringIO(result.stdout),delimiter='\t'))
        for r,x in zip(group,answers,strict=True):
            if any(r[k]!=x[k] for k in FIELDS) or x['fallback']!='0':
                raise ValueError('factorization failed')
        context_order = [line.split()[1] for line in result.stderr.splitlines() if line.startswith('C ')]
        if context_order != [r['n_hex'] for r in group]:
            raise ValueError('expected one SIQS context per selected input')
        dumped.extend(result.stderr.splitlines())
    return dumped


def export(out, lines, totals, caps, by_n):
    streams = {name:[] for name in CUTS}
    counts,halves = [],[]
    previous = None
    mappings = gzip.open(out/'candidates.tsv.gz','xt')
    writer = csv.writer(mappings,delimiter='\t',lineterminator='\n')
    writer.writerow('n_hex fill index x original_threshold physical_byte credited_sum stock low4 low8 u_hex q_hex a_hex'.split())
    for line in lines:
        tag,*vals = line.split()
        if tag=='C':
            if previous is not None:
                counts.append([previous,*case_summary])
            n,k,lp,*base = vals
            previous = n
            number,km = int(n,16),int(k)
            case_summary = [totals[n],caps[n],by_n[n]['bits'],0,0,0,0]
            for stream in streams.values(): stream.append(line)
        elif tag=='H':
            idx,sign,width,threshold,q2 = map(int,vals[:5])
            a,b,c = [int(v,16) for v in vals[5:]]
            if b*b-a*c != km*number:
                raise ValueError('invalid polynomial discriminant')
            matches = {name:[] for name in CUTS}
        elif tag=='W':
            pos,x,byte,score = map(int,vals)
            if idx>caps[n] or pos>=width or x!=(pos if sign==1 else -1-pos):
                raise ValueError('out of captured bounds')
            y = x*(2 if q2 else 1)
            u,q = a*y+b,(a*y+2*b)*y+c
            if u*u-a*q!=km*number or not q or math.gcd(u,number)!=1:
                raise ValueError('invalid or nonunit congruence')
            flags = [int(score>threshold-CUTS[name]) for name in CUTS]
            if byte!=(threshold-score)%256 or not flags[-1]:
                raise ValueError('invalid selected score')
            for (name,delta),flag in zip(CUTS.items(),flags,strict=True):
                if ((byte-delta)%256>=128) != bool(flag):
                    raise ValueError('survivor wraps at shifted threshold')
                if flag: matches[name].append(f'R {u:x} {q:x} {a:x}')
            writer.writerow([n,idx,pos,x,threshold,byte,score,*flags,f'{u:x}',f'{q:x}',f'{a:x}'])
        elif tag=='V':
            check,maximum,nrows = map(int,vals)
            if check!=idx or nrows!=len(matches['low8']) or idx>caps[n]:
                raise ValueError('missing or misplaced end of half')
            selected = [len(matches[name]) for name in CUTS]
            halves.append([n,idx,sign,width,threshold,q2,f'{a:x}',f'{b:x}',f'{c:x}',maximum,*selected])
            case_summary[3] += width
            for j,(name,records) in enumerate(matches.items()):
                case_summary[4+j] += len(records)
                streams[name].append(f'B {idx} {len(records)}')
                streams[name].extend(records)
        else:
            raise ValueError(tag)
    counts.append([previous,*case_summary])
    mappings.close()
    if Counter(r[0] for r in halves)!=Counter(caps):
        raise ValueError('captured half count mismatch')
    for name,stream in streams.items():
        with (out/(name+'.txt')).open('x') as f:
            f.write('\n'.join(stream)+'\n')
    write_table(out/'counts.tsv','n_hex full_halves captured_halves bits valid_bytes stock_rows low4_rows low8_rows',counts)
    write_table(out/'halves.tsv','n_hex fill sign valid_bytes original_threshold q2 a_hex b_hex c_hex max_credited_sum stock_rows low4_rows low8_rows',halves)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for field in ('stock','package','ext','grid','gmp','flint','mpfr','out'):
        p.add_argument(field,type=Path)
    a = p.parse_args()
    if a.grid.name!='siqs.tuning' or sha(a.grid)!=GRID_SHA:
        raise ValueError('official grid required')
    a.out.mkdir()
    build(a)
    with ARCHIVED_PANEL.open() as f:
        rows = [r for r in csv.DictReader(f,delimiter='\t') if int(r['bits']) in (80,120)]
    if Counter(r['bits'] for r in rows)!={'80':8,'120':8}:
        raise ValueError('expected the prespecified 16 inputs')
    first = run(a,rows)
    totals = Counter()
    for line in first:
        tag,*v = line.split()
        if tag=='C': n=v[0]
        elif tag=='H':
            totals[n]+=1
            if totals[n]!=int(v[0]): raise ValueError('fill index mismatch')
        else: raise ValueError('count pass produced unexpected data')
    caps = {n:(v+3)//4 for n,v in totals.items()}
    second = run(a,rows,caps)
    if [line for line in second if line.startswith(('C ','H '))] != first:
        raise ValueError('full polynomial/half trajectory differs between passes')
    export(a.out,second,totals,caps,{r['n_hex']:r for r in rows})


if __name__=='__main__':
    main()
