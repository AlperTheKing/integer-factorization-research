"""Capture every actually evaluated residual and native raw relation up through a verified split."""
import argparse
from collections import Counter
import csv
import gzip
import hashlib
import json
from math import gcd,isqrt,prod
import os
from pathlib import Path
import shutil
import subprocess
import sys
from capture_build import HERE, OUT, sha

WIDTHS=(144,156,168,180,192)
SEEDS=(1303019,1303121)
ROWS='arm bits seed index n_hex seq poly x pos A_hex DA_hex B_hex y_hex rest_hex fb_max L R outcome accepted native_kept lp1 lp2 factors'.split()
POLYS='bits seed index n_hex poly b_index sieve_length cumulative_positions A_hex DA_hex B_hex'.split()
META='arm bits seed index n_hex p_hex q_hex p_status q_status signed_k fb_max L R fb_size poly_count charged_positions eval_rows smooth single double duplicate rejected unresolved zero'.split()
FULL_FB='bits seed index n_hex signed_k fb'.split()


def primes(maximum):
    tab=bytearray(b'\x01')*(maximum+1);tab[:2]=b'\x00\x00'
    for k in range(2,isqrt(maximum)+1):
        if tab[k]:tab[k*k::k]=b'\x00'*((maximum-k*k)//k+1)
    return tab


def open_gz(path):
    return gzip.GzipFile(filename=str(path),mode='wb',compresslevel=5,mtime=0)


def line(stream,values):
    stream.write(('\t'.join(map(str,values))+'\n').encode())


def capture(r,runner,out):
    n=r['n_hex'];dest=out/(n+'.trace');verdict=out/(n+'.verdict')
    if not (verdict.is_file() and dest.is_file()):
        env={**os.environ,'PAIRPROOF_REFERENCES':str(out),'TWO_LP_CAPTURE_FILE':str(dest),'OMP_NUM_THREADS':'1'}
        p=subprocess.run([runner,'retained1'],input=n+'\n',env=env,timeout=150,capture_output=True,text=True)
        if p.returncode: raise RuntimeError((r,p.stderr))
        a=p.stdout.split();assert len(a)==8
        verdict.write_text('\t'.join(a[:4]+a[6:])+'\n')
    mode,nh,p,q,ps,qs=verdict.read_text().split()
    assert [mode,nh,p,q]==['retained1',n,r['p_hex'],r['q_hex']] and {ps,qs}<={'1','2'} and int(p,16)*int(q,16)==int(n,16)
    return dest,ps,qs


def normalize(r,path,ps,qs,out):
    n=int(r['n_hex'],16);w=int(r['bits']);prefix=[r[k] for k in ('bits','seed','index','n_hex')]
    rows=out/(r['n_hex']+'.rows.gz');polys=out/(r['n_hex']+'.polys.gz')
    counts=Counter();seq=poly=0;pending=None;finished=False
    with path.open() as raw,open_gz(rows) as results,open_gz(polys) as families:
        a=next(raw).split();assert a[0]=='F' and int(a[1],16)==n
        k,P,L,R,maxlp,length=map(int,a[2:8]);fb=tuple(map(int,a[8:]));assert len(set(fb))==len(fb) and max(fb)==P
        assert maxlp==2 and R==P*L and gcd(k,n)==1 and n.bit_length()==w
        outside=primes(L);assert all(outside[p] for p in fb)
        prime_product=prod(fb);fbset=set(fb);kn=k*n;half=length//2
        assert fb[0]==2 and all(x<y for x,y in zip(fb,fb[1:]))
        def flush(kept):
            nonlocal pending
            accepted=pending[18]
            assert bool(accepted) or not kept
            if accepted:
                a,b=pending[20:22]
                if not kept:counts['duplicate']+=1
                elif b==1:counts['smooth']+=1
                elif a==1:counts['single']+=1
                else:counts['double']+=1
            pending[19]=kept;line(results,pending);pending=None
        for rawline in raw:
            a=rawline.split();kind=a[0]
            if pending is not None and kind!='K':
                if pending[18]:raise ValueError(('missing native dedup decision',r['n_hex'],seq))
                flush(0)
            if kind=='P':
                poly+=1;assert int(a[1])==poly
                _,_,bi,ah,dh,bh=a;A,D,B=int(ah,16),int(dh,16),int(bh,16)
                assert D in (A,2*A) and (B*B-kn)%D==0
                line(families,[*prefix,poly,bi,length,poly*length,ah,dh,bh]);previous=None
            elif kind=='R':
                seq+=1;assert int(a[1])==seq
                x=int(a[2]);y=int(a[3],16);res=int(a[4],16);status,pa,pb=map(int,a[5:8]);parts=a[8:]
                assert -half<=x<half and y==D*x+B and (previous is None or x>previous)
                previous=x
                decomp=res;last=-2
                for term in parts:
                    base_s,exp_s=term.split('^');base,e=int(base_s),int(exp_s)
                    assert base>last and (base==-1 or base in fbset) and e>0
                    last=base;decomp*=base**e
                assert decomp==y*y-kn,(prefix,seq,parts)
                accepted=int(status==1)
                if accepted:
                    assert 1<=pa<=pb<=L and pa*pb==res and all(z==1 or (z>P and outside[z]) for z in (pa,pb))
                    assert res<=R
                else:
                    assert pa==pb==0 and status in (-1,0,2)
                    if not res: assert status==-1 and not parts
                    else: assert gcd(res,prime_product)==1
                    counts[{-1:'zero',0:'rejected',2:'unresolved'}[status]]+=1
                pending=['two',*prefix,seq,poly,x,x+half,ah,dh,bh,a[3],a[4],P,L,R,status,accepted,None,pa,pb,','.join(parts)]
            elif kind=='K':
                assert pending is not None and pending[18] and int(a[1])==seq and a[2] in ('0','1')
                flush(int(a[2]))
            elif kind=='Z':
                assert not finished;finished=True
                assert list(map(int,a[1:]))==[poly,seq,counts['smooth'],counts['single'],counts['double']],(a,counts)
            else:raise ValueError(a)
        assert finished and pending is None and sum(counts.values())==seq and seq and poly
    meta=['two',*prefix,r['p_hex'],r['q_hex'],ps,qs,k,P,L,R,len(fb),poly,poly*length,seq,
          *(counts[t] for t in ('smooth','single','double','duplicate','rejected','unresolved','zero'))]
    return meta,[*prefix,k,','.join(map(str,fb))],rows,polys


def assemble(target,header,streams):
    # Multiple consecutive gzip members are a valid stream; avoid recompression.
    temporary=target.with_suffix('.partial')
    with open_gz(temporary) as h:line(h,header)
    with temporary.open('ab') as dest:
        for part in streams:
            with part.open('rb') as src:shutil.copyfileobj(src,dest)
    temporary.replace(target)


def write_table(path,header,rows):
    with path.open('w') as f:
        w=csv.writer(f,delimiter='\t',lineterminator='\n');w.writerow(header);w.writerows(rows)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--indices',type=int,choices=(1,2),default=1,help='first one or two index values of each seed')
    ap.add_argument('--runner',type=Path,default=Path('/private/tmp/qs-widersign-runner/runner'))
    ap.add_argument('--out',type=Path,default=OUT)
    ap.add_argument('--dest',type=Path,default=HERE)
    args=ap.parse_args();args.dest.mkdir(parents=True,exist_ok=True)
    panel=HERE.parent/'sieve_norm/inputs.tsv'
    with panel.open() as f: allrows=list(csv.DictReader(f,delimiter='\t'))
    chosen=sorted([r for r in allrows if r['group']=='balanced' and int(r['index'])<args.indices],key=lambda r:(int(r['bits']),int(r['index']),int(r['seed'])))
    assert len(chosen)==len({r['n_hex'] for r in chosen})==10*args.indices
    assert {int(r['seed']) for r in chosen}==set(SEEDS) and {int(r['bits']) for r in chosen}==set(WIDTHS)
    metas=[];fbs=[];rows=[];polys=[]
    build=json.loads((args.out/'capture-build.json').read_text());assert all(sha(p)==h for p,h in build['files'].items())
    for r in chosen:
        trace,ps,qs=capture(r,args.runner,args.out)
        meta,base,raw,fam=normalize(r,trace,ps,qs,args.out)
        metas.append(meta);fbs.append(base);rows.append(raw);polys.append(fam)
        print('Captured',r['bits'],r['seed'],r['index'],meta[16],'evaluations',flush=True)
    write_table(args.dest/'capture_streams.tsv',META,metas);write_table(args.dest/'capture_bases.tsv',FULL_FB,fbs)
    assemble(args.dest/'capture_rows.tsv.gz',ROWS,rows);assemble(args.dest/'capture_polynomials.tsv.gz',POLYS,polys)
    paths=[args.dest/n for n in ('capture_rows.tsv.gz','capture_polynomials.tsv.gz','capture_bases.tsv','capture_streams.tsv')]
    cfg={'build':build,'runner':sha(args.runner),'source_panel':sha(panel),'capture':sha(Path(__file__)),
         'proof_checks':'y=DA*x+B, y²−kN=(signed FB product)·rest, resolved labels prime by exhaustive sieve, all rejected positive residues coprime to complete native FB, both retrieved factors match and pass A4',
         'archives':{p.name:sha(p) for p in paths},'streams':len(rows),'evaluations':sum(r[16] for r in metas)}
    (args.dest/'capture-check.json').write_text(json.dumps(cfg,indent=2)+'\n')

if __name__=='__main__':main()
