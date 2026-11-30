"""Build and test the generic scalar Rust family-root initializer."""
import hashlib
import json
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
OUT = Path("/private/tmp/qs-family-yield/root-kernel")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    src = HERE / "root_table.rs"
    binary = OUT / "libfamily_roots.dylib"
    common = ["rustc", "--edition=2021", "-C", "opt-level=3", "-C", "target-cpu=generic",
              "-C", "no-vectorize-loops", "-C", "no-vectorize-slp"]
    build = [*common, "--crate-type=cdylib", "-C", "panic=abort", "-C", "relocation-model=pic",
             "-C", "link-arg=-Wl,-install_name,@loader_path/libfamily_roots.dylib", str(src), "-o", str(binary)]
    tests = [*common, "--test", str(src), "-o", str(OUT / "root_tests")]
    subprocess.run(build, check=True)
    subprocess.run(tests, check=True)
    subprocess.run([tests[-1], "--test-threads=1"], check=True)
    record = dict(source=digest(src), builder=digest(Path(__file__)), binary=digest(binary),
                  build=build, tests=tests, rustc=subprocess.check_output(["rustc", "-V"], text=True).strip())
    (HERE / "root-kernel-build.json").write_text(json.dumps(record, indent=2) + "\n")


if __name__ == "__main__":
    main()
