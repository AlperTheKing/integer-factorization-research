"""Add the stock scalar TIFA backend to the pinned complete-factorization driver."""
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "power_decomposition"
OUT = Path("/tmp").resolve() / "factor-power-dispatch" / "stock_tifa"
TIFA = Path("/tmp").resolve() / "tifa104-release052-study" / "stock052"
BINARY = OUT / "driver"


def ident(path):
    return sha256(path.read_bytes()).hexdigest()


def substitute(s, old, new):
    assert s.count(old) == 1, old
    return s.replace(old,new)


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    r=json.loads((OLD/"residue_driver_build.json").read_text())
    original=Path(r["command"][-1]).parent/"driver.c"
    helper=OLD/"residue_driver_search.h"
    assert ident(original)==r["sha256"]["generated_driver.c"] and ident(helper)==r["sha256"][helper.name]
    lib=TIFA/"build/lib/libtifa.a"
    assert ident(lib)=="8f021c9d91c8d80e8f86dbde6031d258242f500bb1a386be13afefaf30195f34"
    flags=TIFA/"build/lib/CMakeFiles/tifa_objects.dir/flags.make"
    assert all(x in flags.read_text() for x in ("-fno-vectorize","-fno-slp-vectorize","-DTIFA_NO_AVX512","-U__ARM_NEON"))
    s=original.read_text()
    decl=('static int use_tifa;\nextern unsigned uniform_tifa_calls, uniform_pari_fallbacks;\n'
          'void uniform_tifa_setup(void);\nlong uniform_tifa_factor(struct entry **, mpz_srcptr, unsigned long);\n')
    s=substitute(s,'#include "residue_driver_search.h"',decl+'#include "backend_search.h"')
    s=substitute(s,'    unsigned jobs = 0;','    uniform_tifa_calls = uniform_pari_fallbacks = 0;\n    unsigned jobs = 0;')
    s=substitute(s,'} else if (method == PARI_FULL || (hybrid && e == 1)) {',
                 '} else if (use_tifa) {\n        len = uniform_tifa_factor(&items, e==1 ? n : base, e);\n    } else if (method == PARI_FULL || (hybrid && e == 1)) {')
    s=substitute(s,'else if (!strcmp(argv[1], "parifull")) method = PARI_FULL;',
                 'else if (!strcmp(argv[1], "tifafull")) { method = PARI_FULL; use_tifa = 1; }\n    else if (!strcmp(argv[1], "parifull")) method = PARI_FULL;')
    s=substitute(s,'if (!strcmp(argv[1], "res1")) search.method = R1;',
                 'if (!strcmp(argv[1], "tifares1")) { search.method = R1; use_tifa = 1; }\n        else if (!strcmp(argv[1], "res1")) search.method = R1;')
    s=substitute(s,'    if (method != PARI_FULL) flint_set_num_threads','    if (use_tifa) uniform_tifa_setup();\n    if (method != PARI_FULL) flint_set_num_threads')
    s=substitute(s,'PRIu64 "\\t%u\\n", attempt, divisor, search_ns, jobs);',
                 'PRIu64 "\\t%u\\t%u\\t%u\\n", attempt, divisor, search_ns, jobs, uniform_tifa_calls, uniform_pari_fallbacks);')
    (OUT/"driver.c").write_text(s)
    t=helper.read_text()
    t=substitute(t,'    if (degree == 1) {','    if (use_tifa) {\n        len = uniform_tifa_factor(out, degree == 1 ? n : base, (unsigned long)degree);\n    } else if (degree == 1) {')
    (OUT/"backend_search.h").write_text(t)
    cmd=r["command"][:]
    cmd[cmd.index(str(original))]=str(OUT/"driver.c")
    cmd[-1]=str(BINARY)
    src=TIFA/"tifa_factor-0.5.2/lib"
    cmd[1:1]=["-I"+str(x) for x in (TIFA/"build",src/"algo/include",src/"utils/include",src/"data/include")]
    pos=cmd.index(str(OUT/"driver.c"))+1
    cmd[pos:pos]=[str(HERE/"tifa_backend.c"),str(lib)]
    subprocess.run(cmd,check=True)
    files=[Path(__file__),HERE/"tifa_backend.c",original,helper,flags,lib,
           src/"algo/src/tifa_factor.c",src/"utils/include/tifa_options.h",OUT/"driver.c",OUT/"backend_search.h",BINARY]
    receipt=dict(command=cmd,stock="TIFA 0.5.2", archive=str(lib),
                 paths={**{str(p):ident(p) for p in files}},driver_hash=ident(BINARY))
    (HERE/"tifa_build.json").write_text(json.dumps(receipt,indent=2)+"\n")
    print(BINARY,ident(BINARY))


if __name__=="__main__":
    main()
