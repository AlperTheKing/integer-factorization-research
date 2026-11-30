"""Re-link the scalar CADO adapter with independent lazy initialization of the full strategy."""
import argparse
import difflib
import hashlib
import json
import shlex
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BRIDGE = HERE.parent/"cofactor_strategy/facul_bridge.cpp"
BRIDGE_SHA = "7cac6847ebca424bca9ae61f444fd0794b9ec73ae8a8af85aa0aee2dfa363914"
PIN = "692ecb7e62f0f3bdab88ee44cc60b8ded0ea1a1b"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def replace(source, before, after):
    if source.count(before) != 1:
        raise ValueError("patch context differs from frozen bridge")
    return source.replace(before, after)


def modified(source):
    source = replace(source,
        '    // Unpresieved odd cofactors. All proper factors fit within the bound.\n'
        '    facul_strategy_oneside baseline {0, 128, 128, -1, 0};\n', '')
    source = replace(source, 'struct input {', '''
facul_strategy_oneside const & full_strategy() {
    // C++20 block-scope initialization runs once; a failed constructor may retry.
    static facul_strategy_oneside const strategy {0, 128, 128, -1, 0};
    return strategy;
}

struct input {'''.lstrip('\n'))
    source = replace(source, 'extern "C" void *facul_open', '''
extern "C" int facul_prepare_default() noexcept {
    try {
        (void) prepared();
        (void) full_strategy();
        return 0;
    } catch (...) { return -1; }
}

extern "C" void *facul_open'''.lstrip('\n'))
    return replace(source, 'facul(in.n, p.baseline)', 'facul(in.n, full_strategy())')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cado_build", type=Path, help="root with build/, upstream/, original DSO")
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    root, out = args.cado_build.resolve(), args.out.resolve()
    if root == out or root in out.parents:
        parser.error("choose an output directory outside the frozen CADO build")
    if digest(BRIDGE) != BRIDGE_SHA:
        raise ValueError("frozen adapter digest mismatch")
    src = root/"upstream"
    if subprocess.check_output(["git","-C",str(src),"rev-parse","HEAD"],text=True).strip() != PIN:
        raise ValueError("mismatched CADO source")
    subprocess.run(["git","-C",str(src),"diff","--quiet","HEAD"],check=True)
    out.mkdir(parents=True,exist_ok=True)
    original = BRIDGE.read_text()
    patch = modified(original)
    generated = out/"facul_lazy.cpp"
    generated.write_text(patch)
    diff = out/"lazy-source.diff"
    diff.write_text(''.join(difflib.unified_diff(original.splitlines(True), patch.splitlines(True),
                          fromfile="facul_bridge.cpp",tofile="facul_lazy.cpp")))
    build = root/"build"
    database = build/"compile_commands.json"
    entry, = (row for row in json.loads(database.read_bytes()) if row['file'].endswith('/sieve/ecm/testbench.cpp'))
    compiler = shlex.split(entry["command"])
    obj = compiler[compiler.index("-o")+1]
    compiler[compiler.index("-o")+1] = str(out/"facul_lazy.o")
    compiler[compiler.index("-c")+1] = str(generated)
    compiler.insert(1,"-fPIC")
    subprocess.run(compiler,cwd=entry["directory"],check=True)
    linkdir = build/"sieve/ecm"
    link_input = linkdir/"CMakeFiles/testbench.dir/link.txt"
    linker = shlex.split(link_input.read_text())
    linker[linker.index(obj)] = str(out/"facul_lazy.o")
    apple = sys.platform == "darwin"
    name = "libfaculbench.dylib" if apple else "libfaculbench.so"
    result = out/name
    linker[linker.index("-o")+1] = str(result)
    linker.insert(1,"-dynamiclib" if apple else "-shared")
    subprocess.run(linker,cwd=linkdir,check=True)
    objects = [(linkdir/item).resolve() for item in linker if item.endswith((".o",".a"))]
    record = dict(cado=PIN,compile_command=compiler,compile_cwd=entry['directory'],
                  link_command=linker,link_cwd=str(linkdir),
                  sha256={str(p):digest(p) for p in [BRIDGE,HERE/"lazy_build.py",
                          root/name,database,link_input,generated,diff,*objects,result]})
    (out/"lazy-build.json").write_text(json.dumps(record,indent=2)+"\n")
    print(result)


if __name__=="__main__":
    main()
