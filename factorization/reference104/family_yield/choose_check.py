"""Independently score every eligible proposal in instrumented one-worker factorizations."""
import csv
import gzip
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess

from choose_build import ARMS, HERE, ORIGINAL, ROOT, make_header, once
from family_build import build

RUN = Path("/private/tmp/qs-early-square-runner/runner")
A4 = Path("/private/tmp/pairproof-a4-01/liba4pair.dylib")


def audit_header(mode):
    src = make_header(ORIGINAL.read_text(), mode)
    marker = "      double value = choose_family_score("
    src = once(src, marker, '''      fputs("PROPOSE", stderr);
      for (i = 0; i < q; i++) fprintf(stderr, " %u", primes[i]);
      fputc('\\n', stderr);
''' + marker)
    marker = "  memcpy(poly->a_index, g->selected_indices, q * sizeof(*poly->a_index));"
    return once(src, marker, '''  if (tournament_active(ctx)) {
    gmp_fprintf(stderr, "CHOSEN %Zd", g->target);
    for (i = 0; i < q; i++) fprintf(stderr, " %u", ctx->fb[g->selected_indices[i]].p);
    fputc('\\n', stderr);
  }
''' + marker)


def read(p):
    with p.open() as f:
        return list(csv.DictReader(f, delimiter="\t"))


def reference(primes, target, mode):
    ratio = math.prod(primes) / target
    if mode == "fit8":
        return abs(math.log(ratio))
    t = math.sqrt(2.0) * ratio
    right = (1 + 1/t) * math.log1p(t)
    left = 0.0 if t == 1 else (1 - 1/t) * math.log(abs(1-t))
    return right + left - 2 - math.log(t) + sum(math.log(p)/(p-1) for p in primes)


def solve(mount, row, cap):
    env = dict(os.environ, PAIRPROOF_REFERENCES=str(mount), A4PAIR_LIB=str(A4), OMP_NUM_THREADS="1")
    r = subprocess.run([RUN, f"retained{cap}"], env=env, input=row["n_hex"]+"\n",
                       text=True, capture_output=True, check=True, timeout=90)
    method, n, p, q, _, _, pv, qv, _, a4_ns = r.stdout.split()
    assert method == f"retained{cap}" and (n,p,q) == tuple(row[k] for k in ("n_hex","p_hex","q_hex"))
    assert int(p,16)*int(q,16)==int(n,16) and pv==qv=="2" and int(a4_ns)>0
    return r.stderr.splitlines()


def main():
    small = next(v for v in read(HERE.parent/"two_lp/interval_inputs.tsv")
                 if v["group"]=="warm" and v["bits"]=="192")
    wide = [r for r in read(HERE.parent/"early_square/native-fixtures.tsv") if r["bits"] in ("198","202","206")]
    tape = []
    details = []
    first = {}
    for mode in ARMS:
        dest = ROOT / ("audit-" + mode)
        dest.mkdir(parents=True, exist_ok=True)
        header = dest / "siqs_choose_inc.c"
        header.write_text(audit_header(mode))
        build(9, dest, header, diagnostics=False, objects=[ROOT/"chooser-source/family_score.o"])
        assert not any(s.startswith(("PROPOSE", "CHOSEN")) for s in solve(dest, small, 1))
        for r in wide:
            # The production binary is checked separately at the two-worker cap.
            solve(ROOT/mode, r, 2)
            pending, selected, changed = [], set(), 0
            for line in solve(dest, r, 1):
                tokens = line.split()
                if not tokens or tokens[0] not in ("PROPOSE","CHOSEN"):
                    continue
                values = list(map(int, tokens[1:]))
                if tokens[0] == "PROPOSE":
                    assert len(values) == 9 and values == sorted(set(values))
                    pending.append(values)
                    continue
                target, chosen = values[0], values[1:]
                assert 1 <= len(pending) <= 8 and chosen in pending and tuple(chosen) not in selected
                assert all(target <= 2*math.prod(c) <= 4*target for c in pending)
                merit = [reference(c, target, mode) for c in pending]
                assert merit[pending.index(chosen)] <= min(merit) + 1.e-13
                changed += (chosen != pending[0])
                if not selected:
                    first[mode,r["n_hex"]] = pending
                selected.add(tuple(chosen))
                tape.append(dict(mode=mode,n_hex=r["n_hex"],target=target,chosen=chosen,proposals=pending))
                pending=[]
            assert selected and not pending
            details.append(dict(mode=mode,bits=r["bits"],families=len(selected),changed_from_first=changed))
    for r in wide:
        assert first["fit8",r["n_hex"]] == first["alpha8",r["n_hex"]]
    encoded="".join(json.dumps(row,separators=(",",":"))+"\n" for row in tape).encode()
    archive=HERE/"choose_tapes.jsonl.gz"
    archive.write_bytes(gzip.compress(encoded,mtime=0))
    (HERE/"choose_check.json").write_text(json.dumps(dict(details=details,families=len(tape),
        proposals=sum(len(r["proposals"]) for r in tape),a4_calls=2*(3*(1+2*len(wide))),
        archive_sha256=hashlib.sha256(archive.read_bytes()).hexdigest()),indent=2)+"\n")
    print(len(tape), "independently ranked families across nine scalar streams",flush=True)


if __name__ == "__main__":
    main()
