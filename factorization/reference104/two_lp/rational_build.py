"""Build the bounded Rust splitter and two variants of the native reporting threshold."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess

from native_build import MOUNTS, once, sha

HERE = Path(__file__).resolve().parent


def adapt(source, name):
    if name == "rational":
        source = once(source, "  uint64_t split_ecm;", "  uint64_t split_rational;\n  uint64_t split_ecm;")
        before = "  if (!success) {\n    uint64_t f = tinyecm64(n, 0);"
        return once(source, before, """  if (!success && ctx->params.bits >= 144 && ctx->params.bits <= 192 &&
      ctx->params.max_large_primes == 2) {
    extern uint64_t rational_split(uint64_t, uint32_t);
    uint64_t f = rational_split(n, ctx->largest_fb_prime);
    if (f > 1 && f < n && n % f == 0) {
      a = f;
      b = n / f;
      success = 1;
      method_counter = &ctx->split_rational;
    }
  }
""" + before)
    limit = "bound = (double)p->large_prime_bound;" if name in ("narrow","coarse_one") else """
    const double P = (double)ctx->largest_fb_prime;
    bound = fmin(bound, 2.0 * P * P);"""
    source = once(source, "  double tlp_smooth_bound;", "  double discovery_bound;\n  double tlp_smooth_bound;")
    marker = ("  p->sieve_hit_bound = p->sieve_hit_bound_nominal;\n"
              "  if (p->sieve_hit_bound < p->sieve_hit_residual_multiplier")
    source = once(source, marker, """  double bound = (double)p->smooth_bound;
  if (p->bits >= 144 && p->bits <= 192 && p->max_large_primes == 2) {
    """ + limit + """
  }
  p->discovery_bound = bound;
""" + marker)
    source = source.replace("p->sieve_hit_residual_multiplier * (double)p->smooth_bound",
                            "p->sieve_hit_residual_multiplier * p->discovery_bound")
    if name == "coarse_one":
        return source
    return once(source, "? ctx->params.tlp_smooth_bound : (double)ctx->params.smooth_bound);",
                "? ctx->params.tlp_smooth_bound : ctx->params.discovery_bound);")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, default=MOUNTS)
    args = ap.parse_args()
    root = args.out.resolve()
    rust = ["rustc","--edition=2021","-C","opt-level=3","-C","target-cpu=generic",
            "-C","no-vectorize-loops","-C","no-vectorize-slp","-C","panic=abort"]
    obj = root/"rational.o"
    subprocess.run([*rust,"--crate-type=lib","--emit=obj",str(HERE/"rational.rs"),"-o",str(obj)],check=True)
    base = json.loads((root/"native-build.json").read_text())["builds"]["two"]
    template = root/"two/native_main.c"
    scorer = root/"two/librust_quarter.dylib"
    assert sha(template) == base["source"] and sha(scorer) == base["selector"]
    pins = {}
    for name in ("rational","narrow","cap2","coarse_one"):
        directory = root/name
        directory.mkdir(exist_ok=True)
        src = directory/"experiment.c"
        src.write_text(adapt(template.read_text(),name))
        lib = directory/"retained.dylib"
        copied = directory/scorer.name
        shutil.copyfile(scorer,copied)
        command = base["command"].copy()
        command[command.index(str(template))] = str(src)
        command[command.index(str(scorer))] = str(copied)
        if name=="rational":
            command.insert(command.index(str(src))+1,str(obj))
        command[-1] = str(lib)
        subprocess.run(command,check=True)
        pins[name] = dict(dso=sha(lib),source=sha(src),command=command)
    (HERE/"rational-build.json").write_text(json.dumps(dict(
        variants=pins, template=sha(template), rust=sha(HERE/"rational.rs"),
        rust_options=rust, object=sha(obj), builder=sha(Path(__file__))),indent=2)+"\n")


if __name__ == "__main__":
    main()
