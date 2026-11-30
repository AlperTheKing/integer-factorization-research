"""Compare the input-only signed search with the fastest measured fixed control."""
from statistics import mean

from measure import HERE, read, save
from report import medians, paired


def compare(path, series, group, workers, experiment):
    values, shapes, _ = medians(read(path))
    inputs = sorted(shapes)
    arms = {arm for arm, _ in values}
    controls = arms - {"general3", "balanced3", "fused_general", "fused_balanced"}
    cost = {arm: mean(values[arm, n] for n in inputs) for arm in arms}
    control = min(controls, key=cost.get)
    ratio, low, high = paired(inputs, shapes, values, control, "balanced3")
    return dict(series=series, sample=group, workers=workers, experiment=experiment,
                inputs=len(inputs), control=control, control_us=f"{cost[control]:.3f}",
                signed_us=f"{cost['balanced3']:.3f}", speed_ratio=f"{ratio:.5f}",
                lo95=f"{low:.5f}", hi95=f"{high:.5f}")


def main():
    records = []
    for series, folder in [("first", HERE), ("replica", HERE / "replication")]:
        for group in ("negative", "unconditional"):
            for workers in (1, 2):
                path = folder / f"compare-{group}-{workers}.tsv.gz"
                records.append(compare(path, series, group, workers, "registered"))
            path = HERE / f"{series}-yafu-{group}.tsv.gz"
            records.append(compare(path, series, group, 1, "supplementary"))
    save(HERE / "complete_comparison.tsv", list(records[0]), records)


if __name__ == "__main__":
    main()
