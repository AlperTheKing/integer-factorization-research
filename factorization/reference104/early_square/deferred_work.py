"""Count original and deferred provenance work on the same scalar factorization path."""
import csv
import os
import subprocess

from deferred_build import build, once
from deferred_check import A4, HERE, MOUNTS, RUN, read


def main():
    parent = MOUNTS / "bids/native_main.c"
    scratch = MOUNTS / "work-audit"
    scratch.mkdir(exist_ok=True)
    source = parent.read_text()
    source = once(source, "  uint32_t rows, words, rank, processed;",
                  "  uint32_t rows, words, rank, processed;\n"
                  "  uint64_t pivots_visited, parity_words, eager_words, expanded_words;")
    anchor = "    for (w = 0; w < cw; w++) combination[w] ^= c[w];"
    source = once(source, anchor, anchor + """
    s->pivots_visited++;
    s->parity_words += top;
    s->eager_words += cw;""")
    anchor = "      columns[count].orig = s->original[slot];"
    source = once(source, anchor, anchor + "\n      s->expanded_words += (slot + 63U) / 64U;")
    anchor = "  siqs_bids_free(ctx->bids);"
    source = once(source, anchor, """
  if (ctx->bids && ctx->bids->processed) {
    const siqs_bids_t *s = ctx->bids;
    fprintf(stderr, "RELWORK %u %u %u %llu %llu %llu %llu\\n",
            s->processed, s->rank, s->dependencies, (unsigned long long)s->pivots_visited,
            (unsigned long long)s->parity_words, (unsigned long long)s->eager_words,
            (unsigned long long)s->expanded_words);
  }
""" + anchor)
    parent_with_stats = scratch / "counted.c"
    parent_with_stats.write_text(source)
    build(parent_with_stats, scratch, False, False)
    env = dict(os.environ, PAIRPROOF_REFERENCES=str(scratch), A4PAIR_LIB=str(A4), OMP_NUM_THREADS="1")
    samples = read(HERE.parent / "two_lp/interval_inputs.tsv")
    cases = [next(r for r in samples if int(r["bits"]) == b and r["group"] == "warm")
             for b in (144,168,192)] + read(HERE / "native-fixtures.tsv")
    keys = ("processed", "rank", "dependencies", "pivot_uses", "parity_word_xors",
            "eager_provenance_word_xors", "deferred_expansion_word_xors")
    stats = []
    for r in cases:
        proc = subprocess.run([RUN, "retained1"], env=env, input=r["n_hex"] + "\n",
                              capture_output=True, text=True, check=True, timeout=90)
        _, n, p, q, _, _, pv, qv, _, a4 = proc.stdout.split()
        assert [n, p, q] == [r["n_hex"], r["p_hex"], r["q_hex"]]
        assert pv == qv == "2" and int(a4) > 0 and int(p, 16)*int(q, 16) == int(n, 16)
        completed = [list(map(int, line.split()[1:])) for line in proc.stderr.splitlines()
                     if line.startswith("RELWORK ")]
        assert completed and all(len(c) == len(keys) and c[0] == c[1]+c[2] for c in completed)
        stats.append(dict(bits=r["bits"], n_hex=n, **dict(zip(keys, map(sum, zip(*completed))))))
    with (HERE / "deferred_work.tsv").open("w") as f:
        w = csv.DictWriter(f, fieldnames=list(stats[0]), delimiter="\t", lineterminator="\n")
        w.writeheader()
        w.writerows(stats)
    print({k: sum(r[k] for r in stats) for k in keys})


if __name__ == "__main__":
    main()
