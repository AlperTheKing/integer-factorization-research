"""Substitute the q²r polynomial iterator into the frozen scalar solver."""
import argparse
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent

def source_for_odd():
    source = (HERE / "family.rs").read_text()
    start = source.index("struct Jobs<'a> {")
    end = source.index("fn mark(", start)
    source = source[:start] + (HERE / "family_odd_body.rs").read_text() + "\n" + source[end:]
    start = source.index("    match s {", source.index("fn family("))
    end = source.index("\n}", start)
    source = source[:start] + '    (s == "negfixed").then_some(Family::Anchored)' + source[end:]
    return source


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="either an executable or a .so/.dylib")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        source = source_for_odd()
        path = Path(tmp) / "family_odd.rs"
        path.write_text(source)
        shared = ["--crate-type", "cdylib"] if args.output.suffix in (".so", ".dylib") else []
        cmd = ["rustc", "--edition=2021", "-C", "opt-level=3", "-C", "target-cpu=generic",
               "-C", "no-vectorize-loops", "-C", "no-vectorize-slp", "-A", "dead_code",
               *shared, str(path), "-o", str(args.output)]
        subprocess.run(cmd, check=True)

if __name__ == "__main__":
    main()
