"""Prepare the Rust quarter score, build its native sieve mount and audit the actual dispatch."""
import argparse
import csv
import ctypes
import gzip
import hashlib
import json
from math import isqrt
import os
from pathlib import Path
import shutil
import subprocess

HERE=Path(__file__).resolve().parent

WRAPPER=r'''
extern int32_t rust_quarter_rank(const uint32_t *words, size_t count, uint32_t fb, uint32_t refine);

static long native_choose(const mpz_t n, uint32_t fb_size, uint32_t refine_divisor) {
    size_t bits=mpz_sizeinbase(n,2);
    if (bits<132 || bits>192) return (long)siqs_choose_multiplier(n,fb_size,refine_divisor);
    uint32_t limbs[6];
    size_t count;
    mpz_export(limbs,&count,-1,sizeof(limbs[0]),0,0,n);
    int32_t k=rust_quarter_rank(limbs,count,fb_size,refine_divisor);
    if (!k) croak("SIQS: invalid signed-quarter multiplier input");
    return (long)k;
}

'''


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def make_table(dest):
    # Immutable acceleration of exact Legendre symbols for the first 512 odd primes.
    # The arbitrary-length prime iterator switches to the identical binary Jacobi expression afterwards.
    entries=[]
    p=3
    while len(entries)<512:
        if all(p%d for d in range(3,isqrt(p)+1,2)):
            masks=[0]*8
            for k in range(1,512):
                if pow(k,(p-1)//2,p)==1:
                    masks[k//64]|=1<<(k%64)
            entries.append('PrimeBits { p: %d, square: [%s] }'%(p,', '.join(map(str,masks))))
        p+=2
    dest.write_text('static SMALL: &[PrimeBits] = &[\n'+',\n'.join(entries)+'\n];\n')


def prepare(a):
    mount=a.out/'quarter'
    mount.mkdir(parents=True,exist_ok=True)
    pins=json.loads((a.native/'native-build.json').read_text())['builds']['quarter']
    source=a.native/'quarter/src/siqs.c'
    if digest(source)!=pins['siqs.c'] or digest(a.native/'quarter/retained.dylib')!=pins['sha256']:
        raise ValueError('reference quarter does not match its own build manifest')
    table=a.out/'rust_prime_bits.rs'
    make_table(table)
    s=source.read_text()
    start=s.index('static double native_base(')
    stop=s.index('/* Returns zero when a factor of N was encountered',start)
    if s[start:stop].count('static long native_choose(')!=1: raise ValueError('unknown quarter source')
    native=a.out/'rust_quarter_sieve.c'
    native.write_text(s[:start]+WRAPPER+s[stop:])
    if native.read_text().count('ctx->multiplier = native_choose(')!=1:
        raise ValueError('native search does not use quarter dispatcher')
    return mount,source,table,native,pins


def rust_compile(table, dest, audit):
    dest.mkdir(parents=True,exist_ok=True)
    cmd=['rustc','--edition=2021','--crate-name=rust_quarter','--crate-type=cdylib','-C','opt-level=3',
         '-C','panic=abort','-C','target-cpu=generic','-C','no-vectorize-loops','-C','no-vectorize-slp',
         '-C','link-arg=-Wl,-install_name,@loader_path/librust_quarter.dylib']
    if audit: cmd+=['--cfg','score_audit']
    cmd += [str(HERE/'rust_score.rs'),'-o',str(dest/'librust_quarter.dylib')]
    subprocess.run(cmd,env={**os.environ,'RUST_SCORE_TABLE':str(table)},check=True)
    return cmd


def build(a):
    mount,source,table,native,pins=prepare(a)
    commands=[rust_compile(table,mount,False)]
    so=mount/'retained.dylib'
    cmd=pins['command'].copy()
    cmd[cmd.index(str(source))]=str(native)
    cmd[cmd.index('-lgmp'):cmd.index('-lgmp')]=[str(mount/'librust_quarter.dylib')]
    cmd[-1]=str(so)
    subprocess.run(cmd,check=True)
    commands.append(cmd)
    deps=subprocess.check_output(['otool','-L',str(so)],text=True)
    if '@loader_path/librust_quarter.dylib' not in deps: raise ValueError(deps)
    files=[so,mount/'librust_quarter.dylib',table,native,HERE/'rust_score.rs',HERE/'rust_build.py',
           source,source.parent/'psiqs_inc.c',a.native/'quarter/retained.dylib']
    manifest={'commands':commands,'rustc':subprocess.check_output(['rustc','-Vv'],text=True),
              'hashes':{str(p):digest(p) for p in files}}
    (a.out/'rust-build.json').write_text(json.dumps(manifest,indent=2)+'\n')


def chooser(path):
    choose=ctypes.CDLL(str(path)).native_choice
    choose.argtypes=[ctypes.c_char_p,ctypes.POINTER(ctypes.c_int),ctypes.POINTER(ctypes.c_uint),ctypes.POINTER(ctypes.c_uint)]
    choose.restype=ctypes.c_int
    def run(hn):
        k,fb,ref=ctypes.c_int(),ctypes.c_uint(),ctypes.c_uint()
        if choose(hn.encode(),ctypes.byref(k),ctypes.byref(fb),ctypes.byref(ref))!=1: raise ValueError(hn)
        return k.value,fb.value,ref.value
    return run


def check(a):
    mount=a.out/'quarter'
    cpp=chooser(a.native/'quarter/retained.dylib')
    rust=chooser(mount/'retained.dylib')
    by_n={}
    for f in (HERE/'inputs.tsv',HERE/'screened.tsv.gz'):
        with (gzip.open(f,'rt') if f.suffix=='.gz' else f.open()) as stream:
            for r in csv.DictReader(stream,delimiter='\t'):
                by_n[r['n_hex']]=r
    stats={}
    for hn,r in by_n.items():
        v=rust(hn)
        if v!=cpp(hn) or v[0]!=int(r['signed_k']): raise ValueError((hn,r['signed_k'],cpp(hn),v))
        key=r['bits']+('/negative' if v[0]<0 else '/positive')
        stats[key]=stats.get(key,0)+1
    # Check the native boundary transitions separately, including widths missing from the holdout.
    tested=0
    for bits in (132,144,145,146,166,167,168,191,192):
        for low in (1,7,15,31,105,360359):
            hn=f'{((3<<(bits-2))|low):x}'
            if rust(hn)!=cpp(hn): raise ValueError(('transition',hn,rust(hn),cpp(hn)))
            tested+=1
    # The same C Mach-O is used in the audit mount. Only its Rust dependency reports calls.
    audit=a.out/'audit'
    rust_compile(a.out/'rust_prime_bits.rs',audit,True)
    shutil.copyfile(mount/'retained.dylib',audit/'retained.dylib')
    if digest(mount/'retained.dylib')!=digest(audit/'retained.dylib'): raise ValueError('changed C solver in audit')
    smoke=[]
    for sign in (-1,1):
        r=next(r for r in by_n.values() if int(r['bits'])==144 and (int(r['signed_k'])*sign)>0)
        for cap in (1,2):
            ok=subprocess.run([a.runner,'retained'+str(cap)],input=r['n_hex']+'\n',text=True,
                              capture_output=True,check=True,timeout=50,
                              env={**os.environ,'PAIRPROOF_REFERENCES':str(audit),'OMP_NUM_THREADS':'1'})
            logs=[list(map(int,row.split()[1:])) for row in ok.stderr.splitlines() if row.startswith('RUST_SCORE ')]
            if (ok.stdout.split()[1:4]!=[r['n_hex'],r['p_hex'],r['q_hex']] or not logs or
                logs[0]!=[int(r['bits']),*rust(r['n_hex'])[1:],int(r['signed_k'])] or
                any(s not in ('1','2') for s in ok.stdout.split()[6:])):
                raise ValueError((r['n_hex'],ok.stdout,logs))
            smoke.append({'n_hex':r['n_hex'],'cap':cap,'rust_calls':logs,'A4':ok.stdout.split()[6:]})
    evidence=dict(disjoint_inputs=len(by_n),class_counts=stats,boundary_checks=tested,dispatch=smoke)
    (a.out/'rust-check.json').write_text(json.dumps(evidence,indent=2)+'\n')
    print('Checked',len(by_n),'panel moduli,',tested,'boundaries and',len(smoke),'real Rust-scored factorizations.')


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('action',choices=('prepare','build','check'))
    ap.add_argument('--out',type=Path,default=Path('/private/tmp/qs-mainline-rust'))
    ap.add_argument('--native',type=Path,default=Path('/private/tmp/qs-mainline-moment'))
    ap.add_argument('--runner',type=Path,default=Path('/private/tmp/qs-widersign-runner/runner'))
    a=ap.parse_args();a.out=a.out.resolve();a.native=a.native.resolve()
    if a.action=='prepare': prepare(a)
    elif a.action=='build': build(a)
    else: check(a)

if __name__=='__main__':
    main()
