"""Build signed discriminant variants on the pinned scalar two-large-prime collector."""
import argparse
import hashlib
import os
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
UPSTREAM=HERE.parents[1]/'tifa104'
sys.path.insert(0,str(UPSTREAM))
from monic_twoside_build import constants
from tail_build import one


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('output',type=Path)
    ap.add_argument('gmp',type=Path)
    ap.add_argument('--audit',action='store_true',help='emit candidate rows for independent arithmetic checks')
    args=ap.parse_args()
    out=args.output.resolve()
    out.mkdir(parents=True,exist_ok=True)
    original=(UPSTREAM/'monic_twoside.rs').read_bytes()
    if hashlib.sha256(original).hexdigest()!='4519e339e2f2eedddf65712bc2d45a31aef616c7e5259c22200b278e5af04fb3':
        raise ValueError('expected the measured upstream square-coefficient collector')
    source=original.decode()
    source=one(source,'fn monic_factor(low: u64, high: u64, multipoly: bool)', 'fn signed_factor(low: u64, high: u64, policy: u32)')
    source=one(source,'if n >> 79 != 1 || low & 1 == 0 {','if !(72..=96).contains(&(n.ilog2()+1)) || low & 1 == 0 {')
    source=one(source,'    if !(72..=96)', '    if n == 0 || !(72..=96)')
    start=source.index('    let k = low & 7;')
    end=source.index('    let mut active', start)
    source=source[:start]+'''    let multipoly = true;
    let k = multiplier(n,policy);
    let kn = k as i128 * n as i128;
    let magnitude = kn.unsigned_abs();
    let s = magnitude.isqrt();
    if kn > 0 && s*s == magnitude {
        let common = gcd(s,n);
        return if common > 1 && common < n {common as u64} else {0};
    }
    let mut center = 1i64;
'''+source[end:]
    source=one(source, '(((kn / 2).isqrt() / (4 * BLOCK) as u128).isqrt() as u32) | 1','''if policy == 0 {
        (((magnitude/2).isqrt() / (4*BLOCK) as u128).isqrt() as u32) | 1
    } else {
        let shape = if kn>0 {1543} else {2331};
        ((shape * s / (2000 * 4 * BLOCK) as u128).isqrt() as u32) | 1
    }''')
    for old,new in [
        ('(kn % u128::from(p.p))','kn.rem_euclid(i128::from(p.p))'),
        ('(kn % u128::from(p))','kn.rem_euclid(i128::from(p))'),
        ('fn next_scale(kn: u128,','fn next_scale(kn: i128,'),
        ('fn project(primes: &mut [Active], kn: u128,','fn project(primes: &mut [Active], kn: i128,'),
        ('assert!(p < 65536);','assert!(p < 1_000_000);'),
        ('let v = i64::try_from(f).unwrap();','let Ok(v) = i64::try_from(f) else { return 0; };'),
        ('if r * r % p == z {','if u64::from(r)*u64::from(r)%u64::from(p)==u64::from(z) {'),
    ]:
        source=one(source,old,new)
    # Only the infrequent Hensel scale-prime search can exceed a 16-bit modulus.
    source=one(source,'let r = powmod(z, (p + 1) / 4, p);\n        if u64::',
               'let r = scale_power(z,(p+1)/4,p);\n        if u64::')
    source += '''
fn scale_power(a: u32, mut e: u32, p: u32) -> u32 {
    let m = u64::from(p);
    let mut b = u64::from(a);
    let mut r = 1;
    while e>0 {
        if e&1==1 {r = r*b%m;}
        b=b*b%m;
        e/=2;
    }
    r as u32
}
''' + (HERE/'signed.rs').read_text()
    (out/'signed.rs').write_text(source)
    constants(out/'prime_constants.rs')
    bridge=UPSTREAM/'monic_twoside_bridge.c'
    cflags=['-std=c11','-O3','-fno-vectorize','-fno-slp-vectorize','-fPIC','-include','stdint.h','-include','stdlib.h','-include','gmp.h']
    subprocess.run(['cc',*cflags,'-I'+str(args.gmp/'include'),'-c',bridge,'-o',out/'extract.o'],check=True)
    flags=['--edition=2021','--crate-type=cdylib','-C','opt-level=3','-C','target-cpu=generic','-C','no-vectorize-loops','-C','no-vectorize-slp','-C','panic=abort']
    if args.audit: flags.extend(['--cfg','relation_audit'])
    subprocess.run(['rustc',*flags,out/'signed.rs','-C','link-arg='+str(out/'extract.o'),
                    '-L',str(args.gmp/'lib'),'-l','gmp','-o',out/'libsign.dylib'],
                   env={**os.environ,'MONIC_BUILD':str(out)},check=True)
    print('Parent collector SHA-256',hashlib.sha256(original).hexdigest())

if __name__=='__main__':
    main()
