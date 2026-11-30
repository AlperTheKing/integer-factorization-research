"""Build matched resolver-only entry points and native one-worker timing diagnostics."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
from native_build import HERE, MOUNTS, sha

OUT = Path('/private/tmp/qs-twolp-replay')
A4 = Path('/private/tmp/pairproof-a4-01/liba4pair.dylib')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path, default=OUT)
    args = p.parse_args()
    baseline = json.loads((HERE/'native-build.json').read_text())['builds']['two']
    candidate = json.loads((HERE/'rational-build.json').read_text())['variants']['rational']
    builds = {}
    for name, parent in [('two',baseline), ('rational',candidate)]:
        root = args.out/name
        root.mkdir(parents=True, exist_ok=True)
        base = MOUNTS/name/('native_main.c' if name=='two' else 'experiment.c')
        assert sha(base) == parent['source']
        work = root/'replay_main.c'
        work.write_text(base.read_text() + '\n' + (HERE/'replay_native.h').read_text())
        sel = MOUNTS/name/'librust_quarter.dylib'
        shutil.copyfile(sel, root/sel.name)
        c = parent['command'].copy()
        c[c.index(str(base))] = str(work)
        c[c.index(str(sel))] = str(root/sel.name)
        c[1:1] = [f'-DREPLAY_RATIONAL={int(name=="rational")}', '-Wl,-exported_symbol,_replay_resolve']
        c[-1] = str(root/'replay.dylib')
        subprocess.run(c, check=True)
        builds[name] = dict(command=c, digest=sha(Path(c[-1])), source=sha(work))
        if name == 'two':
            c = [v for v in parent['command'] if v != '-dynamiclib' and not v.startswith('-Wl,-exported_symbol,')]
            c[1:1] = ['-DSIQS_TIMING','-DSIQS_TIMING_MIN_BITS=128','-D_POSIX_C_SOURCE=200809L']
            c[c.index(str(sel))] = str(root/sel.name)
            ix = next(i for i,s in enumerate(c) if s.endswith('/parallel_ref.c'))
            c[ix] = str(HERE.parent/'sieve_norm/profile_driver.c')
            c[-1] = str(root/'profile')
            subprocess.run(c, check=True)
            builds['profile'] = dict(command=c,digest=sha(Path(c[-1])),source=sha(base))
    (HERE/'replay-build.json').write_text(json.dumps(builds, indent=2)+'\n')

if __name__ == '__main__':
    main()
