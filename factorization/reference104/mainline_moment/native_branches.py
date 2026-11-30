"""Exercise rare parity branches using an isolated forced-multiplier debug-only build."""
import argparse
import csv
import json
import os
from pathlib import Path
import subprocess
import tempfile

HERE=Path(__file__).resolve().parent

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--debug',type=Path,default=Path('/private/tmp/qs-mainline-moment-qa'))
    ap.add_argument('--runner',type=Path,default=Path('/private/tmp/qs-widersign-runner/runner'))
    ap.add_argument('--a4',type=Path,default=Path('/private/tmp/pairproof-a4-01/liba4pair.dylib'))
    ap.add_argument('--out',type=Path,default=HERE/'native-branches.json')
    a=ap.parse_args()
    source=a.debug/'quarter/src/siqs.c'
    original=source.read_text()
    i=original.index('{',original.index('static long native_choose('))+1
    modified=original[:i]+'''
  const char *force=getenv("NATIVE_QA_FORCE_K");
  if (force) {
    long k=strtol(force,NULL,10);
    if(k!=0 && labs(k)<=7 && siqs_squarefree_small((uint32_t)labs(k))) return k;
    croak("QA: unsupported forced multiplier");
  }
'''+original[i:]
    marker='native_audit_witness(ctx,lhs,rhs);'
    assert modified.count(marker)==1
    modified=modified.replace(marker,marker+'''
      uint64_t counts[AUDIT_COUNT];
      native_audit(counts);
      fprintf(stderr,"MSIQS_CHECK %ld %u %lu %llu %llu %llu\\n",ctx->multiplier,ctx->params.poly_d,
              mpz_fdiv_ui(ctx->kn,8),(unsigned long long)counts[AUDIT_POLY],
              (unsigned long long)counts[AUDIT_ROOTS],(unsigned long long)counts[AUDIT_ENVELOPE]);
''')
    with (HERE.parent/'wider_sign/inputs.tsv').open() as f:
        row=next(r for r in csv.DictReader(f,delimiter='\t') if int(r['bits'])==132 and int(r['n_hex'],16)%8==7)
    info=json.loads((a.debug/'native-build.json').read_text())['builds']['quarter']
    records=[]
    with tempfile.TemporaryDirectory() as tmp:
        work=Path(tmp)
        path=work/'siqs.c';path.write_text(modified)
        cmd=info['command'].copy(); cmd[cmd.index(str(source))]=str(path);cmd[-1]=str(work/'retained.dylib')
        subprocess.run(cmd,check=True)
        for k in (-1,-2,-3,-5,-6,-7,1,2,3,5,6,7):
            env={**os.environ,'PAIRPROOF_REFERENCES':tmp,'A4PAIR_LIB':str(a.a4),'NATIVE_QA_FORCE_K':str(k),'OMP_NUM_THREADS':'1'}
            run=subprocess.run([a.runner,'retained1'],input=row['n_hex']+'\n',env=env,text=True,capture_output=True,timeout=60)
            if run.returncode: raise ValueError((k,run.stderr))
            svc,n,p,q,wall,cpu,v,w=run.stdout.split()
            assert [n,p,q]==[row[x] for x in ('n_hex','p_hex','q_hex')] and v==w=='2'
            lines=[x.split() for x in run.stderr.splitlines() if x.startswith('MSIQS_CHECK ')]
            assert lines
            kk,d,r,poly,roots,bounds=map(int,lines[0][1:])
            assert kk==k and r==(k*int(n,16))%8 and d==(2 if r==1 else 1) and poly==bounds and roots>poly>0
            records.append(dict(k=k,d=d,dmod8=r,polynomials=poly,roots=roots,n=n,p=p,q=q,a4=[int(v),int(w)]))
    assert all({r['dmod8'] for r in records if (r['k']<0)==negative}=={1,2,3,5,6,7} for negative in (True,False))
    a.out.write_text(json.dumps(records,indent=2)+'\n')
    print('forced debug branches',len(records))

if __name__=='__main__': main()
