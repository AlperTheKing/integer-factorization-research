"""Build the cooperative two-worker relation collector without changing the release."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

from hybrid_shape_build import ROOT_PRODUCT, digest, replace
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tifa104"))
from build_variant import compile_objects

DECL = """
#include <stdint.h>
extern uint64_t *join_active_stats(void);
extern void join_submit_worker(void *(*run)(void *), void *argument);
extern void join_finish_worker(void);
"""


def patched(text):
    text = DECL + text
    text = replace(text, '    uint32_t n = tifa_threads();',
                   '    if (join_active_stats()) return 2;\n    uint32_t n = tifa_threads();')
    text = replace(text, '    pthread_mutex_t lock;\n    siqs_context_t* main;',
                   '    pthread_mutex_t lock;\n    uint64_t *join_stats;\n    siqs_context_t* main;')
    text = replace(text, '    shared.main          = context;',
                   '    shared.join_stats = join_active_stats();\n'
                   '    if (shared.join_stats) ++shared.join_stats[0];\n'
                   '    shared.main          = context;')
    text = replace(text, '    uint32_t fills      = 0;', '    uint64_t fills = 0;')
    text = replace(text, '            fill_sieve(ctx->sieve);',
                   '            ++fills;\n            fill_sieve(ctx->sieve);')
    text = replace(text, 'else if (caller && ((++fills & 15) == 0) && tifa_should_stop())',
                   'else if (caller && (sh->join_stats || (fills & 15) == 0) && tifa_should_stop())')
    # The worker-local total is flushed when this particular callback exits.
    text = replace(text, '    return NULL;\n}\n\nstatic void init_worker(',
                   '    if (sh->join_stats) sh->join_stats[caller ? 4 : 5] += fills;\n'
                   '    return NULL;\n}\n\nstatic void init_worker(')
    text = replace(text, '    keep_relations_with_smooth_gx(main);',
                   '    keep_relations_with_smooth_gx(main);\n'
                   '    if (sh->join_stats) sh->join_stats[w->own_sieve ? 7 : 6] +=\n'
                   '        main->smooth_redgx->length - nrels;')
    text = replace(text, '''        workers[t].running = (0 == pthread_create(&workers[t].thread, NULL,
                                                  collect_in_worker,
                                                  &workers[t]));''',
                   '''        if (shared.join_stats) {
            join_submit_worker(collect_in_worker, &workers[t]);
        } else {
            workers[t].running = (0 == pthread_create(&workers[t].thread, NULL,
                                                      collect_in_worker,
                                                      &workers[t]));
        }''')
    return replace(text, '''        if (workers[t].running) {
            pthread_join(workers[t].thread, NULL);''',
                   '''        if (shared.join_stats) {
            join_finish_worker();
        } else if (workers[t].running) {
            pthread_join(workers[t].thread, NULL);''')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("release","package","wide","primary","out"):
        parser.add_argument(key, type=lambda s: Path(s).resolve())
    a = parser.parse_args()
    archive = a.package/"libtifa-root-product.a"
    assert digest(archive) == ROOT_PRODUCT
    assert subprocess.check_output(["ar","p",archive,"siqs.c.o"]) == (a.package/"siqs.c.o").read_bytes()
    a.out.mkdir(exist_ok=True)
    # The already frozen primary object exposes its original schedule, which
    # race_native.c also references. Sharing it keeps identical curve code.
    primary_factor = a.primary/"object/tifa_factor.c.o"
    primary_pin = json.loads((a.primary/"build.json").read_text())
    assert primary_pin["race_native.c"] == digest(HERE/"race_native.c")
    assert primary_pin[archive.name] == digest(archive)
    sources = {"siqs.c":patched((a.package/"siqs.c").read_text())}
    (sieve,) = compile_objects(a.release,a.out/"object",sources)
    commands = json.loads((a.wide/"build.json").read_text())["commands"]
    cmd = next(c.copy() for c in commands if c[-1].endswith("/runner"))
    native = next(c for c in commands if c[-1].endswith("/combined.dylib"))
    includes = [v for v in native if v.startswith("-I")]
    pos = next(i for i,v in enumerate(cmd) if v.endswith("hybrid_range_service.c"))
    output = a.out/"libjoinnative.dylib"
    cmd[pos:pos+2] = ["-dynamiclib","-Wl,-install_name,@rpath/libjoinnative.dylib",
                      "-Wl,-exported_symbol,_race_join_native",*includes,
                      str(HERE/"race_join.c"),str(sieve),str(primary_factor),str(archive)]
    cmd[-1]=str(output)
    subprocess.run(cmd,check=True)
    pins={p.name:digest(p) for p in (Path(__file__), HERE/"race_join.c", HERE/"race_native.c",
                                      archive, a.package/"siqs.c",primary_factor, output)}
    (a.out/"build.json").write_text(json.dumps(pins,indent=2)+"\n")


if __name__=="__main__":
    main()
