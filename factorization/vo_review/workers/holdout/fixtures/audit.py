"""Prove the labels and check the seed commit's archived input tables."""
import csv
import ctypes
import gzip
from hashlib import sha256
import io
import json
import math
from pathlib import Path
import re
import subprocess
import sys

from generate import HEAD, HERE, SEEDS, VO, emit
from panel import lib, word


def public_data(repo):
    root = ["git", "-C", str(repo)]
    trees = subprocess.check_output(root + ["ls-tree", "-rz", HEAD, "factorization"])
    with subprocess.Popen(root + ["cat-file", "--batch"], stdin=subprocess.PIPE, stdout=subprocess.PIPE) as child:
        for row in trees.split(b"\0"):
            if not row:
                continue
            meta, path = row.decode().split("\t", 1)
            if not re.search(r"\.(?:csv|tsv|txt|jsonl?)(?:\.gz)?$", path, re.I):
                continue
            digest = meta.split()[-1]
            child.stdin.write(digest.encode() + b"\n")
            child.stdin.flush()
            oid, typ, size = child.stdout.readline().split()
            assert oid.decode() == digest and typ == b"blob"
            blob = child.stdout.read(int(size))
            assert child.stdout.read(1) == b"\n"
            yield path, digest, blob
        child.stdin.close()


def numbers(value, key):
    text = value.strip().lower()
    if re.fullmatch(r"0x[0-9a-f]+", text):
        return (int(text, 16),)
    if re.fullmatch(r"[0-9a-f]+", text):
        radix = 16 if key.endswith("_hex") or not text.isdecimal() else 10
        return (int(text, radix),)
    return ()


def main():
    repo = Path(sys.argv[1]).resolve()
    data = (HERE / "inputs.tsv").read_bytes()
    regenerated = io.StringIO()
    emit(regenerated)
    assert data == regenerated.getvalue().encode("ascii")
    rows = list(csv.DictReader(io.StringIO(data.decode()), delimiter="\t"))
    labels = {int(row[c], 16) for row in rows for c in ("p_hex", "q_hex")}
    products = {int(row["n_hex"], 16) for row in rows}
    assert len(labels) == 48 and len(products) == len(rows) == 24
    for row in rows:
        p, q, n = (int(row[k], 16) for k in ("p_hex", "q_hex", "n_hex"))
        assert p < q and p * q == n and n.bit_length() == int(row["bits"])
        assert p.bit_length() == q.bit_length() == int(row["bits"]) // 2
    for seed in SEEDS:
        for bits in (198, 200, 206):
            subset = [(r["group"], int(r["index"])) for r in rows if int(r["seed"]) == seed and int(r["bits"]) == bits]
            assert subset == [("balanced", 0), ("balanced", 1), ("balanced", 2), ("warm", 0)]
    fmpz = word()
    try:
        for p in sorted(labels):
            assert lib.fmpz_set_str(ctypes.byref(fmpz), str(p).encode(), 10) == 0
            assert lib.fmpz_is_prime(ctypes.byref(fmpz)) == 1
    finally:
        lib.fmpz_clear(ctypes.byref(fmpz))
    all_labels = math.prod(labels)
    known = set()
    old_labels = set()
    fingerprint = sha256()
    candidates = {fmt(z).encode() for z in labels | products for fmt in (str, lambda n: format(n, "x"))}
    tokens = re.compile(rb"[a-f0-9]{25,}")
    file_count = 0
    manifests = []
    for path, oid, blob in public_data(repo):
        file_count += 1
        fingerprint.update(f"{path}\t{oid}\n".encode())
        payload = gzip.decompress(blob) if path.endswith(".gz") else blob
        lowered = payload.lower()
        assert all(m.group() not in candidates for m in tokens.finditer(lowered)), f"earlier labelled literal: {path}"
        name = Path(path).name
        important = re.search("panel|inputs?|fixtures?|manifest", name, re.I)
        important = important or path in {"factorization/vo_review/measure/first.tsv",
                                         "factorization/vo_review/measure/second.tsv"}
        if not important or not re.search(r"\.(?:tsv|csv)(?:\.gz)?$", path):
            continue
        delimiter = "," if ".csv" in name else "\t"
        rd = csv.DictReader(io.StringIO(payload.decode("utf-8-sig")), delimiter=delimiter)
        keys = set(rd.fieldnames or ())
        nk = sorted(keys & {"n", "n_hex", "product", "product_hex", "modulus", "modulus_hex"})
        pk = sorted(keys & {"p", "q", "p_hex", "q_hex"})
        nset, pset = set(), set()
        for r in rd:
            for key, desk in [(k, nset) for k in nk] + [(k, pset) for k in pk]:
                for number in numbers(r[key] or "", key):
                    if number > 1:
                        desk.add(number)
        known.update(nset)
        old_labels.update(pset)
        manifests.append(dict(file=path, blob_sha256=sha256(blob).hexdigest(), distinct_products=len(nset),
                              distinct_pq_numbers=len(pset), product_columns=",".join(nk), pq_columns=",".join(pk)))
    assert not (labels & old_labels)
    assert all(math.gcd(n, all_labels) == 1 for n in known)
    with (HERE / "manifest_index.tsv").open("w") as f:
        wr = csv.DictWriter(f, list(manifests[0]), delimiter="\t", lineterminator="\n")
        wr.writeheader()
        wr.writerows(manifests)
    preceding = {}
    for kind in ("bench", "transfer"):
        path = f"factorization/vo_review/family_order/{kind}/inputs.tsv"
        entry, = [r for r in manifests if r["file"] == path]
        assert entry["distinct_products"] and entry["distinct_pq_numbers"]
        assert sha256((VO / f"family_order/{kind}/inputs.tsv").read_bytes()).hexdigest() == entry["blob_sha256"]
        preceding[kind] = entry["blob_sha256"]
    report = dict(source_commit=HEAD, seeds=SEEDS, balanced=18, warm=6, distinct_FLINT_proven_labels=len(labels),
                  input_sha256=sha256(data).hexdigest(), indexed_public_data_blobs=file_count,
                  path_oid_list_sha256=fingerprint.hexdigest(), named_tabular_manifest_count=len(manifests),
                  manifest_index_sha256=sha256((HERE/"manifest_index.tsv").read_bytes()).hexdigest(),
                  named_tables_with_parseable_moduli=sum(bool(r["distinct_products"]) for r in manifests),
                  distinct_previous_moduli_gcd_checked=len(known), distinct_explicit_previous_pq=len(old_labels),
                  preceding_sha256=preceding, shared_labels=0, shared_factors_of_moduli=0,
                  shared_decimal_or_hex_literals_in_public_data_blobs=0, FLINT_sha256=sha256(Path(lib._name).read_bytes()).hexdigest())
    (HERE / "audit.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
