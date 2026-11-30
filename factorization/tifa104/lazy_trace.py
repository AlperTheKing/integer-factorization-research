"""Count initialized ECM plans and actual curve requests in a separate diagnostic run."""
import argparse
import csv
from pathlib import Path
import subprocess
import tempfile
from collections import Counter

from build_variant import compile_objects, link

HERE = Path(__file__).resolve().parent


def main():
    args = argparse.ArgumentParser(description=__doc__)
    for key in ("stock", "flint", "gmp", "mpfr", "panel"):
        args.add_argument(key, type=Path)
    cfg = args.parse_args()
    source = cfg.stock / "tifa_factor-0.5.1/lib/utils/src/ecm_schedule.c"
    bridge = HERE.parent / "hasse104/tifa_driver.c"
    summary = []
    curves = {}
    for policy in ("stock", "defer"):
        with tempfile.TemporaryDirectory() as work:
            out = Path(work)
            body = source.read_text()
            mark = "ecm_schedule_t* alloc_ecm_schedule("
            wrapper = """#include <stdio.h>
static mont_ecm_plan_t *trace_plan(uint32_t b1, uint32_t b2) {
    fprintf(stderr, "plan %u %u\\n", b1, b2);
    return alloc_mont_ecm_plan(b1, b2);
}
#define alloc_mont_ecm_plan trace_plan
"""
            assert body.count(mark) == 1
            body = body.replace(mark, wrapper + mark)
            mark = "            if (mont_ecm_nth_curve(g, n, k++, plan)) {"
            assert body.count(mark) == 1
            body = body.replace(mark, '            fprintf(stderr, "curve %u %u\\n", i, k);\n' + mark)
            if policy == "defer":
                body = body.replace("#define EAGER_FBITS 60", "#define EAGER_FBITS 0")
            objects = compile_objects(cfg.stock, out, {"ecm_schedule.c": body})
            link(cfg.stock, out/"trace", bridge, objects, cfg.flint, cfg.gmp, cfg.mpfr)
            b = subprocess.run([out/"trace"], input=cfg.panel.read_bytes(), cwd=out, capture_output=True, check=True)
            stats = Counter()
            calls = []
            for row in b.stderr.decode().splitlines():
                event, a, b2 = row.split()
                if event == "plan":
                    stats[int(a), int(b2)] += 1
                elif event == "curve":
                    calls.append((int(a),int(b2)))
                else:
                    raise ValueError(event)
            curves[policy]=calls
            verified = list(csv.DictReader(b.stdout.decode().splitlines(),delimiter="\t"))
            assert len(verified)==132 and all(r["fallback"]=="0" for r in verified)
            for (a,b2),count in sorted(stats.items()):
                summary.append((policy, a, b2, count, len(calls)))
    assert curves["stock"]==curves["defer"], "curve order or count changed"
    print("policy","B1","B2","plans_built","panel_curve_requests",sep="\t")
    for row in summary:
        print(*row,sep="\t")


if __name__=="__main__":
    main()
