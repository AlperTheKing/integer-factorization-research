"""Prepare a reusable binary primorial table and its read-only native adapter."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import struct
import subprocess
import tempfile
from time import perf_counter_ns
from sequence_build import HERE, PREVIOUS, digest

OUT = Path("/tmp").resolve()/"factor-power-sequence"
TABLE = "primorial-28.limbs"
BINARY = "libmapped_prime." + ("dylib" if platform.system()=="Darwin" else "so")


def file_sha(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda:f.read(1<<20),b""):h.update(block)
    return h.hexdigest()


def build(out):
    original=HERE/"wide_reference.c"
    native=json.loads((HERE/"wide_reference_build.json").read_text())
    if digest(original)!=native["sha256"][original.name]:
        raise ValueError("frozen prefix search logic changed")
    s=original.read_text()
    start=s.index("static unsigned long smallest_prime(")
    stop=s.index("\nint pp_hidden(",start)
    include=out/"mapped_prime_search.inc"
    include.write_text(s[start:stop])
    previous=json.loads((PREVIOUS/"classical_build.json").read_text())
    flags=[s for s in previous["command"] if s.startswith(("-I","-L"))]
    common=["clang","-O3","-std=c11","-Wall","-Wextra","-Werror","-fno-vectorize","-fno-slp-vectorize",
            *flags,"-I"+str(out)]
    sources=[HERE/n for n in ("mapped_prime.c","mapped_prime_table.h","mapped_prime_generate.c")]
    gen=out/"mapped_prime_generate"
    lib=out/BINARY
    commands=[
        [*common,str(sources[2]),"-lgmp","-o",str(gen)],
        [*common,"-dynamiclib" if platform.system()=="Darwin" else "-shared","-fPIC",
         "-DMAPPED_PRIME_FILE="+json.dumps(str(out/TABLE)),str(sources[0]),"-lflint","-lgmp","-lpthread","-o",str(lib)],
    ]
    for cmd in commands:subprocess.run(cmd,check=True)
    files=[Path(__file__),original,*sources,include,gen,lib]
    (HERE/"mapped_prime_build.json").write_text(json.dumps(dict(commands=commands,
        sha256={p.name:digest(p) for p in files},compiler=subprocess.check_output(["clang","--version"],text=True).strip()),
        indent=2)+"\n")
    print(lib,digest(lib))


def generate(out):
    gen=out/"mapped_prime_generate"
    receipt=json.loads((HERE/"mapped_prime_build.json").read_text())
    if digest(gen)!=receipt["sha256"][gen.name]:raise ValueError("generator changed")
    path=out/TABLE
    fd,temp=tempfile.mkstemp(prefix="primorial-28-",suffix=".tmp",dir=out)
    os.close(fd)
    temp=Path(temp)
    try:
        start=perf_counter_ns()
        result=subprocess.run([str(gen),str(temp)],capture_output=True,text=True,check=True)
        wall=perf_counter_ns()-start
        total,peak,user,system=result.stdout.strip().split("\t")
        assert int(total)==temp.stat().st_size
        with temp.open("rb") as stream:
            h=stream.read(200)
        fields=struct.unpack("=8s24Q",h)
        magic,version,marker,bits,limb_bytes,count,file_bytes=fields[:7]
        assert (magic,version,marker,bits,limb_bytes,count,file_bytes)==(
            b"PRIM28M1",1,0x0102030405060708,64,8,6,int(total))
        sizes=fields[7:]
        entries=[dict(limit=sizes[i],offset=sizes[i+1],limbs=sizes[i+2]) for i in range(0,len(sizes),3)]
        expected=json.loads((HERE/"wide_reference_full.json").read_text())["native_prefix_limb_bytes"]
        assert sum(e["limbs"]*8 for e in entries)==expected
        digest_table=file_sha(temp)
        # Preserve frozen external files. A rebuild must reproduce identical contents.
        if path.exists():
            if file_sha(path)!=digest_table:raise ValueError("existing table differs from regenerated data")
        else:
            os.chmod(temp,0o444)
            os.replace(temp,path)
        record=dict(table=str(path),sha256=digest_table,file_bytes=int(total),
                    offline_wall_ns=wall,offline_process_peak_RSS_bytes=int(peak),
                    offline_user_s=float(user),offline_system_s=float(system),
                    generator_sha256=digest(gen),native_order=__import__("sys").byteorder,
                    gmp_limb_bits=64,header_bytes=200,levels=entries)
        (HERE/"mapped_prime_generation.json").write_text(json.dumps(record,indent=2)+"\n")
        print(path,digest_table,total)
    finally:
        temp.unlink(missing_ok=True)


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("action",choices=("build","generate"))
    ap.add_argument("--out",type=Path,default=OUT)
    a=ap.parse_args()
    out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
    (build if a.action=="build" else generate)(out)
