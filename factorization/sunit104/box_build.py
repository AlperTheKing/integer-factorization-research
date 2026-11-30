"""Link the Rust box scan to the same frozen TIFA bridge used in the lattice experiment."""
import argparse
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    output = parser.parse_args().output.resolve()
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        stage = root / "sunit104"
        stage.mkdir()
        for name in ("arithmetic.c", "build.sh", "reference.c", "box_search.rs"):
            (stage / name).symlink_to(HERE / name)
        (stage / "search.rs").write_bytes((HERE / "box_service.rs").read_bytes())
        (root / "tifa104").symlink_to(HERE.parent / "tifa104", target_is_directory=True)
        subprocess.run(["sh", str(stage / "build.sh"), str(output)], check=True)


if __name__ == "__main__":
    main()
