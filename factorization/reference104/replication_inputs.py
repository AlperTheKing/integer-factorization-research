"""Generate the two specified public seeds and certify all prime labels with PARI."""
import csv
import ctypes
from pathlib import Path
import sys

STUDY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDY / "adic104"))
from bench_inputs import generate


def main():
    if len(sys.argv) != 2:
        raise SystemExit("usage: replication_inputs.py LIBPARI")
    rows = generate((107041, 107053))
    numbers = {n for _, _, _, n, _, _ in rows}
    if len(rows) != 132 or len(numbers) != len(rows):
        raise ValueError("unexpected panel size or duplicate product")
    archived = sorted((STUDY / "results").glob("*inputs*.tsv"))
    archived.extend(STUDY / name / "service_inputs.tsv"
                    for name in ("allrelations104", "homogeneous104", "multimult104", "twist104"))
    archived.extend(STUDY / "rust104" / name for name in ("inputs.tsv", "replication_inputs.tsv"))
    for path in archived:
        with path.open() as source:
            old = csv.DictReader((s for s in source if not s.startswith("#")), delimiter="\t")
            if old.fieldnames and "n_hex" in old.fieldnames:
                if any(int(r["n_hex"], 16) in numbers for r in old):
                    raise ValueError(f"prior input in {path.name}")

    lib = ctypes.CDLL(sys.argv[1])
    lib.pari_init.argtypes = [ctypes.c_size_t, ctypes.c_ulong]
    lib.strtoi.argtypes = [ctypes.c_char_p]
    lib.strtoi.restype = ctypes.c_void_p
    lib.isprime.argtypes = [ctypes.c_void_p]
    lib.isprime.restype = ctypes.c_long
    lib.pari_init(16_000_000, 100_000)
    for _, _, bits, n, p, q in rows:
        if not (1 < p < q and p * q == n and n.bit_length() == bits):
            raise ValueError("invalid factor labels")
        if any(lib.isprime(lib.strtoi(str(x).encode())) != 1 for x in (p, q)):
            raise ValueError("PARI failed to certify a label")
    lib.pari_close()
    print("seed", "id", "bits", "n_hex", "p_hex", "q_hex", sep="\t")
    for seed, i, bits, n, p, q in rows:
        print(seed, i, bits, f"{n:x}", f"{p:x}", f"{q:x}", sep="\t")


if __name__ == "__main__":
    main()
