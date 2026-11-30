"""Pin the complete native resolver and the shared, canonical cycle-basis implementation."""
import json
import shutil
import subprocess
from pathlib import Path
from native_build import HERE,sha

NATIVE=Path('/private/tmp/qs-twolp/two')
OUT=Path('/private/tmp/qs-twolp-peel-compare')


def main():
    OUT.mkdir(exist_ok=True)
    cfg=json.loads((HERE/'native-build.json').read_text())['builds']['two']
    src=NATIVE/'native_main.c'
    assert sha(src)==cfg['source']
    dest=OUT/'native.c'
    dest.write_text(src.read_text()+'\n'+(HERE/'peel_compare_native.h').read_text())
    sel=NATIVE/'librust_quarter.dylib'
    shutil.copyfile(sel,OUT/sel.name)
    cmd=cfg['command'].copy()
    cmd[cmd.index(str(src))]=str(dest)
    cmd[cmd.index(str(sel))]=str(OUT/sel.name)
    cmd[1:1]=['-Wl,-exported_symbol,_peel_native']
    native=OUT/'native.dylib'
    cmd[-1]=str(native)
    subprocess.run(cmd,check=True)
    basis=OUT/'basis.dylib'
    opts=['rustc','--edition=2021','-C','target-cpu=generic','-C','opt-level=3',
          '-C','no-vectorize-slp','-C','no-vectorize-loops']
    rust=HERE/'peel_compare_basis.rs'
    subprocess.run([*opts,'--test',str(rust),'-o',str(OUT/'check')],check=True)
    subprocess.run([OUT/'check'],check=True)
    rust_cmd=[*opts,'--crate-type=cdylib','-C','panic=abort',str(rust),'-o',str(basis)]
    subprocess.run(rust_cmd,check=True)
    info=dict(native=sha(native),basis=sha(basis),selector=sha(sel),baseline=cfg['dso'],native_source=sha(dest),
              rust_source=sha(rust),native_command=cmd,rust_command=rust_cmd)
    (HERE/'peel_compare-build.json').write_text(json.dumps(info,indent=2)+'\n')

if __name__=='__main__':
    main()
