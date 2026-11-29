"""Build untimed, first-attempt native traces of ranked classical MPQS multipliers."""
import argparse
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parent/"adic104"))
from oracle_build import observed, once, header


def ranked(source, variant):
    """Add classical ranks after lp104.instrument; set lp_policy=1 and mm_rank=1..8."""
    name = "mpqs" if variant == 1 else "mpqs3"
    source = once(source, "    double best = -1e100;", """
    double scores[8];
    unsigned order[8];
    mm_count = 0;""")
    source = once(source, "      if (score > best) { best = score; j = k; }", """
      unsigned pos = mm_count++;
      while (pos && score > scores[pos-1]) {
        scores[pos] = scores[pos-1];
        order[pos] = order[pos-1];
        --pos;
      }
      scores[pos] = score;
      order[pos] = k;""")
    source = once(source, "  } else if (lp_policy >= 5)", """
    if (!mm_rank || mm_rank > mm_count) {
      qs->multiplier = lp_observed = 0;
      return;
    }
    j = order[mm_rank-1];
  } else if (lp_policy >= 5)""")
    needle = f"  {name}_choose_multiplier(qs);\n  {name}_choose_parameter(qs, retry);"
    source = once(source, needle, f"  {name}_choose_multiplier(qs);\n"
                  f"  if (!qs->multiplier) return -70;\n  {name}_choose_parameter(qs, retry);")
    return "extern unsigned mm_rank, mm_count;\n" + source


def trace_kernel(source, variant):
    name = "mpqs" if variant == 1 else "mpqs3"
    text = ranked(observed(source, variant), variant)
    needle = f"    if (!{name}_next_pol(qs))"
    text = once(text, needle, "    if (trace_count() >= 128) return -71;\n" + needle)
    for retry in (1, 2 if variant==1 else 3):
        text = once(text, f"  if (err==-4) err={name}_factor0(qs, N,max_bits,factors,{retry});", "")
    return "extern unsigned trace_count(void);\n" + text


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("yafu", "output", "gmp"):
        parser.add_argument(arg, type=Path)
    opts = parser.parse_args()
    src, out, gmp = [getattr(opts,x).resolve() for x in ("yafu","output","gmp")]
    if src==out or src in out.parents:
        raise ValueError("build outside upstream checkout")
    out.mkdir(parents=True, exist_ok=True)
    subprocess.run(["sh", str(HERE.parent/"batch104/build_qs.sh"), str(src), str(out/"stock"),
                    str(gmp/"include")], check=True)
    (out/"moment_weights.h").write_text(header())
    flags = [os.getenv("CC","cc"), "-std=gnu11", "-O3", "-DNDEBUG", "-DKMPQS_NO_SIMD"]
    flags.extend("-I"+str(d) for d in (HERE.parent/"adic104", src/"factor/kmpqs", src/"arith/limb",
                                       src/"include", src/"ytools", gmp/"include"))
    objects = []
    for v in (1,3):
        path = out/f"kmpqs{v}.c"
        path.write_text(trace_kernel((src/"factor/kmpqs"/path.name).read_text(),v))
        obj = path.with_suffix(".o")
        subprocess.run(flags+["-c",str(path),"-o",str(obj)],check=True)
        objects.append(str(obj))
    driver = out/"driver.c"
    original = (HERE.parent/"allrelations104/trace_observer.c").read_text()
    driver.write_text(original[:original.index("int main(void)")] + (HERE/"trace_driver.inc").read_text())
    subprocess.run(flags+[str(driver), *objects, str(out/"stock/libasal_kmpqs.a"),
                          "-L"+str(gmp/"lib"), "-lgmp", "-lm", "-o", str(out/"trace")],check=True)
