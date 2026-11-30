"""Build the scalar isolated native ECM level provider without changing upstream objects."""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent.parent/'tifa104'))
from build_variant import compile_objects, source_root

def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--stock',type=Path,default=Path('/private/tmp/tifa104-release052-study/stock052'))
    ap.add_argument('--retained',type=Path,default=Path('/private/tmp/tifa104-root-product-052-power8-v1/libtifa-root-product.a'))
    ap.add_argument('--ref',type=Path,default=Path('/private/tmp/parallel-ref-01'))
    ap.add_argument('--out',type=Path,default=Path('/private/tmp/qs-wide-levels'))
    a=ap.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    native=source_root(a.stock)/'lib/utils/src/ecm_schedule.c'
    if sha(native)!='3b3a7f0f4b034421b50cca14150751ae13bbdd4f9caf11abb1bd6aee05369641': raise ValueError('native scheduler changed')
    ref=json.loads((a.ref/'build.json').read_text())
    if sha(a.retained)!=ref['input_archives'][1]: raise ValueError('unrecognized native library')
    old=native.read_text()
    body=old+'\n#if TIFA_HAVE_MONT_ECM\n'+(HERE/'level_native.h').read_text()+'\n#endif\n'
    obj,=compile_objects(a.stock,a.out/'objects',{native.name:body})
    cmd=next(c.copy() for c in ref['commands'] if c[-1].endswith('/retained.dylib'))
    i=cmd.index('-Wl,-exported_symbol,_parallel_factor')
    cmd[i:i+1]=['-Wl,-exported_symbol,_'+name for name in ('level_schedule','level_factor','level_count','level_info')]
    i=next(i for i,v in enumerate(cmd) if v.endswith('/parallel_ref.c'))
    cmd[i:i+2]=[str(obj),str(a.retained)]
    out=a.out/'levels.dylib';cmd[-1]=str(out)
    subprocess.run(cmd,check=True)
    pins=dict(library=sha(out),native_source=sha(native),archive=sha(a.retained),
              header=sha(HERE/'level_native.h'),builder=sha(Path(__file__)),command=cmd)
    (a.out/'level-build.json').write_text(json.dumps(pins,indent=2)+'\n')
    print(out,pins['library'])
if __name__=='__main__':main()
