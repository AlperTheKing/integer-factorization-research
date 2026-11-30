"""Reconstruct every evaluated polynomial norm and check identical ordered candidate traces."""
import argparse
from collections import Counter
import csv
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import tempfile
from cache_build import HERE, OUT, sha


def request(r,cap,mount,runner):
    mode='retained'+str(cap)
    with tempfile.TemporaryFile() as trace:
        proc=subprocess.run([runner,mode],input=r['n_hex']+'\n',stderr=trace,stdout=subprocess.PIPE,text=True,
                            timeout=60,env={**os.environ,'PAIRPROOF_REFERENCES':str(mount),'OMP_NUM_THREADS':'1'})
        trace.seek(0)
        if proc.returncode: raise ValueError((r,mode,mount,trace.read()[-1500:]))
        who,n,p,q,wall,cpu,ps,qs=proc.stdout.split()
        assert [who,n,p,q]==[mode,r['n_hex'],r['p_hex'],r['q_hex']] and int(p,16)*int(q,16)==int(n,16)
        assert {ps,qs}<={'1','2'}
        h=sha256();words=Counter();omitted=0;cached_omitted=0;highest=0;polys=set();count=0;maxcache=0
        for line in trace:
            a=line.split()
            if not a or a[0]!=b'NORM': continue
            assert a[1].decode()==n
            signed,small=int(a[7]),int(a[8]);words[signed]+=1;omitted+=small
            if signed:cached_omitted+=small
            highest=max(highest,max(int(x.split(b'^')[1]) for x in a[9:]))
            key=tuple(a[2:4]);polys.add(key);count+=1
            h.update(b' '.join(a[:7]+a[8:]));h.update(b'\n')
        return dict(rows=count,polynomials=len(polys),ordered_sha256=h.hexdigest(),cache_limbs=dict(words),
                    omitted_prime_hits=omitted,reused_omitted_hits=cached_omitted,max_merged_exponent=highest,
                    A4=[int(ps),int(qs)])


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out',type=Path,default=OUT)
    ap.add_argument('--runner',type=Path,default=Path('/private/tmp/qs-widersign-runner/runner'))
    a=ap.parse_args(); rows=[]
    with (HERE.parent/'mainline_moment/inputs.tsv').open() as f: panel=list(csv.DictReader(f,delimiter='\t'))
    for w in ('144','168','192'):
        for sign in (-1,1):
            s=next(r for r in panel if r['bits']==w and int(r['signed_k'])*sign>0 and r['group']!='warm')
            outcomes={name:request(s,1,a.out/name,a.runner) for name in ('qa_stock','qa_reuse','qa_fallback')}
            z=outcomes['qa_stock'];saved=outcomes['qa_reuse'];fallback=outcomes['qa_fallback']
            assert z['rows'] and z['ordered_sha256']==saved['ordered_sha256']==fallback['ordered_sha256']
            assert saved['reused_omitted_hits'] and z['rows']==saved['rows']==fallback['rows']
            assert not fallback['reused_omitted_hits'] and z['A4']==saved['A4']==fallback['A4']
            rows.append(dict(bits=int(w),k=int(s['signed_k']),n=s['n_hex'],serial=outcomes))
            if sign<0:
                # Multithreaded polynomial completion order can vary. Verify identities and A4 independently.
                rows[-1]['two_workers']={m:request(s,2,a.out/m,a.runner) for m in ('qa_stock','qa_reuse')}
            rows[-1]['release']={m:request(s,1,a.out/m,a.runner)['A4'] for m in ('stock','reuse')}
    info={'cases':rows,'mounts_sha256':json.loads((a.out/'cache-build.json').read_text())['mounts'],
          'runner':sha(a.runner),'checker':sha(Path(__file__))}
    (HERE/'cache-check.json').write_text(json.dumps(info,indent=2)+'\n')
    print('Identical serial candidate rows:',sum(r['serial']['qa_stock']['rows'] for r in rows),'; omitted-prime removals reused:',sum(r['serial']['qa_reuse']['reused_omitted_hits'] for r in rows))

if __name__=='__main__':main()
