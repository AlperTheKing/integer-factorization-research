"""Build the common scalar search with each cover and the uncompressed matched control."""
import json
from pathlib import Path
import subprocess
from stride_build import HERE,DEST as ORIGINAL,OUT,ident,substitute

DEST=OUT/"early_primitive"
def main():
    DEST.mkdir(exist_ok=True,parents=True)
    receipt=json.loads((HERE/"stride_build.json").read_text())
    for p,h in receipt["sha256"].items():assert ident(Path(p))==h
    # Compile a child module of the frozen arithmetic implementation without altering its sources.
    root=DEST/"arithmetic.rs"
    root.write_text((HERE/"stride.rs").read_text()+'\n#[path='+json.dumps(str(HERE/"primitive_math_pairs.rs"))+'] mod matching;\n#[path='+json.dumps(str(HERE/"primitive.rs"))+'] mod primitive;\n')
    src=(ORIGINAL/"tifa_factor.c").read_text().replace('#include "stride.h"','#include "cover.h"')
    native=DEST/"factor.c";native.write_text(src)
    header=(HERE/"stride.h").read_text()
    header=header.replace("stride_setup","primitive_setup").replace("stride_clear","primitive_clear")
    header=header.replace("primitive_setup(void)","primitive_setup(unsigned)").replace("=primitive_setup()","=primitive_setup(stride_mode)")
    header=substitute(header,"extern bool stride_factor(const void *,mpz_srcptr,unsigned,mpz_ptr);",
                      "extern bool primitive_factor(const void *,mpz_srcptr,unsigned,mpz_ptr,size_t *);")
    header=substitute(header,'getenv("FACTOR_STRIDE")','getenv("FACTOR_COVER")')
    a=header.index('    if (strcmp(s,"usual")')
    b=header.index('    stride_context=',a)
    header=header[:a]+'''    const char *modes[]={"dense65","denseN","primitive65","primitiveN","scaled65","scaledN","primes65","paired65","paired_short65"};
    for (unsigned i=0;i<sizeof(modes)/sizeof(modes[0]);i++) if (!strcmp(s,modes[i])) stride_mode=i+1;
    if (!stride_mode) exit(2);
'''+header[b:]
    header=substitute(header,"stride_factor(stride_context,n,stride_mode,d)","primitive_factor(stride_context,n,stride_mode,d,NULL)")
    (DEST/"cover.h").write_text(header)
    commands=[];so=DEST/"libcover.dylib"
    cmd=receipt["commands"][0].copy()
    cmd[cmd.index(str(HERE/"stride.rs"))]=str(root)
    cmd[cmd.index("-C",cmd.index("-l")+2)+1]="link-arg=-Wl,-install_name,@loader_path/"+so.name
    cmd[-1]=str(so)
    def run(v):
        subprocess.run(v,check=True);commands.append(v)
    run(cmd)
    cc=receipt["commands"][1].copy()
    cc[cc.index(str(ORIGINAL/"tifa_factor.c"))]=str(native)
    cc[1:1]=["-I"+str(DEST)];cc[-1]=str(DEST/"dispatch.o")
    run(cc)
    link=receipt["commands"][2].copy()
    link[link.index(str(ORIGINAL/"driver.o"))]=cc[-1]
    link[link.index(str(ORIGINAL/"libstride.dylib"))]=str(so)
    link[-1]=str(DEST/"driver");run(link)
    files=[HERE/"stride_build.json",HERE/"primitive.rs",HERE/"primitive_math_pairs.rs",HERE/"primitive_math_degree.json",
           HERE/"primitive_math_degree.py",HERE/"stride.rs",HERE/"stride.h",Path(__file__),
           root,so,native,DEST/"cover.h",DEST/"dispatch.o",DEST/"driver"]
    (HERE/"primitive_build.json").write_text(json.dumps(dict(commands=commands,sha256={str(p):ident(p) for p in files}),indent=2)+"\n")
if __name__=="__main__":main()
