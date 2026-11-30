"""Exercise the real signed fallback, actual ordered ECM stages and fail-closed policy loader."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from learned_router_build import OUT
from router_build import HERE, sha

WIDTHS=(144,168,192)
COUNT={144:5,168:7,192:9}
TRAIN={(144,1):[],(144,2):[4,0],(168,1):[6,2,0],(168,2):[3,6],(192,1):[8,2,1],(192,2):[1,8,2]}


def tsv(policy):
    return 'bits\tworkers\tlevels\n'+''.join(f'{w}\t{c}\t'+(','.join(map(str,k)) or '-')+'\n'
                                               for (w,c),k in policy.items())


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out',type=Path,default=OUT)
    ap.add_argument('--gmp',type=Path,default=Path('/opt/homebrew/opt/gmp'))
    ap.add_argument('--a4',type=Path,default=Path('/private/tmp/pairproof-a4-01/liba4pair.dylib'))
    ap.add_argument('--runner',type=Path,default=Path('/private/tmp/qs-widersign-runner/runner'))
    ap.add_argument('--evidence',type=Path,default=HERE/'learned_router-check.json')
    a=ap.parse_args()
    defaults=json.loads((a.out/'learned_router-build.json').read_text())['defaults']
    actual={k[8:]:v for k,v in defaults.items() if k!='DEFAULT_POLICY'}
    actual['A4']=str(a.a4)
    fixtures=json.loads((HERE/'prelude-check.json').read_text())['rows']
    rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        tmp=Path(tmp)
        policy=tmp/'test.tsv'
        policy.write_text(tsv(TRAIN))
        log=tmp/'calls'
        env={**os.environ,**{'ACTUAL_'+k:v for k,v in actual.items()},'LEARNED_ROUTER_POLICY':str(policy),
             'PROBE_LOG':str(log),'PROBE_PRELUDE':'0','PROBE_SOLVE':'fixture','PROBE_P':'0','PROBE_Q':'0'}
        for key in actual:
            dest=tmp/(key+'.dylib')
            subprocess.run(['clang','-std=c11','-O2','-fPIC','-dynamiclib' if sys.platform=='darwin' else '-shared',
                            '-DTAG="'+key+'"','-DBACKEND="ACTUAL_'+key+'"','-I'+str(a.gmp/'include'),
                            '-L'+str(a.gmp/'lib'),str(HERE/'learned_router_probe.c'),'-lgmp','-o',str(dest)],check=True)
            var='A4PAIR_LIB' if key=='A4' else ('LEARNED_ROUTER_LEVELS' if key=='LEVELS' else 'WIDE_HYBRID_'+key)
            env[var]=str(dest)

        def request(name,arm,r,cap,levels,pre='0',solve='fixture',expect=1,where=None,expect_loader=False):
            p,q=sorted([int(r['p'],16),int(r['q'],16)])
            n=int(r['n'],16)
            log.write_text('')
            used={**env,'PAIRPROOF_REFERENCES':str(a.out/arm),'PROBE_PRELUDE':pre,'PROBE_SOLVE':solve,
                  'PROBE_P':f'{p:x}','PROBE_Q':f'{q:x}'}
            proc=subprocess.run([a.runner,'retained'+str(cap)],env=used,input=f'{n:x}\n',text=True,
                                capture_output=True,timeout=30)
            lines=[line.split() for line in log.read_text().splitlines()]
            trace=[s[0] for s in lines]
            result=None
            stage=None
            if expect_loader:
                assert not lines and 'ECM level policy:' in proc.stderr,(name,proc.stderr,lines)
            elif levels:
                assert lines and trace[0]=='LEVELS' and int(lines[0][1],16)==n and int(lines[0][2])==cap,(name,lines)
                count,stage,result=map(int,lines[0][3:6]); assert count==len(levels) and list(map(int,lines[0][6:]))==levels
                if where is not None: assert result==where,(name,lines)
                if result in (0,1): assert bool(result)==bool(stage)
            if expect==1:
                assert not proc.returncode,(name,proc.stderr)
                mode,nh,ph,qh,wall,cpu,pv,qv=proc.stdout.split()
                assert [int(v,16) for v in (nh,ph,qh)]==[n,p,q] and n==p*q and p!=q
                assert trace[-2:]==['A4','A4'] and [int(s[1],16) for s in lines[-2:]]==[p,q]
                assert [s[5] for s in lines[-2:]]==[pv,qv] and {pv,qv}<={'1','2'}
                fallback=[] if result==1 else ['TIFA' if n.bit_length()<=168 else 'MAIN']
                assert trace==(['LEVELS'] if levels else [])+fallback+['A4','A4']
                if fallback: assert int(lines[-3][2])==cap and int(lines[-3][1],16)==n
            else:
                assert proc.returncode and not proc.stdout and ('code '+str(expect)+',') in proc.stderr,(name,proc)
            rows.append(dict(test=name,mode=arm,bits=n.bit_length(),workers=cap,levels=levels,route=trace,
                             stage=stage,code=expect,input=r['n']))

        # Verify every frozen width/worker lookup without spending time on repeated factor searches.
        for width in WIDTHS:
            r=next(rec for rec in fixtures if rec['bits']==width and rec['stage']==0)
            for cap in (1,2):
                for arm,order in [('trained',TRAIN[width,cap]),('natural',list(range(COUNT[width])))]:
                    request('dispatch',arm,r,cap,order)
        # Real API returns an ECM hit and a real miss. The balanced miss reaches real signed TIFA.
        hit=next(r for r in fixtures if r['bits']==168 and r['stage']==4)
        miss=next(r for r in fixtures if r['bits']==144 and r['stage']==0)
        # Reversed complete training order ensures a non-natural order reaches every eligible curve.
        reversed_policy={k:list(reversed(range(COUNT[k[0]]))) for k in TRAIN}
        policy.write_text(tsv(reversed_policy))
        for arm in ('trained','natural'):
            order=lambda w: reversed_policy[w,1] if arm=='trained' else list(range(COUNT[w]))
            for cap in (1,2):
                request('real-hit',arm,hit,cap,order(168),'real','real',where=1)
                request('real-miss',arm,miss,cap,order(144),'real','real',where=0)
        policy.write_text(tsv(TRAIN))
        big=next(r for r in fixtures if r['bits']==192 and r['stage']==0)
        request('real-mainline','trained',big,1,TRAIN[192,1],'0','real',where=0)
        request('native-error','trained',big,1,TRAIN[192,1],'-1',expect=0,where=-1)
        # Use a generated in-width product with a composite constituent.
        bad={'p':'9','q':format((1<<140)+1,'x'),'n':format(9*((1<<140)+1),'x')}
        request('a4-composite','trained',bad,2,TRAIN[144,2],'fixture',expect=-3,where=1)
        assert rows[-1]['route']==['LEVELS','A4','A4']

        text=tsv(TRAIN)
        malformed={'absent':None,'missing-cell':text.rsplit('\n',2)[0]+'\n',
                   'repeated-cell':text+'144\t1\t0\n','bad-level':text.replace('144\t2\t4,0','144\t2\t5,0'),
                   'bad-cap':text.replace('168\t1\t','168\t3\t'),'bad-width':text.replace('168\t1\t','167\t1\t'),
                   'duplicate-level':text.replace('4,0','4,4'),'empty-order':text.replace('144\t1\t-','144\t1\t'),
                   'duplicate-header':text.replace('workers','bits'),
                   'unexpected-token':text.replace('4,0','stop')}
        for kind,invalid in malformed.items():
            if invalid is None: policy.unlink()
            else: policy.write_text(invalid)
            request('policy-'+kind,'trained',miss,1,[],expect=0,expect_loader=True)
        request('natural-independent','natural',miss,1,list(range(5)))
        # The policy is sampled once at mount. Changing the file after request 1 must not change request 2.
        policy.write_text(tsv(TRAIN)); log.write_text('')
        proc=subprocess.Popen([a.runner,'retained2'],env={**env,'PAIRPROOF_REFERENCES':str(a.out/'trained'),
                              'PROBE_P':miss['p'],'PROBE_Q':miss['q']},stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE,text=True)
        try:
            for invalid in (False,True):
                if invalid: policy.write_text('invalid\n')
                proc.stdin.write(miss['n']+'\n');proc.stdin.flush()
                assert proc.stdout.readline().split()[1]==miss['n']
            proc.stdin.close();assert proc.wait(timeout=5)==0
            order=[line.split()[6:] for line in log.read_text().splitlines() if line.startswith('LEVELS ')]
            assert order==[['4','0']]*2
        finally:
            if proc.poll() is None: proc.kill();proc.wait()
        rows.append(dict(test='policy-frozen-after-request',mode='trained',calls=2))
    deps={str(p):sha(p) for p in [a.a4,a.runner,*map(Path,actual.values()),HERE/'learned_router_probe.c',Path(__file__)]}
    mounts={mode:sha(a.out/mode/'retained.dylib') for mode in ('trained','natural')}
    a.evidence.write_text(json.dumps(dict(records=rows,dependencies=deps,mounts=mounts,count=len(rows)),indent=2)+'\n')
    print('Verified',len(rows),'supplemental routing cases')


if __name__=='__main__': main()
