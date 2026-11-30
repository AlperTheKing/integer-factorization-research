"""Compile a separate Edwards-curve race while preserving the original scalar runner."""
import argparse
import hashlib
import json
import platform
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
PIN = "aa04cda61605377f0bc1ea12c167d45aa9ebe0d0"

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def replace(s, old, new, count=1):
    if s.count(old)!=count:
        raise ValueError(f"unexpected source at {old!r}")
    return s.replace(old,new)

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ("ref","geometry","out"):
        cli.add_argument(name,type=lambda s:Path(s).resolve())
    args=cli.parse_args()
    ref,geo,out=args.ref,args.geometry,args.out
    if out in (ref,geo,HERE):
        cli.error("use a separate output path")
    out.mkdir(parents=True,exist_ok=True)
    guide_ref=ref/"ref-build.json"
    guide_geo=geo/"build.json"
    native=json.loads(guide_ref.read_text())
    engine=json.loads(guide_geo.read_text())
    if native["yafu"]!=PIN: raise ValueError("unexpected YAFU revision")
    src=next(Path(p) for p in native["sha256"] if p.endswith("/tinyecm_edw.c"))
    old_rust=geo/"geometry.rs"
    for p,h in ((src,native["sha256"][str(src)]),(old_rust,engine["sha256"][str(old_rust)]),
                (geo/"runner",engine["sha256"][str(geo/"runner")])):
        if digest(p)!=h: raise ValueError(f"frozen source changed: {p}")
    root=src.parents[2]
    if subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()!=PIN:
        raise ValueError("YAFU checkout differs")
    subprocess.run(["git","-C",str(root),"diff","--quiet","HEAD"],check=True)
    source=src.read_text(encoding="latin1")
    source=source[:source.index("\nstatic void tedw_curve_by_id(")]
    source=replace(source,"const tedw_ctx *c, tedw_src *src, int *stage)","const tedw_ctx *c, tedw_src *src, int *stage, int (*stop)(void *), void *arg)")
    source=replace(source,"        tedw_next_curve(src, &cv, c);",
                   "        if (stop && stop(arg)) return -2;\n        tedw_next_curve(src, &cv, c);")
    source=replace(source,"int getfactor_tecm_edw(mpz_t n, mpz_t f, int target_bits, uint64_t *pran)",
                   "int edwards_cancellable(mpz_t n, mpz_t f, int target_bits, uint64_t *pran, int (*stop)(void *), void *arg)")
    source=replace(source,"&ctx, &src, &stage)", "&ctx, &src, &stage, stop, arg)",7)
    # In upstream the two fast branches translate any nonzero result to 1.
    # Preserve their return value, including the new private cancellation code.
    for b in [70,125]:
        before=f"if (tedw_curves(n, f, {b}, 25 * {b}, 1, &ctx, &src, &stage, stop, arg)) return 1;"
        after=f"if ((found = tedw_curves(n, f, {b}, 25 * {b}, 1, &ctx, &src, &stage, stop, arg)) != 0) return found;"
        source=replace(source,before,after)
    adapted=out/"edwards_cancellable.c"
    adapted.write_text(source,encoding="latin1")
    cc=next(cmd for cmd in native["commands"] if str(src) in cmd)
    prefix=cc[:cc.index("-c")]
    command=[]
    objs=[]
    for unit in (adapted,HERE/"race_bridge.c"):
        obj=out/(unit.stem+".o")
        command.append([*prefix,"-c",str(unit),"-o",str(obj)])
        objs.append(str(obj))
    apple=platform.system()=="Darwin"
    lib=out/("libedwardsrace.dylib" if apple else "libedwardsrace.so")
    ld=native["commands"][-1]
    gmplib=next(s for s in ld if s.startswith("-L"))
    layout=["-dynamiclib",f"-Wl,-install_name,@rpath/{lib.name}"] if apple else ["-shared",f"-Wl,-soname,{lib.name}"]
    command.append(["clang",*layout,*objs,gmplib,"-lgmp","-o",str(lib)])
    rust=old_rust.read_text()
    rust=replace(rust,'extern "C" {\n    fn solver_init', 'extern "C" {\n    fn race_edwards(n: *const c_char, f: *mut c_char, stop: Stop, ctx: *mut c_void) -> i32;\n    fn solver_init')
    rust=replace(rust,"    Tifa,\n","    Tifa,\n    Edwards,\n")
    rust=replace(rust,'            "tifa_ec" => Family::Tifa,','            "edwards_ec" => Family::Edwards,\n            "tifa_ec" => Family::Tifa,')
    rust=replace(rust,"        Family::Tifa => return native_probe(input, race_ecm),","        Family::Edwards => return native_probe(input, race_edwards),\n        Family::Tifa => return native_probe(input, race_ecm),")
    rust=replace(rust,'("race" | "switch", 1) => Schedule::All(vec![Stage::new("tifa_ec")])',
                 '("race" | "switch", 1) => Schedule::All(vec![Stage::new("edwards_ec")])')
    rust_src=out/"race_runner.rs"
    rust_src.write_text(rust)
    # Recreate provider objects from the recorded commands; the separate build
    # does not depend on unrecorded .o files left over in the original directory.
    rebuild=[]
    for prev in engine["commands"][:-1]:
        ccsrc=Path(prev[prev.index("-c")+1])
        if digest(ccsrc)!=engine["sha256"][str(ccsrc)]: raise ValueError(f"source changed: {ccsrc}")
        output=out/Path(prev[-1]).name
        command.append([*prev[:-1],str(output)])
        rebuild.append(ccsrc)
    prev=engine["commands"][-1]
    link=[str(rust_src) if s==str(old_rust) else "-Clink-arg="+str(out/Path(s).name) if s.startswith("-Clink-arg=") and s.endswith(".o") else s for s in prev]
    pos=link.index("-o")
    link[pos:pos]=["-L",f"native={out}","-l","dylib=edwardsrace",f"-Clink-arg=-Wl,-rpath,{out}"]
    link[-1]=str(out/"runner")
    command.append(link)
    for cmd in command: subprocess.run(cmd,check=True)
    files=[guide_ref,guide_geo,ref/("libref.dylib" if apple else "libref.so"),geo/"runner",src,adapted,old_rust,rust_src,
           HERE/"race_bridge.c",Path(__file__),*rebuild,lib,out/"runner"]
    record=dict(yafu=PIN,commands=command,compiler=engine["rustc"],sha256={str(p):digest(p) for p in files})
    (out/"race-build.json").write_text(json.dumps(record,indent=2)+"\n")
    print(out/"runner")

if __name__=="__main__":
    main()
