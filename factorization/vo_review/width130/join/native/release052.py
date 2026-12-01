"""Build two supplemental fixture services from the native 0.5.2 release."""
import argparse
import hashlib
import json
from pathlib import Path
import shlex
import subprocess
import tarfile

from build import CONTROL, DIGEST, GMP, HERE, INPUT, VO, compile_copy, digest, patch_factor

ARCHIVE_SHA = "602fc976c0fbb284da3b9274be6487c964e9f769bd5d107864b7e32830d16bca"
CMAKE = Path("/private/tmp/asal-hasse104-tifa-cmake/cmake/data/bin/cmake")
SOURCE_SHA = "41785da1bec66c873dfae0e2339ae059f95b0440a588fa2a82f95e8b2ffca390"
SCHEDULE_SHA = "3b3a7f0f4b034421b50cca14150751ae13bbdd4f9caf11abb1bd6aee05369641"


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--archive", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--cmake", type=Path, default=CMAKE)
    args = p.parse_args()
    out = args.out.resolve()
    release = out / "native052"
    release.mkdir(parents=True, exist_ok=True)
    if digest(args.archive) != ARCHIVE_SHA or digest(INPUT) != DIGEST:
        raise ValueError("sdist or fixed inputs differ")
    primary = json.loads((HERE/"build.json").read_text())
    for f in (out/"fixtures.h", VO/"vo_siqs208.c", VO/"vo_siqs208.h", GMP/"lib/libgmp.dylib", CONTROL/"bridge.c"):
        if digest(f) != primary["sources"][f.name]:
            raise ValueError(f"shared input differs: {f}")
    # Only materialize the exact pinned PyPI sdist into this private build directory.
    with tarfile.open(args.archive) as archive:
        archive.extractall(release, filter="data")
    src = release/"tifa_factor-0.5.2"
    build = release/"build"
    dispatcher = src/"lib/algo/src/tifa_factor.c"
    scheduler = src/"lib/utils/src/ecm_schedule.c"
    if (digest(dispatcher), digest(scheduler)) != (SOURCE_SHA, SCHEDULE_SHA):
        raise ValueError("0.5.2 sources differ")
    args_cmake = ["-G", "Unix Makefiles", "-DCMAKE_C_COMPILER=/usr/bin/clang",
        "-DCMAKE_BUILD_TYPE=Release", "-DCMAKE_C_FLAGS_RELEASE=-O3",
        "-DCMAKE_EXPORT_COMPILE_COMMANDS=ON", "-DTIFA_BUILD_TESTS=OFF", "-DTIFA_BUILD_BENCH=ON",
        "-DTIFA_BUILD_PYTHON=OFF", "-DTIFA_USE_BAKED_TUNING=OFF", "-DTIFA_TUNING_DIR=",
        "-DTIFA_GENERATE_DOXYGEN_DOC=OFF", f"-DGMP_INCDIR={GMP}/include", f"-DGMP_LIBDIR={GMP}/lib"]
    with (release/"build.log").open("w") as log:
        subprocess.run([args.cmake, "-S",src,"-B",build,*args_cmake],stdout=log,stderr=log,check=True)
        subprocess.run([args.cmake,"--build",build,"--parallel","6","--target","tifa_shared"],
                       stdout=log,stderr=log,check=True)
    commands = json.loads((build/"compile_commands.json").read_text())
    link = shlex.split((build/"lib/CMakeFiles/tifa_shared.dir/link.txt").read_text())
    objects = [s for s in link if s.endswith(".o")]
    # Preserve the upstream 0.5.2 budget and target with no level-limit edit.
    code = patch_factor(dispatcher.read_text(), cap=False)
    modified = release/"join_factor.c"
    modified.write_text(code)
    joined = release/"join_factor.o"
    original = compile_copy(dispatcher, modified, joined, [], commands)
    if original not in objects:
        raise ValueError("missing root dispatcher")
    cc = link[0]
    includes = [f"-I{out}", f"-I{build}", f"-I{VO}", f"-I{GMP}/include",
                *[f"-I{src}/lib/{d}/include" for d in ("algo","utils","data")]]
    vo_obj = release/"vo.o"
    subprocess.run([cc,"-O3","-DNDEBUG","-c",VO/"vo_siqs208.c","-o",vo_obj],check=True)
    hashes = {}
    for arm in ("tifa052", "join052"):
        lib = out/(arm+".dylib")
        objlist = [str(joined) if arm == "join052" and s == original else s for s in objects]
        parts = [str(HERE/"bridge.c"), str(vo_obj)] if arm == "join052" else ["-DREF_TIFA", str(CONTROL/"bridge.c")]
        cmd = [cc, "-O3", "-DNDEBUG", "-dynamiclib", "-install_name", f"@rpath/{lib.name}", *includes,
               *parts, *objlist, GMP/"lib/libgmp.dylib", "-lm", "-o",lib,
               *[f"-Wl,-exported_symbol,_{s}" for s in ("fixture_init","fixture_close","fixture_call")]]
        subprocess.run(cmd, cwd=build/"lib", check=True)
        hashes[lib.name] = digest(lib)
    objhash = hashlib.sha256()
    for obj in objects:
        objhash.update((obj+"\t"+digest(build/"lib"/obj)+"\n").encode())
    srcs = {f.name:digest(f) for f in (INPUT, out/"fixtures.h", args.archive, dispatcher,scheduler,
                                       VO/"vo_siqs208.c", build/"lib/libtifa.0.5.2.dylib")}
    print(json.dumps(dict(release="0.5.2", source_url="https://pypi.org/project/tifa-factor/0.5.2/",
                          compiler=subprocess.check_output([cc,"--version"],text=True).splitlines()[0],
                          cmake_args=args_cmake, sources=srcs, bridge_sha256=digest(HERE/"bridge.c"),
                          tifa_object_set=objhash.hexdigest(), dylibs=hashes), indent=2))


if __name__ == "__main__":
    main()
