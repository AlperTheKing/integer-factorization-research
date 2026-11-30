"""Replay accounting and compare split witnesses across the two complete backends."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
import math

from ordinary import HERE, SEEDS, read_rows
from tifa_check import METHODS


def audit(panel):
    cases = {r["id"]:r for r in read_rows(HERE / f"{panel}_inputs.tsv.gz") if r["role"] == "formal"}
    original = {(r["id"],r["rotation"]):r for r in read_rows(HERE / f"{panel}_calls.tsv.gz")
                if r["role"] == "formal" and r["method"] == "residual"}
    calls = read_rows(HERE / f"tifa_{panel}_calls.tsv.gz")
    assert len(cases) == 32 and len(original) == 96 and len(calls) == 384
    outcomes, counts = defaultdict(Counter), Counter()
    seen, hits = set(), set()
    for r in calls:
        i, rot, m = r["id"], r["rotation"], r["method"]
        assert (i,rot,m) not in seen and (i,rot) in original and m in METHODS
        seen.add((i,rot,m))
        outcomes[m][r["status"]] += 1
        if r["status"] != "ok":
            continue
        c = cases[i]
        pairs = [(int(p,16),int(e)) for p,e in (z.split("^") for z in c["factors"].split(","))]
        n = math.prod(p**e for p,e in pairs)
        assert n.bit_length() == int(c["bits"]) and n == int(c["n_hex"],16)
        assert r["digest"] == sha256(c["factors"].encode()).hexdigest() and int(r["A4"]) == len(pairs)
        d = int(r["probe_divisor"],16)
        if m in ("residual","residual_tifa"):
            expected = original[i,rot]
            assert d == int(expected["divisor_hex"],16) and r["pieces"] == expected["pieces"]
            counts["matching_residual_replays"] += 1
            if d:
                hits.add(i)
        else:
            assert d == 0 and r["pieces"] == "0"
        assert int(r["tifa_calls"]) == (max(1,int(r["pieces"])) if "tifa" in m else 0)
        counts["validated_output_vectors"] += 1
        counts["A4"] += len(pairs)
        counts["stock_tifa_calls"] += int(r["tifa_calls"])
        counts["pari_completion_fallbacks"] += int(r["fallback_calls"])
    counts["distinct_inputs_with_observed_residual_hit"] = len(hits)
    return dict(counts=counts, outcomes=outcomes)


if __name__ == "__main__":
    result = {p:audit(p) for p in SEEDS}
    (HERE / "tifa_audit.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result,indent=2))
