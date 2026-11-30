"""Build matched native baselines from the archived source with the shared U32 output ABI."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
ORIGINAL = HERE.parent / "smooth"
DEFAULT_OUT = Path("/private/tmp/smooth-adaptive")
DEFAULT_FLINT = Path("/private/tmp/asal-flint-dev/prefix")
DEFAULT_GMP = Path("/opt/homebrew/opt/gmp")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def once(source, old, new):
    if source.count(old) != 1:
        raise ValueError(f"Expected one archived source match for {old!r}")
    return source.replace(old, new)


def adapt(name):
    source = (ORIGINAL / name).read_text().replace("uint16_t", "uint32_t").replace(
        "UINT16_MAX", "UINT32_MAX")
    if name == "pilot.c":
        # Let the caller own the native output vector, with no timed copy.
        source = source.replace("Factors *f)", "uint32_t f[])").replace("f->exp[", "f[")
    if name == "limb.c":
        source = once(source, "void limb_factor(uint32_t exp[168], mpz_t residual, const mpz_t input)",
                      "void limb_factor_range(uint32_t exp[168], mpz_t residual, const mpz_t input, "
                      "unsigned shard, unsigned parts)")
        source = once(source, "mp_bitcnt_t twos = mpz_scan1(input, 0);",
                      "mp_bitcnt_t twos = shard == 0 ? mpz_scan1(input, 0) : 0;")
        source = once(source, "for (unsigned k = 0; k < block_count &&",
                      "unsigned begin = shard*block_count/parts, end = (shard+1)*block_count/parts;\n"
                      "    for (unsigned k = begin; k < end &&")
    if name == "support.c":
        source = once(source, "static mpz_t quotient;", "")
        source = once(source, "    mpz_init(quotient);", "")
        source = once(source, "void support_clear(void) { mpz_clear(quotient); }", "")
        source = once(source, "void support_factor(", "void support_factor_range(")
        source = once(source, "int inverse_mode)", "int inverse_mode, mpz_ptr quotient, "
                      "unsigned shard, unsigned parts)")
        source = once(source, "mp_bitcnt_t twos = mpz_scan1(input, 0);",
                      "mp_bitcnt_t twos = shard == 0 ? mpz_scan1(input, 0) : 0;")
        source = once(source, "unsigned total = COUNT - 1;",
                      "unsigned first = 1 + shard*(COUNT-1)/parts;\n"
                      "    unsigned total = 1 + (shard+1)*(COUNT-1)/parts - first;")
        source = once(source, "(unsigned char)(i + 1)", "(unsigned char)(i + first)")
    return source


def build(out, flint, gmp):
    src = out / "ref-src"
    src.mkdir(parents=True, exist_ok=True)
    originals = {}
    generated = {}
    for name in ("pilot.c", "limb.c", "tree.h", "tree.c", "support.c"):
        originals[name] = sha(ORIGINAL/name)
        destination = src/name
        destination.write_text(adapt(name))
        generated[name] = sha(destination)
    # The full FLINT visitor needs no block tables; bounded FLINT calls only
    # need a read-only map from an output prime to its required vector slot.
    primes = [p for p in range(2,998) if all(p % q for q in range(2,int(p**0.5)+1))]
    assert len(primes)==168 and primes[-1]==997
    table = src/"ref_prime_index.h"
    indices = ", ".join(f"[{p}]={i+1}" for i,p in enumerate(primes))
    table.write_text(f"static const unsigned char ref_prime_id[998] = {{{indices}}};\n")
    generated[table.name] = sha(table)
    output = out / "libsa_ref.dylib"
    cmd = ["clang", "-std=c11", "-O3", "-fno-vectorize", "-fno-slp-vectorize", "-fPIC",
           "-dynamiclib", "-Wall", "-Wextra", "-Wno-unused-function",
           "-Wl,-install_name,@rpath/libsa_ref.dylib", "-I"+str(src), "-I"+str(flint/"include"),
           "-I"+str(gmp/"include"), str(HERE/"ref_native.c"),
           *(str(src/name) for name in ("limb.c", "tree.c", "support.c")),
           "-L"+str(flint/"lib"), "-L"+str(gmp/"lib"), "-lflint", "-lgmp", "-lpthread", "-o", str(output)]
    subprocess.run(cmd, check=True)
    manifest = dict(archived=originals, generated=generated, wrapper=sha(HERE/"ref_native.c"),
                    builder=sha(Path(__file__)), command=cmd,binary=sha(output),
                    flint=sha((flint/"lib/libflint.dylib").resolve(strict=True)),
                    gmp=sha((gmp/"lib/libgmp.dylib").resolve(strict=True)))
    (HERE/"ref_build.json").write_text(json.dumps(manifest,indent=2)+"\n")
    return output


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,default=DEFAULT_OUT)
    parser.add_argument("--flint",type=Path,default=DEFAULT_FLINT)
    parser.add_argument("--gmp",type=Path,default=DEFAULT_GMP)
    args=parser.parse_args()
    print(build(args.out,args.flint,args.gmp))
