"""Post-hoc diagnostic: exercise the published double-prime switch on six fixed fixtures."""
import csv
import gzip
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from bench import BASE, COUNTS, HERE, Worker


def main():
    build, a4, gmp = (Path(p).resolve() for p in sys.argv[1:])
    with (HERE.parent / "inputs.tsv").open() as f:
        fixtures = list(csv.DictReader(f, delimiter="\t"))
    original = (HERE / "worker.rs").read_text()
    needle = "par.r2_exp = 1.5;"
    assert original.count(needle) == 1
    with tempfile.TemporaryDirectory() as temp:
        tmp = Path(temp)
        src = tmp / "worker.rs"
        src.write_text(original.replace(needle, "par.r2_exp = 2.0;"))
        exe = tmp / "worker"
        cmd = ["rustc", "--edition=2021", "-O", src, "-o", exe]
        objects = [build/(name+".o") for name in ("vo_siqs208","ms_bridge","rss","siqs",
                                                  "lanczos","pr32_iter","tinyecm64")]
        for arg in [*objects, a4, gmp/"lib/libgmp.dylib", "-Wl,-rpath,"+str(a4.parent), "-lm"]:
            cmd.extend(["-C", "link-arg="+str(arg)])
        subprocess.run(cmd,env={**os.environ,"VO_FIXTURE_TABLE":str(build/"fixtures.rs")},check=True)
        workers = {arm:Worker(exe,arm) for arm in ("vo","dlp")}
        try:
            for service in workers.values():
                service.call(16, "work")
            with gzip.open(HERE / "check_double.tsv.gz", "wt") as f:
                w = csv.writer(f, delimiter="\t", lineterminator="\n")
                w.writerow(["arm","split",*BASE,*COUNTS])
                for j,i in enumerate((0,8,1,9,2,10)):
                    for arm in (("vo","dlp") if j%2 == 0 else ("dlp","vo")):
                        row = workers[arm].call(i, "work")
                        assert row[1:3] == [fixtures[i]["p"],fixtures[i]["q"]]
                        w.writerow([arm,fixtures[i]["split"],*row])
        finally:
            memory = [worker.finish() for worker in workers.values()]
            (HERE / "check_double_rss.json").write_text(json.dumps(memory,indent=2)+"\n")


if __name__ == "__main__":
    main()
