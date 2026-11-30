"""Overlay a Rust oriented-pair merger on the two relevant stock 0.5.2 objects."""
import json
from pathlib import Path
import shlex
import subprocess
import sys

HERE = Path(__file__).resolve().parent
DISPATCH = HERE.parent / "power_dispatch"
sys.path.insert(0, str(DISPATCH))
from tifa_build import BINARY, OUT, TIFA, ident, substitute

DEST = OUT / "oriented"
LIB = TIFA / "tifa_factor-0.5.2/lib"
PINS = {"bernsteinisms.c":"924bcdcdb1b1ffa4385da2bef8a39d21e3a1df520cea6e3178d1efbb2cdb568c",
        "siqs.c":"5c47926b8c410e68c57c59d232f3890309482c02610d1e0d200a6a2d58413f35"}
EVENTS = "matched duplicate plus minus fallback nonunit stock restored".split()


def adapt_bern(s):
    start = s.index("uint32_t bern_21_rt_pairs_lp_siqs(")
    end = s.index("    return retval;",start) + len("    return retval;\n}")
    body = s[start:end]
    sig = body[:body.index(" {")]
    body = substitute(body, sig, sig.replace("bern_21_rt_pairs_lp_siqs","oriented_bern_siqs")
                      .replace("const mpz_t z)", "const mpz_t z, mpz_srcptr d, int32_t* marks)"))
    body = substitute(body, "            mpz_set(*x, *candidate_x);", """            mpz_set(*x, *candidate_x);
            if (marks != NULL) marks[xi->length] = 0;""")
    body = substitute(body, "                    if (0 == mpz_cmpabs", """                    OR_COUNT(OR_MATCH);
                    if (0 == mpz_cmpabs""")
    body = substitute(body, "                        goto next_candidate;\n                    }\n                    if (0 == mpz_invert",
                      """                        OR_COUNT(OR_DUPLICATE);
                        goto next_candidate;
                    }
                    int32_t sign = 0;
                    if (marks != NULL) {
                        sign = oriented_pair(*x, *candidate_x, found_x, d, nsp_ui);
                        marks[xi->length] = sign * (int32_t)nsp_ui;
                    }
                    if (sign != 0) {
                        OR_COUNT(sign > 0 ? OR_PLUS : OR_MINUS);
#ifdef ORIENTED_CHECK
                        oriented_reference(*x, marks[xi->length], *candidate_x, found_x, d, n);
#endif
                    } else {
                        if (marks != NULL) OR_COUNT(OR_FALLBACK);
                        else OR_COUNT(OR_STOCK);
                    }
                    if (!sign && 0 == mpz_invert""")
    body = substitute(body, "                        goto next_candidate;\n                    }\n                    *matching_a",
                      """                        OR_COUNT(OR_NONUNIT);
                        goto next_candidate;
                    }
                    *matching_a""")
    body = substitute(body, "                    mpz_mul(*x, *candidate_x, found_x);", """                    if (!sign) {
                        mpz_mul(*x, *candidate_x, found_x);
                        mpz_mul(*x, *x, nsp_inv);
                    }""")
    body = substitute(body, "\n                    mpz_mul(*x, *x, nsp_inv);\n", "\n")
    wrapper = sig + """ {
    return oriented_bern_siqs(n,lpt,xi,smooth_yi,a_for_smooth_gx,cand_xi,cand_yi,
                              cand_a,a_values,z,NULL,NULL);
}"""
    return s[:start] + body + "\n" + wrapper + s[end:]


def adapt_siqs(s):
    s = substitute(s,"    bool drop_duplicates;","    bool drop_duplicates;\n    int32_t* oriented_marks;")
    s = substitute(s,"    context->params = params;","    context->params = params;\n    context->oriented_marks = NULL;")
    s = substitute(s,"    context->drop_duplicates = false;","""    if (params->use_large_primes && tifa_threads() == 1) {
        context->oriented_marks = tifa_calloc(context->matrix_nrows, sizeof(int32_t));
    }
    context->drop_duplicates = false;""")
    s = substitute(s,"        free(context->relset);","        free(context->oriented_marks);\n        free(context->relset);")
    s = substitute(s,"    context->matrix_nrows += step;", """    context->matrix_nrows += step;
    if (context->oriented_marks != NULL) {
        context->oriented_marks = tifa_realloc(context->oriented_marks,
                                               (size_t)context->matrix_nrows * sizeof(int32_t));
    }""")
    s = substitute(s,"    drop_duplicate_relations(context, 0);","""    if (context->oriented_marks != NULL) {
        mpz_t inverse;
        mpz_init(inverse);
        for (uint32_t i = 0; i < nrels; ++i) {
            int32_t mark = context->oriented_marks[i];
            if (mark != 0) {
                oriented_restore(context->u->data[i],mark,context->kn,context->n,inverse);
                OR_COUNT(OR_RESTORE);
            }
        }
        mpz_clear(inverse);
        free(context->oriented_marks);
        context->oriented_marks = NULL;
    }
    drop_duplicate_relations(context, 0);""")
    s = substitute(s,"        bern_21_rt_pairs_lp_siqs(", "        oriented_bern_siqs(")
    s = substitute(s,"            context->ptree->data[0]\n        );\n    } else", """            context->ptree->data[0], context->kn, context->oriented_marks
        );
    } else""")
    return s


