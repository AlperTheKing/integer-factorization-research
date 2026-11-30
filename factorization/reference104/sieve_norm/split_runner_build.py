"""Add nested factor and A4 wall times to the pinned full-width Rust reference driver."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
SOURCE=HERE.parent/'wider_sign'
sys.path.insert(0,str(SOURCE))
from runner_build import A4, FIXTURE, REF


def sha(p): return sha256(Path(p).read_bytes()).hexdigest()


def one(s,old,new):
    if s.count(old)!=1: raise ValueError(('unexpected pinned source',old))
    return s.replace(old,new)


def build(a):
    a.out.mkdir(parents=True,exist_ok=True)
    manifest=json.loads((a.base/'runner-build.json').read_text())
    for p in (SOURCE/'verify.c',SOURCE/'runner.rs',SOURCE/'reference_pari.c',a.base/'runner',A4):
        assert sha(p)==manifest['sha256'][str(p)]
    c=(SOURCE/'verify.c').read_text()
    c=one(c,'#define _POSIX_C_SOURCE 200809L', '#if defined(__APPLE__)\n#define _DARWIN_C_SOURCE 1\n#endif\n#define _POSIX_C_SOURCE 200809L')
    start='int wide_solve(const char *hex, char *phex, char *qhex, int *pv, int *qv) {'
    c=one(c,start,'''static uint64_t split_wall_ns(void) {
#if defined(__APPLE__)
    return clock_gettime_nsec_np(CLOCK_UPTIME_RAW);
#else
    struct timespec ts;
    if (clock_gettime(CLOCK_MONOTONIC, &ts)) abort();
    return UINT64_C(1000000000)*(uint64_t)ts.tv_sec + (uint64_t)ts.tv_nsec;
#endif
}

int wide_solve(const char *hex, char *phex, char *qhex, int *pv, int *qv,
               uint64_t *factor_ns, uint64_t *a4_ns) {
    *factor_ns = 0;
    *a4_ns = 0;
''')
    c=one(c,'    int found;','    int found;\n    uint64_t started=split_wall_ns();')
    c=one(c,'    status = 0;\n    if (found != 1)',
          '    *factor_ns = split_wall_ns()-started;\n    status = 0;\n    if (found != 1)')
    c=one(c,'    *pv = decide(p);\n    *qv = decide(q);',
          '    started=split_wall_ns();\n    *pv = decide(p);\n    *qv = decide(q);\n    *a4_ns = split_wall_ns()-started;')
    rust=(SOURCE/'runner.rs').read_text()
    rust=one(rust,'pv: *mut i32, qv: *mut i32) -> i32;','pv: *mut i32, qv: *mut i32, factor_ns: *mut u64, a4_ns: *mut u64) -> i32;')
    rust=one(rust,'cpu_ns p_status q_status\\nModes:', 'cpu_ns p_status q_status factor_ns a4_ns\\nModes:')
    rust=one(rust,'        let result = unsafe { wide_solve(', '        let (mut factor_ns, mut a4_ns) = (0u64, 0u64);\n        let result = unsafe { wide_solve(')
    rust=one(rust,'&mut pv, &mut qv) };','&mut pv, &mut qv, &mut factor_ns, &mut a4_ns) };')
    rust=one(rust,'{pv}\\t{qv}").map_err','{pv}\\t{qv}\\t{factor_ns}\\t{a4_ns}").map_err')
    (a.out/'verify.c').write_text(c);(a.out/'runner.rs').write_text(rust)
    cmds=[]
    for cmd in manifest['commands']:
        local=[v.replace(str(a.base)+'/',str(a.out)+'/').replace(str(SOURCE/'verify.c'),str(a.out/'verify.c'))
               .replace(str(SOURCE/'runner.rs'),str(a.out/'runner.rs')) for v in cmd]
        subprocess.run(local,check=True);cmds.append(local)
    info={'sha256':{str(p):sha(p) for p in (a.out/'runner',a.out/'verify.c',a.out/'runner.rs',a.base/'runner',
          SOURCE/'verify.c',SOURCE/'runner.rs',SOURCE/'reference_pari.c',Path(__file__),A4)},'commands':cmds}
    (a.out/'split-build.json').write_text(json.dumps(info,indent=2)+'\n')
    return a.out/'runner'


def check(a,exe):
    actual={**os.environ,'PAIRPROOF_REFERENCES':str(REF),'A4PAIR_LIB':str(A4),'OMP_NUM_THREADS':'1'}
    q=2**160-2**31-1; records=[]
    def request(label,mode,env,p,qq,expected):
        n=p*qq
        run=subprocess.run([exe,mode],input=f'{n:x}\n',env=env,capture_output=True,text=True,timeout=60)
        if expected:
            assert run.returncode==0,(label,run.stderr)
            mode_out,hn,hp,hq,wall,cpu,ps,qs,factor,a4=run.stdout.split()
            assert mode_out==mode and [int(t,16) for t in (hn,hp,hq)]==[n,*sorted((p,qq))]
            wall,cpu,factor,a4=map(int,(wall,cpu,factor,a4))
            assert int(hp,16)*int(hq,16)==n and {ps,qs}<={'1','2'}
            assert wall>=factor+a4 and min(wall,cpu,factor,a4)>0,(label,run.stdout)
            return dict(label=label,mode=mode,A4=[int(ps),int(qs)],nested_ok=True,factor_ns=factor,a4_ns=a4)
        assert run.returncode and not run.stdout,(label,run)
        return dict(label=label,mode=mode,failed=True,reason=run.stderr.strip())
    for mode in ('stock1','stock2','retained1','retained2','msiqs1','msiqs2','flint1','flint2','qsieve1','qsieve2','parifactor1'):
        records.append(request('native',mode,actual,61,q,True))
    fixture=one(FIXTURE,'#include <dlfcn.h>','#define _POSIX_C_SOURCE 200809L\n#include <time.h>\n#include <dlfcn.h>')
    fixture=one(fixture,'    const char *how = getenv("INJECT");','''    const char *how = getenv("INJECT");
    if (!strcmp(how,"delay_provider")) { struct timespec span={0,8000000}; nanosleep(&span,0); }''')
    fixture=one(fixture,'    int result = real(x);','''    if (!strcmp(getenv("INJECT"),"delay_a4")) { struct timespec span={0,5000000}; nanosleep(&span,0); }
    int result = real(x);''')
    with tempfile.TemporaryDirectory() as tmp:
        tmp=Path(tmp); mock=tmp/'retained.dylib';log=tmp/'calls';src=tmp/'probe.c';src.write_text(fixture)
        subprocess.run(['clang','-std=c11','-dynamiclib',str(src),'-I'+str(a.gmp/'include'),'-L'+str(a.gmp/'lib'),'-lgmp','-o',str(mock)],check=True)
        for name,p,r,accepted,calls in (('reversed',61,q,True,2),('delay_provider',61,q,True,2),('delay_a4',61,q,True,2),
            ('composite_p',9,q,False,2),('composite_q',61,3*q,False,2),('equal',2**83-1,2**83-1,False,0),
            ('wrong_product',61,q,False,0),('error',61,q,False,0),('a4_error',61,q,False,2)):
            log.write_text('')
            env={**actual,'PAIRPROOF_REFERENCES':str(tmp),'A4PAIR_LIB':str(mock),'REAL_A4_LIB':str(A4),
                 'EXPECTED_API':'1','DIVISOR':str(p),'INJECT':name,'CALL_LOG':str(log)}
            entry=request(name,'retained1',env,p,r,accepted)
            invoked=[(int(z,16),int(s)) for z,s in (line.split() for line in log.read_text().splitlines())]
            assert len(invoked)==calls and (not calls or [v[0] for v in invoked]==[p,r]),(name,invoked)
            if name=='composite_p': assert invoked[0][1]==0 and invoked[1][1] in (1,2)
            if name=='composite_q': assert invoked[0][1] in (1,2) and invoked[1][1]==0
            if name=='a4_error': assert [v[1] for v in invoked]==[-1,-1]
            if name=='delay_provider': assert entry['factor_ns']>=8000000
            if name=='delay_a4': assert entry['a4_ns']>=10000000
            entry['calls']=invoked;records.append(entry)
    if sys.platform=='darwin':
        assert any(r.get('factor_ns',0)%1000 for r in records) and any(r.get('a4_ns',0)%1000 for r in records)
    (HERE/'split_runner-check.json').write_text(json.dumps({'exe_sha256':sha(exe),'A4_sha256':sha(A4),'checks':records},indent=2)+'\n')
    print('Verified',len(records),'split-clock/endpoint cases')


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--base',type=Path,default=Path('/private/tmp/qs-widersign-runner'))
    ap.add_argument('--out',type=Path,default=Path('/private/tmp/qs-norm-runner'))
    ap.add_argument('--gmp',type=Path,default=Path('/opt/homebrew/opt/gmp'))
    ap.add_argument('--check',action='store_true')
    a=ap.parse_args();exe=build(a)
    if a.check: check(a,exe)
    print(exe,sha(exe))

if __name__=='__main__': main()
