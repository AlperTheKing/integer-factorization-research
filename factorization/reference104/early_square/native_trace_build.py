"""Compile isolated verbose diagnostic programs; no instrumentation enters release mounts."""
import json
from pathlib import Path
import subprocess
from early_build import HERE,MODES,OUT,once,sha

def main():
    pins=json.loads((HERE/'native-build.json').read_text())['builds']
    root=OUT/'qa'
    root.mkdir(exist_ok=True)
    driver=root/'driver.c'
    template=(HERE.parent/'sieve_norm/profile_driver.c').read_text()
    driver.write_text(once(template,'gmp_siqs(n,&count,0,1,cap,0)','gmp_siqs(n,&count,0,3,cap,0)'))
    builds={}
    for mode in MODES:
        base=OUT/mode/'native_main.c'
        local=root/(mode+'.c')
        assert sha(base)==pins[mode]['source']
        src=base.read_text()
        core=f'{"early_required_surplus(ctx)" if mode=="early4" else "SIQS_MATRIX_EXTRA_RELS(ctx)"}'
        marker='  return siqs_matrix_core(ctx, rows, cols);'
        src=once(src,marker,'''  int ready=siqs_matrix_core(ctx,rows,cols);
  if (ready) fprintf(stderr,"SQ_READY %u %u %u %u\\n",ctx->full_count,*rows,*cols,''' + core + ''');
  return ready;''')
        marker='static int siqs_solve(siqs_ctx_t *ctx) {'
        src=once(src,marker,(HERE/'native_trace.h').read_text()+'\n'+marker)
        marker='  /* Seal pending collection before matrix construction/solving.'
        src=once(src,marker,'  if (early_check_solve(ctx)) return 0;\n'+marker)
        local.write_text(src)
        native=pins[mode]['command']
        cmd=[v for v in native if v!='-dynamiclib' and not v.startswith('-Wl,-exported_symbol,')]
        cmd[cmd.index(str(base))]=str(local)
        adapter=next(v for v in cmd if v.endswith('/parallel_ref.c'))
        cmd[cmd.index(adapter)]=str(driver)
        sel=OUT/mode/'librust_quarter.dylib'
        import shutil
        shutil.copyfile(sel,root/sel.name)
        cmd[cmd.index(str(sel))]=str(root/sel.name)
        dest=root/mode
        cmd[-1]=str(dest)
        subprocess.run(cmd,check=True)
        builds[mode]=dict(binary=sha(dest),source=sha(local),command=cmd)
    (HERE/'native-trace-build.json').write_text(json.dumps(dict(builds=builds,base=sha(HERE/'native-build.json'),
        driver=sha(driver),audit=sha(HERE/'native_trace.h')),indent=2)+'\n')

if __name__=='__main__':main()
