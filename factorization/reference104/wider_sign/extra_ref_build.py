"""Build Yamaquasi direct SIQS and Auto providers with the published scalar configuration."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from rustlib_build import REVISION, LOCK, WIDE, digest, packages


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('out',type=Path)
    p.add_argument('--source',type=Path,default=Path('/private/tmp/asal-rust104-yamaquasi'))
    p.add_argument('--cargo',type=Path,default=Path('/private/tmp/yamaquasi-cargo-deps'))
    p.add_argument('--gmp',type=Path,default=Path('/opt/homebrew/Cellar/gmp/6.3.0'))
    args=p.parse_args()
    rev=subprocess.check_output(['git','-C',args.source,'rev-parse','HEAD'],text=True).strip()
    assert rev==REVISION and digest(args.source/'Cargo.lock')==LOCK
    out=args.out.resolve()
    src=out/'yamaquasi'
    src.mkdir(parents=True,exist_ok=True)
    with subprocess.Popen(['git','-C',args.source,'archive',rev],stdout=subprocess.PIPE) as proc:
        subprocess.run(['tar','-xf','-','-C',src],stdin=proc.stdout,check=True)
        assert proc.wait()==0
    crate,=(args.cargo/'registry/cache').glob('*/wide-0.7.33.crate')
    assert digest(crate)==WIDE
    subprocess.run(['tar','-xf',crate,'-C',out],check=True)
    changed={}
    for path in sorted((out/'wide-0.7.33/src').rglob('*.rs')):
        original=path.read_text()
        modified,count=re.subn(r'target_feature\s*=\s*"neon"','any()',original)
        if count:
            changed[str(path.relative_to(out))]=count
            path.write_text(modified)
    assert changed
    with (src/'Cargo.toml').open('a') as f:
        f.write('\n[patch.crates-io]\nwide={path="../wide-0.7.33"}\n[lib]\ncrate-type=["staticlib"]\n')
    (src/'src/extra_ref.rs').write_bytes((HERE/'extra_ref.rs').read_bytes())
    with (src/'src/lib.rs').open('a') as f:
        f.write('\nmod extra_ref;\n')
    flags='-C target-cpu=generic -C no-vectorize-loops -C no-vectorize-slp'
    env=dict(os.environ,CARGO_HOME=str(args.cargo),CARGO_TARGET_DIR=str(out/'target'),RUSTFLAGS=flags)
    subprocess.run(['cargo','update','--offline','-p','wide@0.7.33'],cwd=src,env=env,check=True)
    assert packages(src/'Cargo.lock')==packages(args.source/'Cargo.lock')
    subprocess.run(['cargo','build','--release','--locked','--offline','--lib','-j1'],cwd=src,env=env,check=True)
    info=dict(revision=rev,upstream_lock_sha256=LOCK,wide_sha256=WIDE,portable_guards=changed,
              rustflags=flags,outputs={},commands={})
    for method,loc in [('siqs',out),('auto',out/'auto')]:
        loc.mkdir(exist_ok=True)
        dest=loc/'retained.dylib'
        cmd=['clang','-O3','-std=c11','-fno-vectorize','-fno-slp-vectorize','-dynamiclib',
             '-Wl,-exported_symbol,_parallel_factor','-DYAMA_AUTO='+str(int(method=='auto')),
             '-I'+str(args.gmp/'include'),str(HERE/'extra_ref.c'),str(out/'target/release/libyamaquasi.a'),
             '-L'+str(args.gmp/'lib'),'-lgmp','-framework','Security','-framework','CoreFoundation',
             '-liconv','-o',str(dest)]
        subprocess.run(cmd,check=True)
        info['outputs'][method]=digest(dest)
        info['commands'][method]=cmd
        print(dest,info['outputs'][method],flush=True)
    (out/'build.json').write_text(json.dumps(info,indent=2)+'\n')


if __name__=='__main__':
    main()
