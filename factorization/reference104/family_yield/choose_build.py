"""Mount equal-budget coefficient tournaments over the existing guarded proposal generator."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = Path("/private/tmp/qs-family-yield")
ORIGINAL = Path("/private/tmp/qs-mainline-moment/quarter/src/siqs_choose_inc.c")
ARMS = ("fit8", "alpha8", "tilt8")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def once(src, old, new):
    if src.count(old) != 1:
        raise ValueError(f"Expected one occurrence of {old!r}")
    return src.replace(old, new)


def make_header(text, mode):
    if mode not in ARMS:
        raise ValueError(mode)
    marker = "  uint32_t selected_indices[SIQS_MAX_A_PRIMES];"
    text = once(text, marker, marker + "\n  double tournament_best;")
    gate = """static int tournament_active(const siqs_ctx_t *ctx) {
  return ctx->params.bits >= 198 && ctx->params.bits <= 206 &&
         ctx->params.q_count == 9 && mpz_sgn(ctx->kn) > 0;
}
extern double choose_family_score(const uint32_t *, uint32_t, double, uint32_t);
"""
    anchor = "static uint32_t siqs_A_last_prime(siqs_A_search_t *g,"
    text = once(text, anchor, gate + "\n" + anchor)
    if mode == "tilt8":
        # The target exceeds 64 bits throughout the study interval. The exact
        # proposal guard and target used by the sieve bound remain untouched.
        anchor = "  mpz_cdiv_q(g->wanted, g->target, base);"
        text = once(text, anchor, """  int tilted = tournament_active(g->ctx);
  double nearest = 0.0;
  if (tilted) {
    mpz_mul_ui(g->wanted, g->target, 109135U);
    mpz_mul_ui(g->scratch, base, 100000U);
    mpz_cdiv_q(g->wanted, g->wanted, g->scratch);
  } else {
    mpz_cdiv_q(g->wanted, g->target, base);
  }""")
        anchor = "    if (best == SIQS_NO_INDEX || siqs_A_closer(g, g->candidate, g->best)) {"
        text = once(text, anchor, """    double distance = tilted
      ? fabs(log(mpz_get_d(g->candidate) / mpz_get_d(g->target) / 1.09135)) : 0.0;
    if (best == SIQS_NO_INDEX || (tilted ? distance < nearest :
                                  siqs_A_closer(g, g->candidate, g->best))) {
      nearest = distance;""")
    anchor = "    int improved;\n#if HAVE_UINT128"
    text = once(text, anchor, """    int improved;
    if (tournament_active(ctx)) {
      uint32_t primes[SIQS_MAX_A_PRIMES];
      for (i = 0; i < q; i++) primes[i] = ctx->fb[indices[i]].p;
      double candidate;
#if HAVE_UINT128 && ULONG_MAX > UINT32_MAX
      if (g->native) candidate = (double)g->native_best;
      else
#endif
        candidate = mpz_get_d(g->best);
      double value = choose_family_score(primes, q, candidate / mpz_get_d(g->target), LOCAL_FLAG);
      improved = !*have_best || value < g->tournament_best;
      if (improved) g->tournament_best = value;
    } else
#if HAVE_UINT128""".replace("LOCAL_FLAG", "0U" if mode == "fit8" else "1U"))
    marker = "  for (i = 0; i < SIQS_A_ERROR_LEVELS; i++) {\n    int within;"
    text = once(text, marker, """  if (tournament_active(ctx)) {
    for (i = 1; i < 8; i++) {
      if (!siqs_adaptive_A_candidate(ctx, poly, &have_best)) break;
    }
  } else for (i = 0; i < SIQS_A_ERROR_LEVELS; i++) {
    int within;""")
    return text


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("arms", nargs="*", choices=ARMS)
    args = p.parse_args()
    work = ROOT / "chooser-source"
    work.mkdir(exist_ok=True, parents=True)
    obj = work / "family_score.o"
    cmd = ["rustc", "--edition=2021", "--crate-type=lib", "--emit=obj", "-C", "opt-level=3",
           "-C", "panic=abort", "-C", "target-cpu=generic", "-C", "no-vectorize-loops",
           "-C", "no-vectorize-slp", "-C", "relocation-model=pic", str(HERE / "family_score.rs"),
           "-o", str(obj)]
    subprocess.run(cmd, check=True)
    pins = {"native_chooser": digest(ORIGINAL), "rust": digest(HERE / "family_score.rs"),
            "builder": digest(Path(__file__)), "rust_object": digest(obj), "rust_command":cmd, "arms":{}}
    for mode in args.arms or ARMS:
        dest = ROOT / mode
        header = work / (mode + ".h")
        header.write_text(make_header(ORIGINAL.read_text(), mode))
        command = [sys.executable, "-B", str(HERE / "family_build.py"), "--q", "9",
                   "--dest", str(dest), "--chooser", str(header), "--object", str(obj)]
        subprocess.run(command, check=True)
        pins["arms"][mode] = {"chooser":digest(header), "solver":digest(dest / "retained.dylib"),
                              "command":command}
    (HERE / "choose-build.json").write_text(json.dumps(pins, indent=2)+"\n")


if __name__ == "__main__":
    main()
