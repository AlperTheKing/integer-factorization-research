"""Build the fixed third/quarter factor-base and aligned interval comparison."""
import json
from pathlib import Path
import shutil
import subprocess
from native_build import HERE, once, sha
from reduced_build import MOUNTS as REDUCED

MOUNTS=Path('/private/tmp/qs-twolp-interval')
MODES=('third_full','quarter_full','third_scaled','quarter_scaled','half_scaled','one_third_scaled')


def main():
    MOUNTS.mkdir(exist_ok=True)
    pin=json.loads((HERE/'reduced-build.json').read_text())
    base=REDUCED/'reduced_core.c'
    assert sha(base)==pin['source']
    source=MOUNTS/'interval_core.c'
    text=once(base.read_text(),(HERE/'reduced_policy.h').read_text(),(HERE/'interval-native-policy.h').read_text())
    text=once(text,'reduced_apply(&ctx->params,reduced_active);',
              'interval_apply(&ctx->params,interval_active,profile);')
    original=(HERE/'reduced_entry.h').read_text()
    entry=original.replace('reduced_','interval_').replace('REDUCED_TWO_HALF_K2','INTERVAL_ONE_THIRD_SCALED')
    entry=once(entry,'int64_t *integer, double *real)','int64_t *integer, double *real, char *target_hex, char *norm_hex)')
    entry=once(entry,'if (!hex || !integer || !real ||','if (!hex || !integer || !real || !target_hex || !norm_hex ||')
    marker='        real[2]=p->sieve_hit_bound;'
    entry=once(entry,marker,marker+'''
        mpz_t target, upper;
        mpz_inits(target,upper,NULL);
        native_target(target,&ctx);
        integer[12]=siqs_A_maximum_factor(&ctx,p->q_count);
        integer[13]=siqs_sieve_score_envelope_bits(&ctx);
        ok=siqs_sieve_score_norm(upper,&ctx) && integer[13]==mpz_sizeinbase(upper,2)
           && mpz_sizeinbase(upper,16)<127 && mpz_sizeinbase(target,16)<127;
        if (ok) {
            mpz_get_str(target_hex,16,target);
            mpz_get_str(norm_hex,16,upper);
        }
        mpz_clears(target,upper,NULL);
'''.rstrip())
    source.write_text(once(text,original,entry))
    core=MOUNTS/'interval_core.dylib'
    sel=REDUCED/'librust_quarter.dylib'
    local=MOUNTS/sel.name
    shutil.copyfile(sel,local)
    command=[v.replace('reduced_original','interval_original').replace('_reduced_factor','_interval_factor')
              .replace('_reduced_setup','_interval_setup').replace('@loader_path/reduced_core','@loader_path/interval_core')
             for v in pin['command']]
    command[command.index(str(base))]=str(source)
    command[command.index(str(sel))]=str(local)
    command[-1]=str(core)
    subprocess.run(command,check=True)
    template=(HERE/'reduced_mount.c').read_text().replace('reduced_factor','interval_factor')
    wrapper=MOUNTS/'interval_mount.c'
    wrapper.write_text(template)
    mounts={}
    for number,mode in enumerate(MODES):
        root=MOUNTS/mode
        root.mkdir(exist_ok=True)
        shutil.copyfile(local,root/local.name)
        shutil.copyfile(core,root/core.name)
        c=pin['builds']['two_half']['wrapping_command'].copy()
        c[c.index('-DREDUCED_MOUNT=3')]=f'-DREDUCED_MOUNT={number}'
        c[c.index(str(HERE/'reduced_mount.c'))]=str(wrapper)
        c[c.index(str(REDUCED/'two_half'/'reduced_core.dylib'))]=str(root/core.name)
        c[-1]=str(root/'retained.dylib')
        subprocess.run(c,check=True)
        mounts[mode]=dict(command=c,dso=sha(Path(c[-1])),selector=sha(root/local.name),core=sha(root/core.name))
        print(mode,mounts[mode]['dso'],flush=True)
    (HERE/'interval-native-build.json').write_text(json.dumps(dict(builds=mounts,command=command,core=sha(core),
            base=sha(base),source=sha(source),generation=sha(Path(__file__)),policy=sha(HERE/'interval-native-policy.h')),
            indent=2)+'\n')

if __name__=='__main__':
    main()
