"""Compare all original full-row tape bytes (y, exponents, IDs) independently across three builds."""
import csv
import gzip
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from oracle_build import HERE,OUT,sha

RUN=Path('/private/tmp/qs-early-square-runner/runner')
A4=Path('/private/tmp/pairproof-a4-01/liba4pair.dylib')


def read(path):
    with path.open() as f:return list(csv.DictReader(f,delimiter='\t'))


def parse(data):
    pos=0; count=0; total=0
    def integer(width,order,signed=False):
        nonlocal pos
        assert len(data)>=pos+width
        n=int.from_bytes(data[pos:pos+width],order,signed=signed);pos+=width
        return n
    while pos<len(data):
        assert integer(4,sys.byteorder)==count
        size=integer(4,'big',True)
        assert 0 <= abs(size) <= 128
        y=integer(abs(size),'big')
        assert y>0
        nf=integer(4,sys.byteorder)
        assert 0 < nf <= 2048
        last=-1
        for _ in range(nf):
            row,e=integer(4,sys.byteorder),integer(4,sys.byteorder)
            assert last<row and e>0
            last=row
        count+=1;total+=nf
    assert pos==len(data)
    return count,total


def main():
    samples=read(HERE/'native-fixtures.tsv')
    support=json.load(gzip.open(HERE/'deferred_supports.json.gz','rt'))
    assert not {r['n_hex'] for r in samples}.intersection(r['n_hex'] for r in read(HERE/'inputs.tsv'))
    recorded=[]
    with tempfile.TemporaryDirectory() as td:
        work=Path(td)
        for row in samples:
            n=row['n_hex'];deps=support[n];target=deps[-1][-1]
            first=None; classes={}
            for arm in ('bids-trace','deferred-trace','oracle-trace'):
                tape=work/(arm+'.rows')
                env=dict(os.environ,PAIRPROOF_REFERENCES=str(OUT/arm),A4PAIR_LIB=str(A4),
                         OMP_NUM_THREADS='1',ORACLE_ROW_TRACE=str(tape))
                proc=subprocess.run([RUN,'retained1'], input=n+'\n', text=True, env=env, capture_output=True,timeout=60)
                if proc.returncode:raise RuntimeError((arm,proc.returncode,proc.stderr))
                m,hn,p,q,wall,cpu,ps,qs,f,a=proc.stdout.split()
                assert [hn,p,q]==[row[k] for k in ('n_hex','p_hex','q_hex')] and int(p,16)*int(q,16)==int(n,16)
                assert m=='retained1' and ps==qs=='2' and int(wall)>=int(f)+int(a)>0
                matches=[(int(i),int(cl),int(sz)) for _,i,cl,sz in re.findall(r'^(BIDS|ORACLE)_CLASS (\d+) (\d+) (\d+)$',proc.stderr,re.M)]
                wanted=([(target,2,len(deps[-1]))] if arm=='oracle-trace' else
                        [(d[-1],1 if j+1<len(deps) else 2,len(d)) for j,d in enumerate(deps)])
                assert matches==wanted,(matches,wanted)
                classes[arm]=matches
                contents=tape.read_bytes()
                if first is None:
                    first=contents;rows,entries=parse(contents);assert rows==target+1
                else:
                    assert contents==first,(arm,n,'different relation bytes')
            info=dict(bits=int(row['bits']),n_hex=n,full_rows=rows,factor_entries=entries,
                      bytes=len(first),sha256=sha(tape),productive_id=target,
                      support_size=len(deps[-1]),omitted_trivial=len(deps)-1,classifications=classes,
                      actual_A4_calls=6)
            recorded.append(info)
    # Unsupported requests must return no pair, including valid listed N at two workers.
    valid=read(HERE/'inputs.tsv')[0]['n_hex'];bad=[]
    for mode,n in [('retained1',valid),('retained2',samples[0]['n_hex'])]:
        env=dict(os.environ,PAIRPROOF_REFERENCES=str(OUT/'oracle'),A4PAIR_LIB=str(A4))
        x=subprocess.run([RUN,mode],input=n+'\n',text=True,capture_output=True,env=env,timeout=2)
        assert x.returncode!=0 and not x.stdout and 'A4 -1/-1' in x.stderr
        bad.append(dict(mode=mode,n_hex=n,refused=True))
    record=dict(actual_A4_checks=6*len(samples),cases=recorded,rejected=bad,checker=sha(Path(__file__)),
                runner=sha(RUN),A4=sha(A4),build=sha(HERE/'oracle-build.json'))
    (HERE/'oracle_check.json').write_text(json.dumps(record,indent=2)+'\n')
    print(sum(r['full_rows'] for r in recorded),'full rows identical across three signed tapes;',
          sum(r['omitted_trivial'] for r in recorded),'earlier dependencies confirmed trivial.')

if __name__=='__main__':main()
