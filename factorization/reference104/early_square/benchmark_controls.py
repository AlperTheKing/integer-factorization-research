"""Check both external complete controls on disjoint generated balanced inputs outside 192 bits."""
import json
import os
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from wider_sign.study import A4,EMPTY,REF,read,sha


def main():
    exe=Path('/private/tmp/qs-early-square-runner/runner')
    refs=Path('/private/tmp/qs-widersign-moment/balanced'); strict=Path('/private/tmp/qs-mainline-moment/stock')
    fixtures=[r for r in read(HERE/'native-fixtures.tsv') if r['bits'] in ('198','206')]
    assert set(r['n_hex'] for r in fixtures).isdisjoint(r['n_hex'] for r in read(HERE/'inputs.tsv'))
    jobs=[('factory_tifa_1','retained1',refs,fixtures[0]),('factory_tifa_2','retained2',refs,fixtures[1]),
          ('upstream_msiqs_1','msiqs1',REF,fixtures[0]),('strict_stock_msiqs_2','retained2',strict,fixtures[1])]
    # Every production lane must still factor old BIDS-range public synthetic inputs.
    prior=read(HERE.parent/'two_lp/interval_inputs.tsv')
    for i,bits in enumerate((144,168,192)):
        row=next(r for r in prior if r['bits']==str(bits) and r['group']=='warm')
        for j,arm in enumerate(('stock','early4','bids','deferred')):
            cap=1+(i+j)%2
            jobs.append((f'compat_{arm}_{cap}',f'retained{cap}',Path('/private/tmp/qs-early-square')/arm,row))
    checked=[]
    for name,mode,folder,r in jobs:
        env=dict(os.environ,PAIRPROOF_REFERENCES=str(folder),A4PAIR_LIB=str(A4),OMP_NUM_THREADS='1',
                 TIFA_TUNING_DIR=str(EMPTY))
        run=subprocess.run([exe,mode],input=r['n_hex']+'\n',capture_output=True,text=True,env=env,timeout=90,check=True)
        m,n,p,q,wall,cpu,ps,qs,f,a=run.stdout.split()
        assert (m,n,p,q)==(mode,r['n_hex'],r['p_hex'],r['q_hex']) and int(p,16)*int(q,16)==int(n,16)
        assert ps==qs=='2' and int(wall)>=int(f)+int(a)>0
        checked.append(dict(control=name,bits=r['bits'],n=n,p=p,q=q,A4=[int(ps),int(qs)]))
    target=HERE/'benchmark_controls-check.json'
    target.write_text(json.dumps(dict(runner=sha(exe),A4=sha(A4),checks=checked),indent=2)+'\n')
    print(len(checked),'disjoint wide-control and lower-band compatibility factorizations passed.')

if __name__=='__main__':main()
