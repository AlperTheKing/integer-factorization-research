"""Build unmodified Yamaquasi Auto and an AArch64 portable-backend control."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import tomllib

HERE = Path(__file__).resolve().parent
REVISION = "dd5868b72079cff56db12672eb454fead6c4ef55"
LOCK = "cd5b2440c5f64ad33b33592dbb604c16e58feecddf6c6a3ec337afe9accce60b"
WIDE = "0ce5da8ecb62bcd8ec8b7ea19f69a51275e91299be594ea5cc6ef7819e16cd03"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def packages(lock):
    result = {}
    for package in tomllib.loads(lock.read_text())["package"]:
        package = package.copy()
        if package["name"] == "wide":
            package.pop("source", None)
            package.pop("checksum", None)
        result[(package["name"], package["version"])] = package
    return result


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "cargo_home", "flint", "output"):
        cli.add_argument(name, type=lambda s: Path(s).resolve())
    a = cli.parse_args()
    if platform.machine().lower() not in ("arm64", "aarch64"):
        cli.error("the portable-backend override has been audited only for AArch64")
    revision = subprocess.check_output(["git", "-C", a.source, "rev-parse", "HEAD"], text=True).strip()
    dirty = subprocess.check_output(["git", "-C", a.source, "status", "--porcelain"], text=True)
    assert revision == REVISION and not dirty and digest(a.source / "Cargo.lock") == LOCK
    a.output.mkdir(parents=True, exist_ok=True)
    flags = f"-C target-cpu=generic -C no-vectorize-loops -C no-vectorize-slp -L native={a.flint / 'lib'}"
    env = dict(os.environ, CARGO_HOME=str(a.cargo_home), CARGO_TARGET_DIR=str(a.output / "target"),
               RUSTFLAGS=flags)
    variants = {}
    for mode in ("upstream", "portable"):
        root = a.output / mode
        root.mkdir()
        with subprocess.Popen(["git", "-C", a.source, "archive", revision], stdout=subprocess.PIPE) as archive:
            subprocess.run(["tar", "-xf", "-", "-C", root], stdin=archive.stdout, check=True)
            assert archive.wait() == 0
        shutil.copyfile(HERE / "rustlib.rs", root / "src/bin/rustlib.rs")
        if mode == "portable":
            crate, = (a.cargo_home / "registry/cache").glob("*/wide-0.7.33.crate")
            assert digest(crate) == WIDE
            vendor = a.output / "wide-0.7.33"
            subprocess.run(["tar", "-xf", crate, "-C", a.output], check=True)
            changes = {}
            for file in sorted((vendor / "src").rglob("*.rs")):
                body = file.read_text()
                body, count = re.subn(r'target_feature\s*=\s*"neon"', "any()", body)
                if count:
                    file.write_text(body)
                    changes[str(file.relative_to(vendor))] = count
            assert changes
            with (root / "Cargo.toml").open("a") as f:
                f.write('\n[patch.crates-io]\nwide = { path = "../wide-0.7.33" }\n')
            subprocess.run(["cargo", "update", "--offline", "-p", "wide@0.7.33"],
                           cwd=root, env=env, check=True)
            assert packages(root / "Cargo.lock") == packages(a.source / "Cargo.lock")
        subprocess.run(["cargo", "build", "--release", "--locked", "--offline", "-j1", "--bin", "rustlib"],
                       cwd=root, env=env, check=True)
        exe = a.output / ("yama-" + mode)
        shutil.copy2(a.output / "target/release/rustlib", exe)
        variants[mode] = digest(exe)
    meta = dict(revision=revision, cargo_lock_sha256=LOCK, wide_crate_sha256=WIDE,
                wrapper_sha256=digest(HERE / "rustlib.rs"), rustflags=flags, binaries=variants,
                rustc=subprocess.check_output(["rustc", "-Vv"], text=True), portable_guards=changes)
    (a.output / "build.json").write_text(json.dumps(meta, indent=2) + "\n")


if __name__ == "__main__":
    main()
