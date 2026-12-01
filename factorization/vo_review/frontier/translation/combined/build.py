"""Link the verified VO setup kernels inside the original 0.5.2 joined service."""
import argparse
import csv
import ctypes
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shlex
import subprocess

HERE = Path(__file__).resolve().parent
VO_REVIEW = HERE.parents[2]
JOIN = VO_REVIEW / "width130/join"
KERNEL = HERE.parent / "native"


def module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    obj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(path, pin):
    if digest(path) != pin:
        raise ValueError(f"dependency differs: {path}")


def verify(control, candidate):
    with (JOIN/"inputs.tsv").open() as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    if len(rows) != 181 or [int(r["idx"]) for r in rows] != list(range(181)):
        raise ValueError("unexpected index table")
    words = (ctypes.c_uint64*4)*4
    calls = []
    for path in (control, candidate):
        lib = ctypes.CDLL(str(path))
        lib.fixture_call.argtypes = [ctypes.c_uint, ctypes.c_int, ctypes.POINTER(ctypes.c_uint64*4)]
        lib.fixture_call.restype = ctypes.c_int
        lib.fixture_init.restype = ctypes.c_int
        lib.fixture_close.restype = None
        if not lib.fixture_init():
            raise ValueError("context creation failed")
        results = []
        try:
            if lib.fixture_call(len(rows), 0, words()) != 0:
                raise ValueError("fixture guard failed")
            for r in rows:
                data = words()
                count = lib.fixture_call(int(r["idx"]), 0, data)
                pair = tuple(sum(int(x) << (64*j) for j,x in enumerate(v)) for v in data[:count])
                if count != 2 or sorted(pair) != [int(r["p"]),int(r["q"])]:
                    raise ValueError(("wrong factors",path,r["idx"]))
                results.append(pair)
        finally:
            lib.fixture_close()
        calls.append(results)
    if calls[0] != calls[1]:
        raise ValueError("native factor order changed")
    return len(rows)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--old-build",type=Path,required=True,help="output of join/native/release052.py")
    parser.add_argument("--vo",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    original=args.old_build.resolve(); out=args.out.resolve(); vo=args.vo.resolve()
    out.mkdir(parents=True,exist_ok=True)
    pinned=json.loads((JOIN/"native/release052.json").read_text())
    kernel_pins=json.loads((KERNEL/"build.json").read_text())
    native=module(JOIN/"native/build.py","joined_dispatcher")
    arithmetic=module(KERNEL/"build.py","character_arithmetic")
    release=original/"native052"
    build=release/"build"
    src=release/"tifa_factor-0.5.2"
    dispatcher=src/"lib/algo/src/tifa_factor.c"
    source=vo/"vo_siqs208.c"
    control=original/"join052.dylib"
    require(control,pinned["dylibs"][control.name])
    require(JOIN/"inputs.tsv",pinned["sources"]["inputs.tsv"])
    require(original/"fixtures.h",pinned["sources"]["fixtures.h"])
    require(dispatcher,pinned["sources"][dispatcher.name])
    require(JOIN/"native/bridge.c",pinned["bridge_sha256"])
    require(source,pinned["sources"][source.name])
    require(vo/"vo_siqs208.h",kernel_pins["native"]["vo_siqs208.h"])
    oldpins=json.loads((JOIN/"native/build.json").read_text())
    require(native.GMP/"lib/libgmp.dylib",oldpins["sources"]["libgmp.dylib"])
    require(native.CONTROL/"bridge.c",oldpins["sources"]["bridge.c"])
    cmd=shlex.split((build/"lib/CMakeFiles/tifa_shared.dir/link.txt").read_text())
    objects=[s for s in cmd if s.endswith(".o")]
    objhash=hashlib.sha256()
    for obj in objects:
        objhash.update((obj+"\t"+digest(build/"lib"/obj)+"\n").encode())
    if objhash.hexdigest()!=pinned["tifa_object_set"]:
        raise ValueError("0.5.2 native object set changed")
    original_dispatch = out/"join_factor.c"
    original_dispatch.write_text(native.patch_factor(dispatcher.read_text(),cap=False))
    commands=json.loads((build/"compile_commands.json").read_text())
    replaced=native.compile_copy(dispatcher,original_dispatch,out/"join_factor.o",[],commands)
    if replaced not in objects: raise ValueError("dispatcher missing")
    objlist=[str(out/"join_factor.o") if s==replaced else s for s in objects]
    tables=out/"char_tables.rs"
    arithmetic.tables(tables,source.read_text())
    require(tables,kernel_pins["generated_tables"])
    transformed=arithmetic.transform(source.read_text(),"selector_root")
    trailer="\n"+(KERNEL/"fixed.inc").read_text()
    if not transformed.endswith(trailer):
        raise ValueError("arithmetic transform changed its audit suffix")
    (out/"combined.c").write_text(transformed[:-len(trailer)])
    archive=out/"kernel.a"
    subprocess.run(["rustc","--edition=2021","--crate-type","staticlib","-C","opt-level=3",
                    "-C","panic=abort","-C","target-cpu=generic",str(KERNEL/"kernel.rs"),"-o",archive],
                   env=dict(os.environ, CHAR_TABLES=str(tables)),check=True)
    cc=cmd[0]
    subprocess.run([cc,"-O3","-DNDEBUG","-c",f"-I{vo}",out/"combined.c","-o",out/"vo.o"],check=True)
    result=out/"join052_character.dylib"
    inc=[f"-I{original}",f"-I{build}",f"-I{vo}",f"-I{native.GMP}/include",
         *[f"-I{src}/lib/{d}/include" for d in ("algo","utils","data")]]
    subprocess.run([cc,"-O3","-DNDEBUG","-dynamiclib","-install_name",f"@rpath/{result.name}",*inc,
                    JOIN/"native/bridge.c",out/"vo.o",*objlist,archive,native.GMP/"lib/libgmp.dylib",
                    "-lm","-o",result,*[f"-Wl,-exported_symbol,_{s}" for s in ("fixture_init","fixture_close","fixture_call")]],
                    cwd=build/"lib",check=True)
    rows=verify(control,result)
    print(json.dumps(dict(dylib_sha256=digest(result),control_sha256=digest(control),
          input_sha256=digest(JOIN/"inputs.tsv"),tifa_object_set=objhash.hexdigest(),
          exact_output_pairs=rows,invalid_index_rejected=rows,table_sha256=digest(tables),
          rust_source_sha256=digest(KERNEL/"kernel.rs"),effective_vo_source_sha256=digest(out/"combined.c"),
          dispatcher_sha256=digest(original_dispatch),compiler=subprocess.check_output([cc,"--version"],text=True).splitlines()[0],
          rustc=subprocess.check_output(["rustc","--version"],text=True).strip()),indent=2))


if __name__=="__main__": main()
