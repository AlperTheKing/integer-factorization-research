"""Widen only the validated range and output capacity of the nested-clock Rust/GMP driver."""
import argparse
import ctypes
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'wider_sign'))
from runner_build import A4, FIXTURE

BASE = Path('/private/tmp/qs-norm-runner')
OUT = Path('/private/tmp/qs-early-square-runner')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def change(source, old, new, expected=1):
    assert source.count(old) == expected, old
    return source.replace(old,new)


def build(base, out):
    out.mkdir(exist_ok=True, parents=True)
    manifest = json.loads((base/'split-build.json').read_text())
    pins = {'runner':'5040a67f467eb705f380b973e619c5c27c76ac509b35a9dae8cd31488c58193a',
            'runner.rs':'8fad3deb4eb0730866997eae4a68c4542e3654b1b2383708569bf96c80a78a92',
            'verify.c':'ee567a06d86736612a110823d6943e73057fda09137666ec556cea1c8ef8f5a7'}
    for filename, expected in pins.items():
        assert sha(base/filename) == expected, filename
    c = change((base/'verify.c').read_text(), 'bits < 132 || bits > 192', 'bits < 132 || bits > 256')
    rust = change((base/'runner.rs').read_text(), '132..192-bit', '132..256-bit', 2)
    rust = change(rust, '33..=48', '33..=64')
    rust = change(rust, 'let (mut p, mut q) = ([0; 49], [0; 49]);', '''// Each accepted proper factor is smaller than n; GMP appends a terminal NUL.
        let (mut p, mut q) = ([0; 65], [0; 65]);''')
    (out/'verify.c').write_text(c)
    (out/'runner.rs').write_text(rust)
    commands = []
    for cmd in manifest['commands']:
        # The original sources are archived, while the derived scratch may move.
        local = [arg.replace(str(BASE)+'/',str(out)+'/') for arg in cmd]
        subprocess.run(local, check=True)
        commands.append(local)
    result = dict(input_sha256=pins,commands=commands,runner=sha(out/'runner'),
                  derived_c=sha(out/'verify.c'),derived_rust=sha(out/'runner.rs'),
                  A4=sha(A4),max_bits=256,hex_output_capacity=65)
    (HERE/'benchmark_runner-build.json').write_text(json.dumps(result,indent=2)+'\n')
    return out/'runner'


def check(exe):
    sys.path.insert(0,str(HERE.parent/'cofactor_strategy'))
    from study_setup import Cert,PARI
    q = 2**254 + 1
    cert = Cert(PARI)
    try:
        while not cert.prime(q): q += 2
    finally:
        cert.close()
    assert q.bit_length() == 255 and (3*q).bit_length() == 256
    with tempfile.TemporaryDirectory() as temp:
        d=Path(temp)
        c=d/'inject.c'; stub=d/'retained.dylib'; log=d/'calls'
        c.write_text(FIXTURE)
        subprocess.run(['clang','-std=c11','-dynamiclib',str(c),'-I/opt/homebrew/opt/gmp/include',
                        '-L/opt/homebrew/opt/gmp/lib','-lgmp','-o',str(stub)],check=True)
        runs=[]
        for label,n,divisor,decision,count,cap in [('largest',3*q,3,True,2,1),('reversed',3*q,3,True,2,2),
            ('wrong_product',3*q,3,False,0,1),('composite_q',9*(2**232-1),9,False,2,1),
            ('a4_error',3*q,3,False,2,1),('over_max',7*q,7,False,0,1),('under_min',3*97,3,False,0,1),
            ('same',(2**103-1)**2,2**103-1,False,0,1),('even',6*q,3,False,0,1)]:
            env=dict(os.environ,PAIRPROOF_REFERENCES=str(d),A4PAIR_LIB=str(stub),REAL_A4_LIB=str(A4),
                     EXPECTED_API=str(cap),DIVISOR=str(divisor),INJECT=label,CALL_LOG=str(log))
            log.write_text('')
            run=subprocess.run([exe,'retained'+str(cap)],input=f'{n:x}\n',capture_output=True,text=True,env=env,timeout=5)
            assert (run.returncode==0) == decision, (label,run)
            calls=[(int(x,16),int(s)) for x,s in (line.split() for line in log.read_text().splitlines())]
            assert len(calls)==count and (not calls or [a for a,_ in calls]==sorted((divisor,n//divisor))), (label,calls)
            if decision:
                mode,hn,hp,hq,wall,cpu,pv,qv,factor,a4=run.stdout.split()
                assert (mode,int(hn,16),int(hp,16),int(hq,16))==('retained'+str(cap),n,3,q)
                assert int(wall)>=int(factor)+int(a4)>0 and int(cpu)>0 and len(hq)==64 and pv in ('1','2') and qv=='2'
            else:
                assert not run.stdout
                if label=='composite_q': assert calls[0][1]==calls[1][1]==0
            runs.append(dict(name=label,input_width=n.bit_length(),accepted=decision,actual_A4=calls))
    (HERE/'benchmark_runner-check.json').write_text(json.dumps(dict(executable=sha(exe),A4=sha(A4),
                long_prime=hex(q),pari=sha(PARI),runs=runs),indent=2)+'\n')
    print('Validated',len(runs),'boundary/acceptance fixtures; 256-bit input and both actual A4 calls.')


if __name__ == '__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--base',type=Path,default=BASE)
    ap.add_argument('--out',type=Path,default=OUT)
    ap.add_argument('--check',action='store_true')
    args=ap.parse_args(); runner=build(args.base,args.out)
    if args.check: check(runner)
    print(runner,sha(runner))
