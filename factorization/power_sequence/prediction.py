"""Replay outcomes and approximate resident costs using only archived probe calls."""
import csv
import gzip
from collections import defaultdict
from pathlib import Path
from statistics import mean, median

HERE = Path(__file__).resolve().parent
ARCHIVE = HERE.parent / "power_decomposition"
FAMILIES = ("fresh", "repeated", "above", "constructive")
PANELS = ("witness1", "witness2")


def read(panel, suffix):
    with gzip.open(ARCHIVE / f"{panel}_{suffix}.tsv.gz", "rt") as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def project(panel):
    labels = {r["id"]: r for r in read(panel, "inputs") if r["role"] == "formal"}
    pairs = defaultdict(dict)
    for row in read(panel, "classical_calls"):
        method = row["method"]
        if row["role"] != "formal" or method not in ("brent", "resimage"):
            continue
        key = (row["id"], int(row["rotation"]))
        assert method not in pairs[key]
        pairs[key][method] = row

    samples = defaultdict(list)
    for (ident, rotation), arms in pairs.items():
        label = labels[ident]
        image, brent = arms["resimage"], arms["brent"]
        assert image["output_sha256"] == brent["output_sha256"]
        assert image["calls"] == brent["calls"] == str(len(label["factors"].split(",")))
        assert label["family"] == image["family"] == brent["family"]
        image_divisor = int(image["divisor_hex"], 16)
        brent_divisor = int(brent["divisor_hex"], 16)
        n = int(label["n_hex"], 16)
        for divisor in (image_divisor, brent_divisor):
            assert not divisor or (1 < divisor < n and n % divisor == 0)
        iw, bw = int(image["wall_ns"]), int(brent["wall_ns"])
        image_cost = int(image["search_ns"])
        fee = 0 if image_divisor else image_cost
        selected = iw if image_divisor else bw
        samples[label["family"], ident].append(dict(
            rotation=rotation, image_hit=bool(image_divisor),
            brent_after_miss=not image_divisor and bool(brent_divisor),
            neither=not (image_divisor or brent_divisor), image=iw, brent=bw,
            sequence=selected+fee, free_miss=selected, oracle=min(iw,bw),
            between_miss_and_second=fee))

    stats = []
    for family in FAMILIES:
        inputs = [s for (f, _), s in samples.items() if f == family]
        assert len(inputs) == 16
        for obs in inputs:
            assert sorted(x["rotation"] for x in obs) == [0, 1, 2]
            assert len({x["image_hit"] for x in obs}) == 1
        row = dict(panel=panel, family=family, inputs=len(inputs),
                   image_hit_inputs=sum(xs[0]["image_hit"] for xs in inputs))
        for metric in ("brent_after_miss", "neither"):
            row[metric+"_calls"] = sum(sum(x[metric] for x in xs) for xs in inputs)
        for metric in ("image", "brent", "sequence", "free_miss", "oracle"):
            row[metric+"_us"] = mean(median(x[metric] for x in xs) for xs in inputs)/1000
        row["saved_vs_brent_us"] = row["brent_us"] - row["sequence_us"]
        row["saved_vs_image_us"] = row["image_us"] - row["sequence_us"]
        assert row["oracle_us"] <= row["free_miss_us"] <= row["sequence_us"]
        stats.append(row)
    return stats


def main():
    rows = [r for panel in PANELS for r in project(panel)]
    with (HERE/"prediction.tsv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, rows[0].keys(), delimiter="\t", lineterminator="\n")
        writer.writeheader()
        for r in rows:
            writer.writerow({k: round(v, 6) if isinstance(v, float) else v for k, v in r.items()})
    for panel in PANELS:
        data = {r["family"]: r for r in rows if r["panel"] == panel}
        for reference in ("brent", "image"):
            # w is the share of above-bound inputs. The remaining share is evenly fresh/repeated.
            gain = lambda key: data[key]["saved_vs_"+reference+"_us"]
            small = (gain("fresh") + gain("repeated"))/2
            above = gain("above")
            if min(above, small) < 0 < max(above, small):
                crossing = small / (small-above)
                print(panel, reference, "above fraction crossing", f"{crossing:.6f}")
            else:
                print(panel, reference, "signed savings at above shares zero and one", small, above)


if __name__ == "__main__":
    main()