def diagnostic_driver(s):
    s = substitute(s,"static int use_tifa;", "static int use_tifa;\n_Thread_local uint64_t oriented_events[OR_EVENTS];")
    s = substitute(s,"    unsigned jobs = 0;","    memset(oriented_events,0,sizeof(oriented_events));\n    unsigned jobs = 0;")
    s = substitute(s,'PRIu64 "\\t%u\\t%u\\t%u\\n", attempt','PRIu64 "\\t%u\\t%u\\t%u", attempt')
    return substitute(s,"    mpz_clear(divisor);",'''    for (int i=0;i<OR_EVENTS;i++) printf("\\t%" PRIu64,oriented_events[i]);
    putchar('\\n');
    mpz_clear(divisor);''')


def main():
    DEST.mkdir(parents=True,exist_ok=True)
    receipt = json.loads((DISPATCH/"tifa_build.json").read_text())
    stock = Path(receipt["archive"])
    flags_file = TIFA/"build/lib/CMakeFiles/tifa_objects.dir/flags.make"
    original_driver = OUT/"driver.c"
    for p, digest in receipt["paths"].items():
        assert ident(Path(p)) == digest, p
    rs = HERE/"oriented.rs"
    rust_obj = DEST/"oriented-rust.o"
    commands = []
    def run(cmd):
        subprocess.run(cmd,check=True)
        commands.append(cmd)
    run(["rustc", str(rs),"--edition=2021","--crate-type=lib","--emit=obj","-C","opt-level=3",
         "-C","target-cpu=generic","-C","panic=abort","-C","no-vectorize-loops","-C","no-vectorize-slp","-o",str(rust_obj)])
    flags = {x.split(" = ",1)[0]:shlex.split(x.split(" = ",1)[1]) for x in flags_file.read_text().splitlines() if x.startswith("C_")}
    inputs = [rs,HERE/"oriented.h",Path(__file__),original_driver,flags_file,stock,BINARY,DISPATCH/"tifa_build.json"]
    sources = []
    for src,transform in [(LIB/"algo/src/siqs.c",adapt_siqs),(LIB/"utils/src/bernsteinisms.c",adapt_bern)]:
        assert ident(src)==PINS[src.name]
        out = DEST/src.name
        out.write_text(transform(src.read_text()))
        inputs.extend([src,out])
        sources.append(out)
    for checked in [False, True]:
        tag = "checked" if checked else "driver"
        definitions = ["-DORIENTED_CHECK"] if checked else []
        driver = original_driver
        if checked:
            driver = DEST/"driver_checked.c"
            driver.write_text(diagnostic_driver(original_driver.read_text()))
            inputs.append(driver)
        objects = [rust_obj]
        for src in sources:
            obj = DEST/(src.stem+"-"+tag+".o")
            run(["/usr/bin/clang",*flags["C_INCLUDES"],*flags["C_FLAGS"],*definitions,
                 "-include",str(HERE/"oriented.h"),"-c",str(src),"-o",str(obj)])
            objects.append(obj)
        command = receipt["command"][:]
        if checked:
            command[1:1] = ["-I"+str(OUT),*definitions,"-include",str(HERE/"oriented.h")]
            command[command.index(str(original_driver))] = str(driver)
        pos = command.index(str(stock))
        command[pos:pos] = [str(p) for p in objects]
        command[-1] = str(DEST/tag)
        run(command)
        inputs.extend([*objects,DEST/tag])
    result = dict(commands=commands, events=EVENTS, sha256={str(p):ident(p) for p in inputs})
    (HERE/"oriented_build.json").write_text(json.dumps(result,indent=2)+"\n")
    print(DEST/"driver",ident(DEST/"driver"))


if __name__ == "__main__":
    main()
