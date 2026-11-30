"""Build truncated native EC schedules with a scalar Rust curve-count policy."""
import argparse
import json
import shutil
import subprocess
from pathlib import Path

from shape_budget_build import HERE, ROOT_PRODUCT, compile_objects, digest, replace

ARMS = ('combined', 'short', 'long', 'sieve', 'stock')


def scheduler_code(native):
    src = replace(native, 'static bool run_levels(mpz_t g', 'extern uint32_t prepass_curve_cap(size_t, uint32_t);\nstatic bool run_levels(mpz_t g')
    src = replace(src, 'level_iter_t* const it) {\n    uint32_t k = 0;',
                  'level_iter_t* const it, const uint32_t cap) {\n    uint32_t k = 0;')
    src = replace(src, 'while (next_level(it, schedule, &i)) {\n        const mont_ecm_plan_t* const plan',
                  'while (k < cap && next_level(it, schedule, &i)) {\n        const mont_ecm_plan_t* const plan')
    src = replace(src, 'for (uint32_t j = 0; j < it->curves; j++) {',
                  'const uint32_t count = MIN(it->curves, cap - k);\n        for (uint32_t j = 0; j < count; j++) {')
    src = replace(src, 'true, false);\n    if (tifa_threads()', '''true, false);
    const uint32_t cap = (budget == 0.2 && tifa_threads() == 1)
        ? prepass_curve_cap(mpz_sizeinbase(n, 2), CUT_STRATEGY) : 0;
    if (cap) it.limit = INFINITY;
    if (tifa_threads()''')
    left, right = src.split('bool ecm_schedule_prepass(')
    call = 'return run_levels(g, n, schedule, &it);'
    return (replace(left, call, 'return run_levels(g, n, schedule, &it, UINT32_MAX);')
            + 'bool ecm_schedule_prepass('
            + replace(right, call, 'return run_levels(g, n, schedule, &it, cap ? cap : UINT32_MAX);'))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('wide', 'shape', 'release', 'archive', 'sieve_build', 'out'):
        parser.add_argument(key, type=lambda p: Path(p).resolve())
    a = parser.parse_args()
    assert digest(a.archive) == ROOT_PRODUCT
    a.out.mkdir()
    wide = json.loads((a.wide / 'build.json').read_text())['commands']
    native = a.release / 'tifa_factor-0.5.2/lib/utils/src/ecm_schedule.c'
    obj = 'ecm_schedule.c.o'
    assert subprocess.check_output(['ar', 'p', a.archive, obj]) == subprocess.check_output(
        ['ar', 'p', a.release / 'build/lib/libtifa.a', obj])
    for arm, source in [('combined', a.shape), ('stock', a.shape), ('sieve', a.sieve_build)]:
        shutil.copy2(source / (arm + '.dylib'), a.out / (arm + '.dylib'))
    rust = a.out / 'curve_cut.o'
    subprocess.run(['rustc', '--edition=2021', '--crate-type=lib', '--emit=obj',
                    '-C', 'opt-level=3', '-C', 'panic=abort', '-C', 'no-vectorize-loops',
                    '-C', 'no-vectorize-slp', '-C', 'target-cpu=generic',
                    HERE / 'curve_cut.rs', '-o', rust], check=True)
    code = scheduler_code(native.read_text())
    for mode, name in enumerate(('short', 'long'), start=1):
        work = a.out / name
        patched, = compile_objects(a.release, work, {native.name: code}, ['-DCUT_STRATEGY=' + str(mode)])
        args = list(next(c for c in wide if c[-1].endswith('/combined.dylib')))
        i = next(i for i, s in enumerate(args) if s.endswith('libtifa-root-product.a'))
        args[i:i + 1] = [patched, rust, a.archive]
        args[-1] = a.out / (name + '.dylib')
        subprocess.run(args, check=True)
    driver = (a.shape / 'service.c').read_text()
    old = '{"stock","combined","mainline","curve","unbalanced","flint","pari"}'
    names = '{' + ','.join('"' + s + '"' for s in ARMS) + '}'
    driver = replace(driver, old, names)
    for old, new in [('fixed=7', 'fixed=5'), ('engine>=7', 'engine>=5'), ('int load[7]', 'int load[5]'),
                     ('fixed>=7', 'fixed>=5'), ('factor_fn solve[7]', 'factor_fn solve[5]')]:
        driver = replace(driver, old, new)
    assert driver.count('i<7;') == 2
    service = a.out / 'service.c'
    service.write_text(driver.replace('i<7;', 'i<5;'))
    args = list(next(c for c in wide if c[-1].endswith('/runner')))
    args[next(i for i, s in enumerate(args) if s.endswith('hybrid_range_service.c'))] = service
    args[-1] = a.out / 'runner'
    subprocess.run(args, check=True)
    (a.out / 'empty').mkdir()
    (a.out / 'direct.cfg').write_text('0 0\n')
    files = {k: digest(a.out / (k + '.dylib')) for k in ARMS}
    meta = dict(libs=files, engine=digest(a.out / 'runner'), native=digest(native), upstream=ROOT_PRODUCT,
                source=digest(Path(__file__)), rust=digest(HERE / 'curve_cut.rs'), driver=digest(service))
    (a.out / 'build.json').write_text(json.dumps(meta, indent=2) + '\n')


if __name__ == '__main__':
    main()
