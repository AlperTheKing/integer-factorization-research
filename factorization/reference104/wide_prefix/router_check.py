"""Check wide Rust hybrid routing, real prefix results and both A4 decisions."""
import argparse
import csv
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from router_build import HERE, OUT, MODES, DEFAULTS, sha

BUDGET = {'pm1': 0, 'one': 1, 'full': 2**32-1, 'cado_fixed': 0, 'cado': 2**32-1}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', type=Path, default=OUT)
    ap.add_argument('--gmp', type=Path, default=Path('/opt/homebrew/opt/gmp'))
    ap.add_argument('--runner', type=Path, default=Path('/private/tmp/qs-widersign-runner/runner'))
    ap.add_argument('--a4', type=Path, default=Path('/private/tmp/pairproof-a4-01/liba4pair.dylib'))
    ap.add_argument('--evidence', type=Path, default=HERE/'router-check.json')
    args = ap.parse_args()
    actual = json.loads((args.out/'router-build.json').read_text())['defaults']
    actual = {key.removeprefix('DEFAULT_'): val for key,val in actual.items()}
    actual['A4'] = str(args.a4)
    with (HERE.parent/'mainline_moment/inputs.tsv').open() as f:
        panel = list(csv.DictReader(f,delimiter='\t'))
    row = next(r for r in panel if r['bits']=='144' and r['group']=='unconditional')
    balanced = int(row['p_hex'],16), int(row['q_hex'],16)
    # Both primes are read from independent, prior PARI-proven rows.
    # 5 deliberately exercises CADO's tiny-factor fast path.
    big = 2**160 - 2**31 - 1
    small = 5,big
    core = []
    witnessed = {mode: set() for mode in MODES}
    with tempfile.TemporaryDirectory() as tmp:
        temp = Path(tmp)
        log = temp/'trace'
        env = {**os.environ, 'PROBE_LOG': str(log), **{'ACTUAL_'+k:v for k,v in actual.items()}}
        for k in actual:
            dest = temp/(k+'.dylib')
            cmd = ['clang','-std=c11','-O2','-dynamiclib' if sys.platform=='darwin' else '-shared',
                   '-fPIC','-DTAG="'+k+'"','-DBACKEND="ACTUAL_'+k+'"','-I'+str(args.gmp/'include'),
                   '-L'+str(args.gmp/'lib'),str(HERE/'router_probe.c'),'-lgmp','-o',str(dest)]
            subprocess.run(cmd,check=True)
            env['A4PAIR_LIB' if k=='A4' else 'WIDE_HYBRID_'+k] = str(dest)

        def request(name, mode, cap, n, expect, pre, solve, outputs, expected_tags, code=None):
            p,q = outputs
            log.write_text('')
            config = {**env, 'PROBE_PRELUDE':pre, 'PROBE_SOLVE':solve, 'PROBE_P':f'{p:x}', 'PROBE_Q':f'{q:x}',
                      'PAIRPROOF_REFERENCES':str(args.out/mode)}
            run = subprocess.run([args.runner,'retained'+str(cap)],env=config,input=f'{n:x}\n',
                                 text=True,capture_output=True,timeout=30)
            details = [x.split() for x in log.read_text().splitlines()]
            trace = [[r[0],int(r[1],16),*map(int,r[2:])] for r in details]
            tags = [r[0] for r in trace]
            if expected_tags is not None:
                assert tags == expected_tags,(name,mode,tags,expected_tags,run.stderr)
            if expect:
                assert run.returncode==0,(name,mode,run.stderr)
                who,hn,hp,hq,wall,cpu,ps,qs=run.stdout.split()
                assert who=='retained'+str(cap) and [int(x,16) for x in (hn,hp,hq)]==[n,*sorted((p,q))]
                assert tags[-2:]==['A4','A4'] and [t[1] for t in trace[-2:]]==sorted((p,q))
                assert [t[-1] for t in trace[-2:]]==[int(ps),int(qs)] and {int(ps),int(qs)}<={1,2}
            else:
                assert run.returncode and not run.stdout and 'code '+str(code)+',' in run.stderr,(name,run)
            for who,value,used,budget,stage,result in trace:
                if who=='A4': continue
                assert value==n and used==cap
                if who in ('CADO','PREFIX'):
                    assert budget==BUDGET[mode] and who==('CADO' if mode.startswith('cado') else 'PREFIX')
                else:
                    assert who==('TIFA' if n.bit_length()<=168 else 'MAIN')
            return trace

        # The shared A4 compatibility entry is called by the outer runner.
        # Normalize its literal tag for local reading only.
        for mode in MODES:
            backend = 'CADO' if mode.startswith('cado') else 'PREFIX'
            for pair in (small,balanced):
                n = pair[0]*pair[1]
                for cap in (1,2):
                    trace=request('real',mode,cap,n,True,'real','real',pair,None)
                    tags=[r[0] for r in trace]
                    if mode=='none': assert tags==['TIFA','A4','A4']; phase='direct'
                    else:
                        result=trace[0][-1]
                        assert result in (0,1)
                        want=[backend]+([] if result else ['TIFA'])+['A4','A4']
                        assert tags==want and (trace[0][-2]>0)==bool(result),(mode,pair,trace)
                        phase='hit' if result else 'miss'
                    witnessed[mode].add(phase)
                    core.append(dict(test='real',mode=mode,cap=cap,n=f'{n:x}',route=tags,
                                     phase=phase,stage=trace[0][-2],a4=[x[-1] for x in trace[-2:]]))
        assert all(witnessed[k]==({'direct'} if k=='none' else {'hit','miss'}) for k in MODES),witnessed

        # Boundary moduli are built solely for isolated dispatch verification.
        q = big
        for p, want_bits in ((251,168),(257,169)):
            n = p*q
            assert n.bit_length()==want_bits
            fallback='TIFA' if want_bits==168 else 'MAIN'
            for cap in (1,2):
                for mode in MODES:
                    prefix=[] if mode=='none' else ['CADO' if mode.startswith('cado') else 'PREFIX']
                    tags=prefix+[fallback,'A4','A4']
                    request('boundary',mode,cap,n,True,'0','fixture',(q,p),tags)
                    core.append(dict(test='boundary',mode=mode,cap=cap,bits=want_bits,route=tags))

        # Actual Rust-scored fallback on a balanced full-width product, at each cap.
        row=next(r for r in panel if r['bits']=='192' and r['group']=='unconditional')
        p,q=int(row['p_hex'],16),int(row['q_hex'],16)
        for cap in (1,2):
            trace=request('rust-fallback','pm1',cap,p*q,True,'0','real',(p,q),['PREFIX','MAIN','A4','A4'])
            core.append(dict(test='real-rust-fallback',mode='pm1',cap=cap,n=f'{p*q:x}',a4=[r[-1] for r in trace[-2:]]))

        p,q=small; n=p*q
        negative=[('prefix-error',n,'-1','fixture',(p,q),['PREFIX'],0),
                  ('prefix-unexpected',n,'2','fixture',(p,q),['PREFIX'],0),
                  ('fallback-miss',n,'0','0',(p,q),['PREFIX','TIFA'],0),
                  ('fallback-error',n,'0','-1',(p,q),['PREFIX','TIFA'],0),
                  ('fallback-no-write',n,'0','1',(p,q),['PREFIX','TIFA'],-2),
                  ('wrong-product',n,'fixture','fixture',(p+2,q),['PREFIX'],-2),
                  ('unit',n,'fixture','fixture',(1,n),['PREFIX'],-2),
                  ('equal-factors',(2**83-1)**2,'fixture','fixture',(2**83-1,)*2,['PREFIX'],-2),
                  ('composite-factor',9*q,'fixture','fixture',(9,q),['PREFIX','A4','A4'],-3),
                  ('fallback-composite',9*q,'0','fixture',(9,q),['PREFIX','TIFA','A4','A4'],-3)]
        for name,number,pre,solve,pair,tags,code in negative:
            trace=request(name,'one',1,number,False,pre,solve,pair,tags,code)
            if code==-3: assert [r[-1] for r in trace[-2:]][0]==0
            core.append(dict(test=name,mode='one',route=tags,rejection=code))
    hashes={str(p):sha(p) for p in [args.runner, *map(Path,actual.values()), HERE/'router_probe.c', Path(__file__)]}
    evidence={'records':core,'count':len(core),'dependencies_sha256':hashes,
              'mount_sha256':{mode:sha(args.out/mode/'retained.dylib') for mode in MODES}}
    args.evidence.write_text(json.dumps(evidence,indent=2)+'\n')
    print(f'Passed {len(core)} case/route combinations')


if __name__=='__main__': main()
