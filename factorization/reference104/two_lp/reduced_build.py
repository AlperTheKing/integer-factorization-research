"""Pin collection geometry and the full-size signed multiplier while varying FB count and LP policy."""
import json
from pathlib import Path
import shutil
import subprocess

from native_build import BASE, HERE, once, sha

MOUNTS = Path('/private/tmp/qs-twolp-reduced')
MODES = ('one', 'two', 'one_half', 'two_half', 'one_threequarters', 'two_threequarters', 'two_half_k2')


def main():
    MOUNTS.mkdir(exist_ok=True)
    pin=json.loads((BASE/'rust-build.json').read_text())
    for path,digest in pin['hashes'].items():
        if sha(Path(path)) != digest:
            raise ValueError(path)
    base=BASE/'rust_quarter_sieve.c'
    source=MOUNTS/'reduced_core.c'
    text=base.read_text()
    marker='static void siqs_ctx_init(siqs_ctx_t *ctx, const mpz_t original,'
    text=once(text,marker,(HERE/'reduced_policy.h').read_text()+'\n'+marker)
    marker='  mpz_mul_si(ctx->kn, n, ctx->multiplier);'
    text=once(text,marker,'  reduced_apply(&ctx->params,reduced_active);\n'+marker)
    source.write_text(text+'\n'+(HERE/'reduced_entry.h').read_text())
    core=MOUNTS/'reduced_core.dylib'
    sel=BASE/'quarter'/'librust_quarter.dylib'
    library=MOUNTS/sel.name
    shutil.copyfile(sel,library)
    command=pin['commands'][1].copy()
    command=[v for v in command if not v.startswith('-Wl,-exported_symbol,')]
    command[command.index(str(base))]=str(source)
    command[command.index(str(sel))]=str(library)
    command[1:1]=['-Dparallel_factor=reduced_original', '-Wl,-exported_symbol,_reduced_factor',
                  '-Wl,-exported_symbol,_reduced_setup', '-Wl,-install_name,@loader_path/reduced_core.dylib']
    command[-1]=str(core)
    subprocess.run(command,check=True)
    records={}
    for num,mode in enumerate(MODES[2:],2):
        dest=MOUNTS/mode
        dest.mkdir(exist_ok=True)
        shutil.copyfile(core,dest/core.name)
        shutil.copyfile(sel,dest/sel.name)
        out=dest/'retained.dylib'
        flags=next(v for v in command if v.startswith('-I') and '/gmp/' in v)
        cmd=['clang','-O3','-std=c11','-fno-vectorize','-fno-slp-vectorize',flags,
             '-dynamiclib',f'-DREDUCED_MOUNT={num}','-Wl,-exported_symbol,_parallel_factor',
             str(HERE/'reduced_mount.c'),str(dest/core.name),'-o',str(out)]
        subprocess.run(cmd,check=True)
        records[mode]=dict(wrapping_command=cmd,wrapper=sha(out),core=sha(dest/core.name),selector=sha(dest/sel.name))
        print(mode,sha(out),flush=True)
    inputs={k:sha(HERE/k) for k in ('reduced_build.py','reduced_entry.h','reduced_policy.h','reduced_mount.c')}
    (HERE/'reduced-build.json').write_text(json.dumps(dict(builds=records,command=command,
                   original=sha(base),source=sha(source),core=sha(core),inputs=inputs),indent=2)+'\n')


if __name__=='__main__':
    main()
