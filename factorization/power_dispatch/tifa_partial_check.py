"""Exercise partial/empty provider statuses without changing the timed binary."""
import json
from pathlib import Path
import subprocess
import tempfile
from bench import A4, RUST
from tifa_build import HERE, BINARY, ident
from tifa_check import validate

STUB = r"""
static ecode_t fixture(mpz_array_t *fac, uint32_array_t *mult, mpz_srcptr n,
                       factoring_mode_t mode, const tifa_options_t *opt)
{
    (void)mode; (void)opt;
    mpz_t p;
    mpz_init(p);
    if (mpz_cmp_ui(n,210)==0) {
        mpz_set_ui(p,2);
        append_mpz_to_array(fac,p); append_uint32_to_array(mult,1);
        mpz_set_ui(p,15);
        append_mpz_to_array(fac,p); append_uint32_to_array(mult,1);
    } else if (mpz_cmp_ui(n,21233988)==0) {
        mpz_set_ui(p,6);
        append_mpz_to_array(fac,p); append_uint32_to_array(mult,2);
    }
    mpz_clear(p);
    return fac->length ? PARTIAL_FACTORIZATION_FOUND : NO_FACTOR_FOUND;
}
"""


def main():
    build=json.loads((HERE/"tifa_build.json").read_text())
    source=HERE/"tifa_backend.c"
    text=source.read_text()
    assert text.count("ecode_t code = tifa_factor(")==1
    text=text.replace("unsigned uniform_tifa_calls",STUB+"\nunsigned uniform_tifa_calls").replace(
        "ecode_t code = tifa_factor(", "ecode_t code = fixture(")
    with tempfile.TemporaryDirectory() as tmp:
        src=Path(tmp)/source.name
        src.write_text(text)
        exe=Path(tmp)/"fixture"
        cmd=build["command"][:]
        cmd[cmd.index(str(source))]=str(src); cmd[-1]=str(exe)
        subprocess.run(cmd,check=True)
        # For 21233988 = 2^2 * 3^4 * 65537 the partial result 6^2 leaves 9*65537.
        # Common factor 3 occurs in both completed pieces and is verified once.
        records=[(210,{2:1,3:1,5:1,7:1},1), (21233988,{2:2,3:4,65537:1},2),
                 (101*103,{101:1,103:1},1), (65537,{65537:1},0)]
        stream="".join(f"{n:x}\n" for n,_,_ in records)
        p=subprocess.run([str(exe),"tifafull","1",str(RUST),str(A4)],input=stream,text=True,
                         capture_output=True,check=True,timeout=10)
        setup,*rows,rss=p.stdout.splitlines()
        assert setup.startswith("setup\t") and rss.startswith("rss\t")
        for line,(n,fac,count) in zip(rows,records,strict=True):
            x=line.split("\t")
            validate(x,",".join(f"{p:x}^{e}" for p,e in sorted(fac.items())),1,n,"tifa")
            assert int(x[14])==count
    assert ident(BINARY)==build["driver_hash"]
    report=dict(mock_requests=len(records),pari_completion_calls=sum(x[2] for x in records),
                A4=sum(len(fac) for _,fac,_ in records),fixture=ident(Path(__file__)),unchanged_formal_driver=ident(BINARY))
    (HERE/"tifa_partial_check.json").write_text(json.dumps(report,indent=2)+"\n")
    print(report)


if __name__=="__main__":main()
