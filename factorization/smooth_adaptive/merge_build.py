"""Build the globally merged valuation certificate over the pinned original arithmetic."""
import json
from pathlib import Path
import subprocess

from kernel_build import HERE, OUT, sha


def fragment(source, start, end):
    return source.split(start, 1)[1].split(end, 1)[0]


def attach(source):
    # Include the original prime constants, immutable input scan, exponent
    # saturation/removal, GMP wrappers and per-thread scratch in this build.
    core = source[:source.index("    fn direct(&mut self,")]
    scan = fragment(source, "        let mut score = 0u64;\n", "            if score >= target {")
    scan = scan.replace("if use_interval {", "{").replace("return false;", "return None;")
    core += """    fn gather(&mut self, sec: &Section, primes: &[Prime],
                      odd: &Mpz, exp: &mut [u32]) -> Option<Packet> {
        let mut score = 0u64;
""" + scan + """        }
        Some(Packet { score, inverse, interval })
    }
    fn divide_factors(&mut self, sec: &Section, primes: &[Prime], odd: &Mpz, exp: &[u32]) {
"""
    fallback = fragment(source, "        self.paths[2] += 1;\n", "        true\n    }")
    core += fallback + "    }\n}\n"
    worker = "struct Job {" + fragment(source, "struct Job {", "struct Context {")
    old = """                    let ok = work.work(method, &plan, 2, input, exp);
                    if ok {
                        unsafe { __gmpz_set(job.residual as *mut Mpz, work.rem.p()) }
                    }"""
    assert worker.count(old) == 1
    worker = worker.replace(old, """                    let packet = work.gather(&plan.sections[2], &plan.primes, input, exp);
                    let ok = packet.is_some();
                    if let Some(packet) = packet {
                        unsafe { (job.residual as *mut Packet).write(packet); }
                    }""")
    worker = worker.replace("plan: Arc<Plan>, method: u32", "plan: Arc<Plan>, _method: u32")
    return core + worker + (HERE / "merge_native.rs").read_text()


def main():
    pins = json.loads((HERE / "kernel_build.json").read_text())
    base = OUT / "libsa_kernel.dylib"
    assert sha(base) == pins["sha256"]["kernel"]
    for name in ("kernel.rs", "interval.rs"):
        assert sha(HERE / name) == pins["sha256"][name], name
    src = OUT / "merge-src"
    src.mkdir(parents=True, exist_ok=True)
    main_rs = src / "merged.rs"
    interval_rs = src / "interval.rs"
    main_rs.write_text(attach((HERE / "kernel.rs").read_text()))
    interval_rs.write_text((HERE / "interval.rs").read_text() + "\n" + (HERE / "merge_interval.rs").read_text())
    out = OUT / "libsa_merge.dylib"
    command = [s.replace("libsa_kernel.dylib", "libsa_merge.dylib") for s in pins["command"]]
    command[command.index(str(HERE / "kernel.rs"))] = str(main_rs)
    command[1:1] = ["-A", "dead_code"]
    subprocess.run(command, check=True)
    sources = ("merge_build.py", "merge_native.rs", "merge_interval.rs", "kernel.rs", "interval.rs")
    record = dict(command=command, source={n:sha(HERE/n) for n in sources},
                  generated_sha256={p.name:sha(p) for p in (main_rs,interval_rs)},
                  merged_sha256=sha(out), scalar_delegate_sha256=sha(base),
                  dependencies=pins["sha256"], rustc=pins["rustc"])
    (HERE / "merge_build.json").write_text(json.dumps(record,indent=2)+"\n")
    print(out, record["merged_sha256"])


if __name__ == "__main__":
    main()
