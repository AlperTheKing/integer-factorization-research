"""Build untouched and score-modified copies of both pinned scalar Kleinjung kernels."""
import argparse
import math
import os
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
PRIMES = [p for p in range(2, 100) if all(p%d for d in range(2, math.isqrt(p)+1))]


def local_weights(p, t):
    """Log moment divided by t at a split or once-ramified odd prime."""
    if t == 0:
        return 2*math.log(p)/(p-1), math.log(p)/p
    z = p**t
    return math.log1p(2*(z-1)/(p-z))/t, math.log1p((z-1)/p)/t


def header():
    rows = []
    for t in (0, .25, .5):
        pairs = [(0, 0)] + [local_weights(p,t) for p in PRIMES[1:]]
        rows.append("{" + ",".join("{%.17g,%.17g}" % pair for pair in pairs) + "}")
    return ("extern unsigned lp_policy, lp_observed;\n"
            "static const double lp_weight[3][25][2] = {\n" + ",\n".join(rows) + "};\n")


def instrument(source, v):
    prefix = "mpqs" if v == 1 else "mpqs3"
    macro = prefix.upper()
    marker = "  qs->complexity=(vmin+log(mpz_get_d(qs->N)))/log(2.);"
    if source.count(marker) != 1 or f"#define {macro}_MULT_NTESTPR    25" not in source:
        raise ValueError("unexpected upstream multiplier implementation")
    # Pomerance's 1/2 log(k) penalty can use the existing log(k)-constant table.
    change = """
  if (lp_policy >= 1 && lp_policy <= 3) {
    double best = -1e100;
    for (unsigned k = 0; k < 8; ++k) {
      if (value[k] >= 1000.0) continue;
      double score = -0.5 * qs->multiplier_cand_log[Nmod8/2][k];
      for (unsigned h = 1; h < 25; ++h) {
        char symbol = qs->multiplier_cand_jacobi[Nmod8/2][k][h];
        if (!symbol) score += lp_weight[lp_policy-1][h][1];
        else if (symbol == jac[h]) score += lp_weight[lp_policy-1][h][0];
      }
      if (score > best) { best = score; j = k; }
    }
  } else if (lp_policy >= 5) {
    unsigned ranked[8], count = 0;
    for (unsigned k = 0; k < 8; ++k) {
      if (value[k] >= 1000.0) continue;
      unsigned pos = count++;
      while (pos && value[k] < value[ranked[pos-1]]) {
        ranked[pos] = ranked[pos-1];
        --pos;
      }
      ranked[pos] = k;
    }
    if (lp_policy-4 < count) j = ranked[lp_policy-4];
  }
  vmin = value[j];
  lp_observed = PREFIX_multiplier_cand[Nmod8/2][j];
"""
    return '#include "moment_weights.h"\n' + source.replace(marker, change.replace("PREFIX",prefix)+marker)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("yafu", "out", "gmp", "flint", "mpfr"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    src, out, gmp, flint, mpfr = (getattr(args,a).resolve() for a in ("yafu","out","gmp","flint","mpfr"))
    if out == src or src in out.parents:
        raise ValueError("build outside the upstream checkout")
    out.mkdir(parents=True, exist_ok=True)
    subprocess.run(["sh",str(HERE.parent/"batch104/build_qs.sh"),str(src),str(out/"stock"),str(gmp/"include")], check=True)
    (out/"moment_weights.h").write_text(header())
    upstream = src/"factor/kmpqs"
    cc = [os.getenv("CC", "cc"), "-std=gnu11", "-O3", "-DNDEBUG", "-DKMPQS_NO_SIMD"]
    cc += ["-I"+str(p) for p in (upstream,src/"arith/limb",src/"ytools",src/"include",
                                   gmp/"include",flint/"include",mpfr/"include")]
    objs = []
    for variant in (1,3):
        name = f"kmpqs{variant}"
        local = out/(name+".c")
        local.write_text(instrument((upstream/local.name).read_text(),variant))
        rename = ["-D"+name+"_"+s+"=lp_"+name+"_"+s for s in ("ctx_new","ctx_free","run","param","row")]
        obj = out/(name+".o")
        subprocess.run(cc+rename+["-c",str(local),"-o",str(obj)],check=True)
        objs.append(str(obj))
    subprocess.run(cc + [str(HERE/"multiplier.c"),*objs,str(out/"stock/libasal_kmpqs.a"),
                         "-L"+str(gmp/"lib"),"-L"+str(flint/"lib"),"-lflint","-lgmp","-lm",
                         "-o",str(out/"multiplier")],check=True)


if __name__ == "__main__":
    main()
