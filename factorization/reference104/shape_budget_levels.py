"""Ask the released single-thread TIFA iterator which curve levels fit each budget."""
import argparse
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from shape_budget_build import BUDGETS, compile_objects


PROBE = """
int main(int argc, char **argv) {
    const unsigned int widths[] = {96, 112, 128};
    ecm_schedule_t schedule = {.nlevels = NLEVELS};
    puts("bits\tbudget\tmax_curves\tmax_B1");
    for (size_t i = 0; i < sizeof(widths) / sizeof(widths[0]); i++) {
        mpz_t n;
        mpz_init_set_ui(n, 0);
        mpz_setbit(n, widths[i] - 1);
        for (int j = 1; j < argc; j++) {
            level_iter_t it;
            const double budget = strtod(argv[j], NULL);
            init_level_iter(&it, n, 0, MIN(widths[i] / 2.0, 60.0),
                            budget, true, false);
            uint32_t level, curves = 0, max_b1 = 0;
            while (next_level(&it, &schedule, &level)) {
                curves += it.curves;
                max_b1 = levels[level].b1;
            }
            printf("%u\\t%.9f\\t%u\\t%u\\n", widths[i], budget, curves, max_b1);
        }
        mpz_clear(n);
    }
}
"""


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("tifa_release", type=lambda s: Path(s).resolve())
    cli.add_argument("gmp_prefix", type=lambda s: Path(s).resolve())
    args = cli.parse_args()
    release = args.tifa_release
    src = release / "tifa_factor-0.5.2/lib/utils/src/ecm_schedule.c"
    with TemporaryDirectory(prefix="ecm-levels-") as tmp:
        work = Path(tmp)
        obj, = compile_objects(release, work, {src.name: src.read_text() + PROBE})
        exe = work / "levels"
        subprocess.run(["clang", obj, release / "build/lib/libtifa.a",
                        "-L" + str(args.gmp_prefix / "lib"), "-lgmp", "-pthread",
                        "-lm", "-o", exe], check=True)
        subprocess.run([exe, *BUDGETS.values()], check=True)


if __name__ == "__main__":
    main()
