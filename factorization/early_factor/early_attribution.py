"""Join whole-request timing differences to the independently recorded factor routes."""
from collections import defaultdict
from decimal import Decimal
from fresh_ordinary import HERE, read_rows, save_rows


def trace(rows, primes):
    stages = []
    terminals = []
    for row in rows:
        operand = int(row["operand_hex"], 16)
        residual_primes = [p for p in primes if operand % p == 0]
        assert residual_primes
        if row["attempt"] == "siqs":
            terminals.append(f'{operand.bit_length()}:{min(residual_primes)}')
        else:
            stages.append("/".join([row["attempt"], row["operand_bits"], row["outcome"],
                                    row["curves"], row["divisor_bits"]]))
    return ",".join(stages) or "none", ",".join(terminals) or "none"


def main():
    data = read_rows(HERE / "service_medians.tsv")
    inputs = {r["id"]: r for r in read_rows(HERE / "inputs.tsv.gz")}
    times = defaultdict(dict)
    for row in data:
        assert row["external"] != "NA" and row["ok"] == "4"
        times[row["arm"]][row["id"]] = Decimal(row["external"])
    assert all(x.keys() == inputs.keys() for x in times.values())
    events = defaultdict(list)
    for row in read_rows(HERE / "route_events.tsv.gz"):
        events[row["id"], row["arm"]].append(row)
    traces = {}
    for row in read_rows(HERE / "route_cases.tsv.gz"):
        ident, arm = row["id"], row["arm"]
        assert inputs[ident]["factors"] == row["factors"]
        primes = [int(s.split("^")[0], 16) for s in row["factors"].split(",")]
        traces[ident, arm] = trace(events[ident, arm], primes)

    output = []
    for panel in ("uv", "wx"):
        ids = sorted(i for i in inputs if i[0] in panel)
        for arm in sorted(set(times) - {"tifa"}):
            control, candidate = times["tifa"], times[arm]
            t, a = (sum(v[i] for i in ids) for v in (control, candidate))
            deltas = {i: control[i] - candidate[i] for i in ids}
            order = sorted(ids, key=deltas.__getitem__)
            matches = {i for i in ids if (t - a) * (t - a - deltas[i]) < 0}
            selected = sorted(set(order[:2] + order[-2:]) | matches)
            for i in selected:
                p = min(int(s.split("^")[0], 16) for s in inputs[i]["factors"].split(","))
                tag = arm.split("_")[-1]
                stock = traces[i, "stock"]
                other = traces.get((i, tag), ("untraced", "untraced"))
                output.append(dict(panels=panel, candidate=arm, id=i, original_bits=inputs[i]["bits"],
                    original_min_prime=p, original_min_prime_bits=p.bit_length(),
                    control_ns=control[i], candidate_ns=candidate[i], delta_ns=deltas[i],
                    panel_delta_ns=t-a, datum_changes_rank=int(i in matches),
                    full_reference_over_candidate=t/a,
                    reduced_reference_over_candidate=(t-control[i])/(a-candidate[i]),
                    traced_stock_prepass=stock[0], traced_stock_terminal_bits_and_min_prime=stock[1],
                    candidate_stages=other[0], candidate_terminal_bits_and_min_prime=other[1]))
    save_rows(HERE / "early_attribution.tsv", output)
    for r in output:
        if r["datum_changes_rank"]:
            print(r)


if __name__ == "__main__":
    main()
