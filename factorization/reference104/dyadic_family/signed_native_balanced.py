"""Reuse the exact four native signed-mode objects with the always-balanced TIFA hint."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
OBJECTS = ('funcs.c.o', 'siqs_poly.c.o', 'siqs_sieve.c.o', 'siqs.c.o')


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('general', 'references', 'out'):
        parser.add_argument(name, type=Path)
    parser.add_argument('--qa', action='store_true', help='export the selector from diagnostic objects')
    args = parser.parse_args()
    info = json.loads((args.references/'build.json').read_text())
    link = next(row for row in info['commands'] if row[-1].endswith('/retained.dylib'))
    source = HERE.parent/'parallel_ref.c'
    assert digest(source) == info['source_sha256']
    original = source.read_text()
    assert original.count('.hint=TIFA_FACTOR_RANDOM') == 1
    balanced = original.replace('.hint=TIFA_FACTOR_RANDOM', '.hint=TIFA_FACTOR_BALANCED')
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    bridge = out/'signed_native_balanced_bridge.c'
    bridge.write_text(balanced)
    archive = Path(next(arg for arg in link if arg.endswith('.a')))
    assert digest(archive) == info['input_archives'][1]
    manifest = {}
    for mode in range(4):
        name = f'm{mode}'
        src = args.general.resolve()/name
        dest = out/name
        dest.mkdir(exist_ok=True)
        objects = [src/obj for obj in OBJECTS]
        cmd = link.copy()
        pos = next(i for i, arg in enumerate(cmd) if arg.endswith('/parallel_ref.c'))
        cmd[pos:pos+1] = [str(bridge), *map(str,objects)]
        if args.qa:
            cmd.insert(1, '-Wl,-exported_symbol,_signed_native_choice')
        cmd[-1] = str(dest/'retained.dylib')
        subprocess.run(cmd, check=True)
        manifest[name] = dict(cmd=cmd, original=digest(src/'retained.dylib'),
                              shared_objects={p.name:digest(p) for p in objects},
                              balanced=digest(Path(cmd[-1])))
        print(name, manifest[name]['balanced'], cmd[-1], flush=True)
    (out/'signed_native_balanced_build.json').write_text(json.dumps(manifest, indent=2)+'\n')


if __name__ == '__main__':
    main()
