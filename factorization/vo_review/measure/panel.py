import csv
import ctypes as C
import os
import random
from pathlib import Path

HERE = Path(__file__).resolve().parent
lib = C.CDLL(os.environ.get("FLINT_LIB", "/tmp/asal-flint-dev/prefix/lib/libflint.dylib"))
word = C.c_long
for name, args, ret in [
    ("fmpz_set_str", [C.POINTER(word), C.c_char_p, C.c_int], C.c_int),
    ("fmpz_is_prime", [C.POINTER(word)], C.c_int),
    ("fmpz_clear", [C.POINTER(word)], None),
]:
    fn = getattr(lib, name)
    fn.argtypes, fn.restype = args, ret

def prime(rng, bits):
    n = word()
    try:
        while True:
            v = rng.getrandbits(bits) | (1 << (bits - 1)) | 1
            assert lib.fmpz_set_str(C.byref(n), str(v).encode(), 10) == 0
            if lib.fmpz_is_prime(C.byref(n)):
                return v
    finally:
        lib.fmpz_clear(C.byref(n))

def main():
    seen = set()
    for tag, seed in (("first", 0x3cf21109597d06b7), ("second", 0x95b6052bcb81ce7f)):
        rng = random.Random(seed)
        with (HERE / (tag + ".tsv")).open("w") as out:
            w = csv.writer(out, delimiter="\t", lineterminator="\n")
            w.writerow(("bits", "n", "p", "q"))
            for bits in (130, 160, 200):
                count = 0
                while count < 6:
                    p,q = sorted((prime(rng,bits//2),prime(rng,bits//2)))
                    n=p*q
                    if p==q or n.bit_length()!=bits or n in seen:
                        continue
                    seen.add(n)
                    w.writerow((bits,n,p,q))
                    count+=1

if __name__=="__main__": main()
