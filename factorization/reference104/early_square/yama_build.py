"""Build the fixed-width direct Yamaquasi reference, portable for the Apple AArch64 experiment."""
import argparse
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from rustlib_build import REVISION, LOCK, WIDE, digest, packages

OUT = Path('/private/tmp/qs-early-square-yama')
GMP = Path('/opt/homebrew/Cellar/gmp/6.3.0')
FLAGS = '-C target-cpu=generic -C no-vectorize-loops -C no-vectorize-slp'


def replace_once(text, old, new):
    assert text.count(old) == 1, old
    return text.replace(old, new)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source', type=Path, default=Path('/private/tmp/asal-rust104-yamaquasi'))
    p.add_argument('--cargo', type=Path, default=Path('/private/tmp/yamaquasi-cargo-deps'))
    p.add_argument('--out', type=Path, default=OUT)
    args = p.parse_args()
    assert platform.machine() == 'arm64'
    rev = subprocess.check_output(['git','-C',args.source,'rev-parse','HEAD'],text=True).strip()
    assert rev == REVISION and digest(args.source/'Cargo.lock') == LOCK
    out, src = args.out.resolve(), args.out.resolve()/'source'
    src.mkdir(parents=True,exist_ok=True)
    with subprocess.Popen(['git','-C',args.source,'archive',rev],stdout=subprocess.PIPE) as archive:
        subprocess.run(['tar','-xf','-','-C',src],stdin=archive.stdout,check=True)
        assert archive.wait() == 0
    wide, = (args.cargo/'registry/cache').glob('*/wide-0.7.33.crate')
    assert digest(wide) == WIDE
    subprocess.run(['tar','-xf',wide,'-C',out],check=True)
    guards=0
    for file in (out/'wide-0.7.33/src').rglob('*.rs'):
        body, n = re.subn(r'target_feature\s*=\s*"neon"', 'any()', file.read_text())
        if n:
            file.write_text(body)
            guards += n
    assert guards == 211
    with (src/'Cargo.toml').open('a') as f:
        f.write('\n[patch.crates-io]\nwide={path="../wide-0.7.33"}\n[lib]\ncrate-type=["staticlib"]\n')
    lib = src/'src/lib.rs'
    text = lib.read_text()
    # Keep the stock factor() text and native factoring routines. Copy its ordinary
    # direct-method entry, substituting the externally budgeted pool at one site.
    orig = text[text.index('pub fn factor(n: Uint,'):text.index('/// Partially factorize an integer')]
    alt = replace_once(orig,'pub fn factor(n: Uint, alg: Algo, prefs: &Preferences)',
                       'fn factor_from_pool(n: Uint, alg: Algo, prefs: &Preferences, tpool: Option<&rayon::ThreadPool>)')
    alt = replace_once(alt,'    let tpool = prefs.make_thread_pool();\n','')
    alt = replace_once(alt,'&mut factors, tpool.as_ref());','&mut factors, tpool);')
    lib.write_text(text + '\nmod yama_ref;\n' + alt)
    shim = (HERE/'yama.rs').read_text()
    siqs = src/'src/siqs.rs'
    stock_siqs = siqs.read_text()
    env = dict(os.environ,CARGO_HOME=str(args.cargo),CARGO_TARGET_DIR=str(out/'target'),RUSTFLAGS=FLAGS)
    subprocess.run(['cargo','update','--offline','-p','wide@0.7.33'],cwd=src,env=env,check=True)
    assert packages(src/'Cargo.lock') == packages(args.source/'Cargo.lock')
    manifest = dict(revision=rev,upstream_lock=LOCK,wide_checksum=WIDE,neon_guards=guards,rustflags=FLAGS,
                    helper_sha256=digest(lib),outputs={})
    for build in ['release','qa']:
        if build == 'qa':
            shim = replace_once(shim,'.use_current_thread()',
                '.start_handler(|index| { assert_eq!(index,1); CREATED.fetch_add(1, Ordering::SeqCst); })\n            .use_current_thread()')
            shim = replace_once(shim,'    let result =','    reset_evidence();\n    let result =')
            shim = replace_once(shim,'    let Ok(Some(f))','    report(cap);\n    let Ok(Some(f))')
            shim += (HERE/'yama_worker.rs').read_text()
            anchor = 'fn sieve_a(s: &SieveSIQS, a_int: &Uint, factors: &Factors) {'
            siqs.write_text(replace_once(stock_siqs,anchor,anchor+'\n    let _work = crate::yama_ref::begin_family();'))
        (src/'src/yama_ref.rs').write_text(shim)
        subprocess.run(['cargo','build','--lib','--release','--locked','--offline','-j1'],cwd=src,env=env,check=True)
        dest = out / ('' if build=='release' else 'qa')/'retained.dylib'
        dest.parent.mkdir(exist_ok=True)
        cmd = ['clang','-std=c11','-O3','-fno-vectorize','-fno-slp-vectorize','-dynamiclib',
             '-Wl,-exported_symbol,_parallel_factor','-I'+str(GMP/'include'),str(HERE/'yama.c'),
             str(out/'target/release/libyamaquasi.a'),'-L'+str(GMP/'lib'),'-lgmp',
             '-framework','Security','-framework','CoreFoundation','-liconv','-o',str(dest)]
        if build == "qa":
            cmd.insert(1,"-DYAMA_WORKER_QA=1")
        subprocess.run(cmd,check=True)
        manifest['outputs'][build] = dict(sha256=digest(dest),size=dest.stat().st_size,
             wrapper=digest(src/'src/yama_ref.rs'),siqs=digest(siqs),link=cmd)
        (out/'build.json').write_text(json.dumps(manifest,indent=2)+'\n')
        print(build,dest,digest(dest),flush=True)


if __name__=='__main__':
    main()
