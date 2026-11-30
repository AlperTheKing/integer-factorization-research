"""Extend the resident A4 runner with separate scalar torus and YAFU providers."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "cofactor_strategy"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def change(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f"unexpected base source at {old!r}")
    return text.replace(old, new)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("previous", type=Path, help="built retained-fallback runner directory")
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    previous, out = args.previous.resolve(), args.out.resolve()
    if out in (previous, HERE):
        parser.error("use a separate build directory")
    out.mkdir(exist_ok=True, parents=True)
    manifest = previous / "follow-build.json"
    meta = json.loads(manifest.read_text())
    pins = {Path(k).name: v for k, v in meta["sha256"].items()}
    base = previous / "follow_engine.rs"
    provider = PREVIOUS / "engine_provider.c"
    for path in (base, provider):
        if digest(path) != pins[path.name]:
            raise ValueError(f"base source changed: {path}")
    rust = base.read_text()
    rust = change(rust, "    fn engine_cross_init", """    fn geometry_yafu_init(path: *const c_char);
    fn geometry_yafu(stage: *const c_char, n: *const c_char, f: *mut c_char) -> i32;
    fn engine_cross_init""")
    rust = change(rust, "    Cross,\n    Sieve,", "    Cross,\n    Yafu,\n    Sieve,")
    rust = change(rust, '            "tifa_ec" => Family::Tifa,',
                  '            x if x.starts_with("small") => Family::Yafu,\n'
                  '            x if x.starts_with("neg") => Family::Cross,\n'
                  '            "tifa_ec" => Family::Tifa,')
    rust = change(rust, "        Family::Cross => {", "        Family::Cross | Family::Yafu => {")
    rust = change(rust,
                  "unsafe { engine_cross(s.api_name.as_ptr(), input.text.as_ptr(), out.as_mut_ptr()) }",
                  """unsafe {
                    let invoke = if s.family == Family::Yafu { geometry_yafu } else { engine_cross };
                    invoke(s.api_name.as_ptr(), input.text.as_ptr(), out.as_mut_ptr())
                }""")
    rust = change(rust, "    if plan.uses(Family::Cross) {",
                  """    if plan.uses(Family::Yafu) {
        let path = std::env::var("YAFU_PROBE_LIB").expect("YAFU_PROBE_LIB is required");
        unsafe { geometry_yafu_init(CString::new(path).unwrap().as_ptr()) };
    }
    if plan.uses(Family::Cross) {""")
    rust_src = out / "geometry.rs"
    rust_src.write_text(rust)
    c_src = out / "geometry_provider.c"
    c_src.write_text(provider.read_text() + '''
static int (*yafu_search)(const char *, const char *, char *);
void geometry_yafu_init(const char *path) {
    yafu_search = symbol(library(path), "cross_probe");
}
int geometry_yafu(const char *stage, const char *n, char *factor) {
    return yafu_search(stage, n, factor);
}
''')
    srcs = {"solver_pari.c": HERE.parent / "pairproof/solver_pari.c",
            "solver_native.c": HERE.parent / "pairproof/solver_native.c",
            "engine_provider.c": c_src}
    for name in ("solver_pari.c", "solver_native.c"):
        if digest(srcs[name]) != pins[name]:
            raise ValueError(f"base source changed: {name}")
    commands = []
    for old in meta["commands"][:-1]:
        src = srcs[Path(old[old.index("-c") + 1]).name]
        commands.append([*old[:old.index("-c") + 1], str(src), "-o", str(out/Path(old[-1]).name)])
    link = []
    for word in meta["commands"][-1]:
        if word.endswith("/follow_engine.rs"):
            word = str(rust_src)
        elif word.startswith("-Clink-arg=") and word.endswith(".o"):
            word = "-Clink-arg=" + str(out / Path(word).name)
        link.append(word)
    link[-1] = str(out / "runner")
    commands.append(link)
    for command in commands:
        subprocess.run(command, check=True)
    files = [manifest, base, provider, *srcs.values(), rust_src, Path(__file__), out/"runner"]
    (out / "build.json").write_text(json.dumps({
        "commands": commands, "sha256": {str(p): digest(p) for p in files},
        "rustc": subprocess.check_output(["rustc", "-Vv"], text=True),
    }, indent=2) + "\n")


if __name__ == "__main__":
    main()
