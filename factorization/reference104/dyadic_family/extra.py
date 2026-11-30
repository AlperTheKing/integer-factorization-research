"""Compare additional complete solver variants using identical inputs and A4 decisions."""
import argparse
from pathlib import Path
import hashlib
import io
import json
import os
import random
import sys
import tempfile
from statistics import median
import subprocess
from measure import A4, EMPTY, ENGINE, FAMILY, GRID, REF, SIGNED, NATIVE, HERE
from measure import cpu_ticks, machine_busy, read, save

ODD=Path(os.environ.get('ODD_FAMILY','/private/tmp/libqs-odd-anchor.dylib'))
DEDUP=Path(os.environ.get('DEDUP_FAMILY','/private/tmp/libqs-dyadic-dedup.dylib'))
NATIVE_SIGN=Path(os.environ.get('NATIVE_SIGN','/private/tmp/qs-signed-native01'))

def direct(name, args,lib=None,root=REF):
    return (name,args,lib,root)

def methods(which):
    if which=='odd':
        return [direct('odd-anchor',['single','negfixed'],ODD),
                direct('prime-square',['single','cross12'],FAMILY),direct('sieve',['sieve'])]
    if which=='dedup':
        return [direct('power',['single','cross1'],FAMILY),direct('unique',['single','negdedup'],DEDUP),
                direct('extend',['single','negrefill'],DEDUP),direct('sieve',['sieve'])]
    if which=='memory':
        return [direct(f'e{e}-{w}',['retained'+str(w)],root=NATIVE/f'e{e}') for w in (1,2) for e in (0,2,3,4)] + [
            direct('power',['single','cross1'],FAMILY), direct('anchor',['single','cross4'],FAMILY),
            direct('prime-square',['single','cross12'],FAMILY),direct('odd-anchor',['single','negfixed'],ODD),
            direct('signed',['single','negchoice'],SIGNED),direct('sieve',['sieve'])]
    raise ValueError(which)

def memory_child(command, text, env):
    # Measure just this child. macOS reports ru_maxrss in bytes and Linux in KiB.
    with tempfile.TemporaryFile() as src, tempfile.TemporaryFile() as dest, tempfile.TemporaryFile() as err:
        src.write(text.encode())
        src.seek(0)
        actions=[(os.POSIX_SPAWN_DUP2, f.fileno(), i) for i,f in enumerate((src,dest,err))]
        pid=os.posix_spawn(command[0],command,env,file_actions=actions)
        _,status,usage=os.wait4(pid,0)
        dest.seek(0)
        err.seek(0)
        complete=subprocess.CompletedProcess(command,os.waitstatus_to_exitcode(status),dest.read().decode(),err.read().decode())
        return complete,usage.ru_maxrss*(1 if sys.platform=='darwin' else 1024)

def run(variants, source, output, *, rounds, memory=False, warmup=None):
    panel_rows=read(source)
    selected=[r for r in panel_rows if r['panel']=='holdout']
    warm=[r for r in read(warmup or source) if r['panel']=='warm']
    records=[]
    rss=[]
    for rotation in range(rounds):
        widths=sorted({int(r['bits']) for r in selected})
        for bits in widths:
            data=[r for r in selected if int(r['bits'])==bits]
            random.Random(f'family-extra/{bits}/{rotation}').shuffle(data)
            calibration=[r for r in warm if int(r['bits'])==bits]
            assert calibration
            rows=calibration+data
            text=''.join(r['n_hex']+'\n' for r in rows)
            k=(rotation+widths.index(bits))%len(variants)
            for arm,args,lib,refs in variants[k:]+variants[:k]:
                env={**os.environ,'A4PAIR_LIB':str(A4),'PAIRPROOF_REFERENCES':str(refs),
                     'OMP_NUM_THREADS':'1','TIFA_TUNING_DIR':str(GRID if bits<=104 else EMPTY)}
                if lib: env['CROSS_LIB']=str(lib)
                command=[str(ENGINE),*args]
                ticks=cpu_ticks()
                if memory:
                    result,peak=memory_child(command,text,env)
                else:
                    result=subprocess.run(command,env=env,input=text,text=True,capture_output=True,timeout=120)
                load=machine_busy(ticks,cpu_ticks())
                if result.returncode: raise RuntimeError((arm,bits,result.stderr[-1200:]))
                for idx,(r,line) in enumerate(zip(rows,result.stdout.splitlines(),strict=True)):
                    mode,n,p,q,wall,cpu,winner,hit=line.split()
                    assert [mode,n,p,q]==[args[0],r['n_hex'],r['p_hex'],r['q_hex']] and int(p,16)*int(q,16)==int(n,16)
                    if not memory and idx>=len(calibration):
                        records.append(dict(repeat=rotation,bits=bits,shape=r['shape'],seed=r['seed'],arm=arm,
                                            n_hex=n,p_hex=p,q_hex=q,wall_ns=wall,cpu_ns=cpu,winner=winner,hit=hit,busy_pct=load))
                if memory:
                    rss.append(dict(repeat=rotation,bits=bits,arm=arm,peak_rss_bytes=peak))
    observations=rss if memory else records
    save(output,list(observations[0]),observations)
    paths=[Path(__file__),source,ENGINE,A4,GRID/'siqs.tuning']
    for _,args,lib,refs in variants:
        if lib: paths.append(lib)
        if args[0].startswith('retained'): paths.append(refs/'retained.dylib')
    pins={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    output.with_name(output.name.split('.')[0]+'-pins.json').write_text(json.dumps(pins,indent=2)+'\n')
    print(len(observations),output)

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('section',choices=('odd','dedup','memory'))
    ap.add_argument('output',type=Path)
    a=ap.parse_args()
    run(methods(a.section),HERE/'inputs.tsv',a.output,rounds=3 if a.section=='memory' else 6,memory=a.section=='memory')
