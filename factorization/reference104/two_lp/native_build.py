"""Enable ordinary native 2LP at the selected widths with identical signed geometry."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

HERE = Path(__file__).resolve().parent
BASE = Path('/private/tmp/qs-mainline-rust')
MOUNTS = Path('/private/tmp/qs-twolp')
MODES = ('one', 'two', 'two_small')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def once(source, old, new):
    if source.count(old) != 1:
        raise ValueError(f'Expected exactly one occurrence of {old!r}')
    return source.replace(old, new)


def policy(source, mode):
    if mode not in MODES:
        raise ValueError(mode)
    if mode == 'one':
        return source
    marker = '  p->max_large_primes = policy.max_large_primes;'
    source = once(source, marker, marker + '''
  if (p->bits >= 144 && p->bits <= 192)
    p->max_large_primes = 2;
'''.rstrip())
    if mode == 'two_small':
        marker = '  /* All factor-base primes were removed.  Below pmax^3, neither of two'
        source = once(source, marker, '''  if (valid && ctx->params.bits >= 144 && ctx->params.bits <= 192) {
    uint64_t small_limit = UINT64_C(2) * ctx->largest_fb_prime;
    valid = a <= small_limit || b <= small_limit;
  }
''' + marker)
    return source


def with_checks(source):
    """Instrument only separate debug builds; native congruence checks are enabled."""
    source = once(source, '  uint64_t accepted_two_lp;', '''  uint64_t accepted_two_lp;
  uint64_t native_wide_pairs, native_pair_cycles, native_pair_dependencies;
  unsigned native_current_pair_cycle;
'''.rstrip())
    source = once(source, '  uint32_t lp_packed; /* Only immutable LP originals use packed storage. */',
                  '  uint8_t native_pair_cycle;\n  uint32_t lp_packed; /* Only immutable LP originals use packed storage. */')
    marker = 'static void siqs_store_full(siqs_ctx_t *ctx, siqs_full_relation_t *r) {'
    source = once(source, marker, '''
static void siqs_verify_full_relation(const siqs_ctx_t *, const siqs_full_relation_t *);
''' + marker + '''
  siqs_verify_full_relation(ctx, r);
  r->native_pair_cycle = ctx->native_current_pair_cycle;
'''.rstrip())
    marker = '  siqs_store_full(ctx, full);\n  siqs_journal_full(ctx, edge_count);'
    source = once(source, marker, '''  for (i = 0; i < edge_count; i++) {
    const siqs_raw_relation_t *r = ctx->raw[edges[i]];
    if (r->lp1 > 1 && r->lp2 > 1) {
      ctx->native_current_pair_cycle = 1;
      ctx->native_pair_cycles++;
      break;
    }
  }
''' + marker + '\n  ctx->native_current_pair_cycle = 0;')
    marker = '  if (r->lp3 > 1)\n    ctx->accepted_three_lp++;'
    source = once(source, marker, '''  if (r->lp1 > UINT64_C(2) * ctx->largest_fb_prime &&
      r->lp2 > UINT64_C(2) * ctx->largest_fb_prime)
    ctx->native_wide_pairs++;
''' + marker)
    marker = '  s->unknown += classification == SIQS_DEPENDENCY_UNKNOWN;'
    source = once(source, marker, marker + '''
  if (classification == SIQS_DEPENDENCY_NONTRIVIAL) {
    for (uint32_t i = 0; i < count; i++)
      if (ctx->full[columns[i].orig]->native_pair_cycle) {
        ctx->native_pair_dependencies++;
        break;
      }
  }
'''.rstrip())
    marker = '  siqs_solve_final_batch(ctx);'
    logger = (HERE / 'native_audit.h').read_text()
    return once(source, marker, marker + '\n' + logger)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', type=Path, default=BASE)
    parser.add_argument('--out', type=Path, default=MOUNTS)
    parser.add_argument('--qa', action='store_true')
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    pin = json.loads((args.base / 'rust-build.json').read_text())
    for key, expected in pin['hashes'].items():
        if sha(Path(key)) != expected:
            raise ValueError(f'Rust SIQS input changed at {key}')
    upstream = args.base / 'rust_quarter_sieve.c'
    selector = args.base / 'quarter' / 'librust_quarter.dylib'
    stock = args.base / 'quarter' / 'retained.dylib'
    builds = {}
    for mode in MODES:
        name = ('qa_' if args.qa else '') + mode
        dest = args.out / name
        dest.mkdir(exist_ok=True)
        edit = policy(upstream.read_text(), mode)
        source = dest / 'native_main.c'
        source.write_text(with_checks(edit) if args.qa else edit)
        library = dest / 'retained.dylib'
        shutil.copyfile(selector, dest / selector.name)
        command = None
        if mode == 'one' and not args.qa:
            shutil.copyfile(stock, library)
        else:
            command = pin['commands'][1].copy()
            command[command.index(str(upstream))] = str(source)
            command[command.index(str(selector))] = str(dest / selector.name)
            if args.qa:
                command.insert(1, '-DSIQS_DEBUG')
            command[-1] = str(library)
            subprocess.run(command, check=True)
        builds[name] = dict(source=sha(source), dso=sha(library), selector=sha(selector), command=command)
        print(name, builds[name]['dso'], flush=True)
    report = dict(builds=builds, base_manifest=sha(args.base / 'rust-build.json'),
                  upstream_source=sha(upstream), base_dso=sha(stock), generator=sha(Path(__file__)),
                  qa_instrumentation=sha(HERE / 'native_audit.h'))
    filename = 'native-debug-build.json' if args.qa else 'native-build.json'
    (args.out / filename).write_text(json.dumps(report, indent=2) + '\n')
    (HERE / filename).write_text((args.out / filename).read_text())


if __name__ == '__main__':
    main()
