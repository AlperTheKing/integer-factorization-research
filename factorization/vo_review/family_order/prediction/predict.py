"""Compare the charged two-family pilot on the eight archived labelled inputs."""
import csv
import gzip
import random
from collections import Counter
from pathlib import Path


HERE = Path(__file__).resolve().parent
ARCHIVE = HERE.parents[1] / "wide_residual"
SIZE, PILOT = 256, 32


def read_families(idx):
    assert idx in range(8)
    family_rows = []
    with gzip.open(ARCHIVE / "trace" / f"rows-{idx}.tsv.gz", "rt") as stream:
        for ordinal, row in enumerate(csv.DictReader(stream, delimiter="\t")):
            family = int(row["family"])
            if family == len(family_rows):
                family_rows.append([])
            assert family == len(family_rows)-1
            assert int(row["ordinal"]) == ordinal and int(row["sibling"]) == len(family_rows[-1])
            labels = []
            for item in row["stored"].split(","):
                if item != "-":
                    _, label, second = map(int,item.split(":"))
                    assert second == 1 and label > 0
                    labels.append(label)
            family_rows[-1].append((ordinal,labels))
    return family_rows


def score(polynomials, prior):
    full, matches = 0,0
    for _, labels in polynomials:
        for label in labels:
            if label == 1:
                full += 1
            elif label in prior:
                matches += 1
    return full, matches


def build(idx):
    families = read_families(idx)
    prior = set()
    rng = random.Random(10365001 + idx)
    orders = {mode:[] for mode in ("stock","pilot","first","seeded")}
    observations = []
    for family in range(0,len(families),2):
        pair = families[family:family+2]
        index_lists = [[o for o,_ in part] for part in pair]
        native = [o for indices in index_lists for o in indices]
        orders["stock"].extend(native)
        if len(pair) == 2 and all(len(indices) == SIZE for indices in index_lists):
            obs = {"idx":idx,"family_0":family,"family_1":family+1,"prior_labels":len(prior)}
            pilot, tail = [], []
            for side, polynomials in enumerate(pair):
                for tag, region, totals in (("pilot",polynomials[:PILOT],pilot),("tail",polynomials[PILOT:],tail)):
                    full, matches = score(region, prior)
                    obs[f"{tag}_full_{side}"] = full
                    obs[f"{tag}_match_{side}"] = matches
                    totals.append(full+matches)
            winner = int(pilot[1] > pilot[0])
            coin = rng.getrandbits(1)
            obs["selected"] = winner
            obs["seeded"] = coin
            observations.append(obs)
            for mode, side in (("pilot",winner),("first",0),("seeded",coin)):
                for indices in index_lists:
                    orders[mode].extend(indices[:PILOT])
                for j in (side, 1-side):
                    orders[mode].extend(index_lists[j][PILOT:])
        else:
            for mode in ("pilot","first","seeded"):
                orders[mode].extend(native)
        prior.update(label for polynomials in pair for _,labels in polynomials for label in labels if label != 1)
    n = len(orders["stock"])
    assert orders["stock"] == list(range(n))
    assert all(sorted(order)==orders["stock"] for order in orders.values())
    terminal_size = len(families[-1])
    assert terminal_size < SIZE
    for order in orders.values():
        assert order[-terminal_size:] == orders["stock"][-terminal_size:]
    return orders, observations, terminal_size


def orders_for_fixture(idx):
    return build(idx)[0]


def summarize(idx, observations, orders, terminal_size):
    out = Counter()
    out["idx"] = idx
    out["polys"] = len(orders["stock"])
    out["terminal_size"] = terminal_size
    out["pairs"] = len(observations)
    out["charged_pilot_polys"] = 2*PILOT*len(observations)
    out.update({key:0 for key in ("pilot_ties","tail_ties","concordant","discordant","selected_second",
                                  "pilot_full","pilot_match","other_full","other_match","first_full",
                                  "first_match","seeded_full","seeded_match","paid_pilots_score")})
    for row in observations:
        pilot = [row[f"pilot_full_{i}"]+row[f"pilot_match_{i}"] for i in range(2)]
        tails = [row[f"tail_full_{i}"]+row[f"tail_match_{i}"] for i in range(2)]
        choice = row["selected"]
        out["pilot_ties"] += pilot[0] == pilot[1]
        out["tail_ties"] += tails[0] == tails[1]
        product = (pilot[0]-pilot[1])*(tails[0]-tails[1])
        out["concordant"] += product > 0
        out["discordant"] += product < 0
        out["selected_second"] += choice
        out["paid_pilots_score"] += sum(pilot)
        for mode, side in (("pilot",choice),("other",1-choice),("first",0),("seeded",row["seeded"])):
            for component in ("full","match"):
                out[f"{mode}_{component}"] += row[f"tail_{component}_{side}"]
    return out


def write_table(path, records):
    with path.open("w") as stream:
        w = csv.DictWriter(stream,records[0].keys(),delimiter="\t",lineterminator="\n")
        w.writeheader()
        w.writerows(records)


def main():
    pairs, summary = [], []
    for i in range(8):
        orders, obs, terminal_size = build(i)
        pairs.extend(obs)
        summary.append(summarize(i,obs,orders,terminal_size))
    total = {k:sum(r[k] for r in summary) for k in summary[0]}
    total["idx"] = "all"
    write_table(HERE/"pairs.tsv",pairs)
    write_table(HERE/"summary.tsv",summary+[total])
    print(total)


if __name__ == "__main__":
    main()
