"""Build the supplemental Rust native-level policies."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from router_build import DEFAULTS, HERE, sha

OUT = Path('/private/tmp/qs-wide-learned')
LEVELS = Path('/private/tmp/qs-wide-levels/levels.dylib')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', type=Path, default=OUT)
    ap.add_argument('--policy', type=Path, help='default trained TSV path')
    ap.add_argument('--levels', type=Path, default=LEVELS)
    ap.add_argument('--tifa', type=Path, default=Path(DEFAULTS['DEFAULT_TIFA']))
    ap.add_argument('--mainline', type=Path, default=Path(DEFAULTS['DEFAULT_MAIN']))
    ap.add_argument('--gmp', type=Path, default=Path('/opt/homebrew/opt/gmp'))
    a=ap.parse_args()
    defaults = {'DEFAULT_POLICY': str((a.policy or a.out/'policy.tsv').resolve()),
                'DEFAULT_TIFA': str(a.tifa.resolve()), 'DEFAULT_MAIN': str(a.mainline.resolve()),
                'DEFAULT_LEVELS': str(a.levels.resolve())}
    flags=['rustc','--edition=2021','--crate-type=cdylib','-C','opt-level=3','-C','target-cpu=generic',
           '-C','panic=abort','-C','no-vectorize-loops','-C','no-vectorize-slp','-L','native='+str(a.gmp/'lib'),
           '-l','dylib=gmp','-Clink-arg=-Wl,-rpath,'+str(a.gmp/'lib')]
    if sys.platform.startswith('linux'): flags+=['-l','dl']
    info={'defaults':defaults,'sources':{p:sha(HERE/p) for p in ('learned_router.rs','learned_router_build.py')},
          'rustc':subprocess.check_output(['rustc','-Vv'],text=True),'mounts':{}}
    for mode in ('trained','natural'):
        dest=a.out/mode/'retained.dylib'
        dest.parent.mkdir(parents=True,exist_ok=True)
        cmd=flags+[str(HERE/'learned_router.rs'),'-o',str(dest)]
        subprocess.run(cmd,check=True,env={**os.environ,**defaults,'LEARNED_MODE':mode})
        info['mounts'][mode]={'command':cmd,'sha256':sha(dest)}
    (a.out/'learned_router-build.json').write_text(json.dumps(info,indent=2)+'\n')
    print('Built supplemental mounts at',a.out)


if __name__=='__main__': main()
