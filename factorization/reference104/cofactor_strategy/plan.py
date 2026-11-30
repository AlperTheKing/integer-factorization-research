"""Fit a width-only sequence of deterministic tests before a mandatory sieve."""

import argparse
import csv
import gzip
import math
import re
from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, localcontext
from functools import cache
from pathlib import Path


@dataclass
class Panel:
    names: tuple
    hits: tuple            # One bitmask of successful stages per input.
    costs: tuple           # costs[j][i], integer ticks
    fallback: tuple        # fallback[i], same unit
    ticks_per_ns: int = 1


def read_panels(path):
    groups = defaultdict(dict)
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", newline="") as stream:
        rows = csv.DictReader(stream, delimiter="\t")
        required = {"bits", "n_hex", "stage", "hit", "wall_ns"}
        if not required <= set(rows.fieldnames or ()):
            raise ValueError(f"{path}: expected columns {sorted(required)}")
        for row in rows:
            try:
                bits, n = int(row["bits"]), int(row["n_hex"], 16)
                if n <= 1 or n.bit_length() != bits:
                    raise ValueError("bits must equal the bit length of n_hex")
                stage = row["stage"]
                if not stage or stage == "-" or re.search(r"[\s,#]", stage):
                    raise ValueError("invalid stage name")
                if row["hit"] not in ("0", "1"):
                    raise ValueError("hit must be 0 or 1")
                hit = row["hit"] == "1"
                if stage == "sieve" and not hit:
                    raise ValueError("fallback sieve must succeed")
                time = Decimal(row["wall_ns"])
                if not time.is_finite() or time < 0:
                    raise ValueError("wall_ns must be finite and nonnegative")
                records = groups[bits].setdefault(n, {})
                if stage in records:
                    raise ValueError("duplicate measurements; supply one median per input/stage")
                records[stage] = (hit, time.as_integer_ratio())
            except (TypeError, InvalidOperation, ValueError) as exc:
                raise ValueError(f"{path}:{rows.line_num}: {exc}") from exc
    if not groups:
        raise ValueError(f"{path}: empty training data")
    panels = {}
    for bits, records in groups.items():
        stages = set.union(*(set(row) for row in records.values()))
        if "sieve" not in stages:
            raise ValueError(f"{path}: no fallback sieve for width {bits}")
        for n, row in records.items():
            if set(row) != stages:
                missing = ", ".join(sorted(stages - set(row)))
                raise ValueError(f"{path}: missing stages for {n:x}: {missing}")
        scale = 1
        for row in records.values():
            for _, (_, den) in row.values():
                scale = math.lcm(scale, den)
        names = tuple(sorted(stages - {"sieve"}))
        order = [records[n] for n in sorted(records)]

        def costs_for(stage):
            scaled = []
            for row in order:
                num, den = row[stage][1]
                scaled.append(num * (scale // den))
            return tuple(scaled)

        hits = tuple(sum(1 << j for j, name in enumerate(names) if row[name][0])
                     for row in order)
        panels[bits] = Panel(names, hits, tuple(map(costs_for, names)), costs_for("sieve"), scale)
    return panels


def optimal_prefix(panel, horizon):
    """Return (cost, stage indices, number of distinct subsets evaluated)."""
    if horizon < 0:
        raise ValueError("max-stages must be nonnegative")

    @cache
    def best(used):
        survivors = [i for i, hit in enumerate(panel.hits) if hit & used == 0]
        fallback = sum(panel.fallback[i] for i in survivors)
        winner = (fallback, 0, ())
        if used.bit_count() >= horizon or not survivors:
            return winner
        # Only stages succeeding on at least one survivor can improve the plan.
        viable = 0
        for i in survivors:
            viable |= panel.hits[i]
        while viable:
            bit = viable & -viable
            viable ^= bit
            j = bit.bit_length() - 1
            costs = panel.costs[j]
            immediate = sum(costs[i] for i in survivors)
            if immediate > winner[0]:
                continue
            tail_cost, tail_len, tail = best(used | bit)
            candidate = (immediate + tail_cost, tail_len + 1, (j,) + tail)
            if candidate < winner:
                winner = candidate
        return winner

    cost, _, sequence = best(0)
    states = best.cache_info().currsize
    best.cache_clear()
    return cost, sequence, states


def lower_bounds(panel, horizon):
    """Costs with input-level hindsight, then with a common first action."""
    baseline = sum(panel.fallback)
    oracle = list(panel.fallback)
    for j, costs in enumerate(panel.costs):
        for i, hit in enumerate(panel.hits):
            if hit & (1 << j):
                oracle[i] = min(oracle[i], costs[i])
    first = baseline
    if horizon:
        for j, costs in enumerate(panel.costs):
            residual = sum(o for o, h in zip(oracle, panel.hits) if h & (1 << j) == 0)
            first = min(first, sum(costs) + residual)
    return sum(oracle), first


def replay(panel, sequence):
    """Independently charge each input up to and including its first success."""
    total = hits = 0
    for i, hit_mask in enumerate(panel.hits):
        for j in sequence:
            total += panel.costs[j][i]
            if hit_mask & (1 << j):
                hits += 1
                break
        else:
            total += panel.fallback[i]
    return total, hits


def ns(ticks, scale):
    with localcontext() as context:
        context.prec = len(str(ticks)) + len(str(scale)) + 2
        return format(Decimal(ticks) / scale, "f")


def ratio(numerator, denominator):
    if denominator == 0:
        return "inf" if numerator else "NA"
    return format(Decimal(numerator) / denominator, ".6f")


def execute(training, diagnostics, export, horizon):
    paths = [path.resolve() for path in (training, diagnostics, export) if path is not None]
    if len(paths) != len(set(paths)):
        raise ValueError("training, diagnostics and plan files must be distinct")
    records, plans = [], []
    for bits, panel in sorted(read_panels(training).items()):
        optimum, sequence, states = optimal_prefix(panel, horizon)
        replay_cost, hits = replay(panel, sequence)
        oracle, first = lower_bounds(panel, horizon)
        fallback = sum(panel.fallback)
        if replay_cost != optimum or not oracle <= first <= optimum <= fallback:
            raise ArithmeticError("replay or lower-bound invariant violated")
        stages = [panel.names[j] for j in sequence]
        plans.append(" ".join([str(bits), *stages]))
        records.append({
            "bits": bits, "stages": ",".join(stages), "inputs": len(panel.hits),
            "candidates": len(panel.names), "horizon": horizon, "states": states,
            "prefix_hits": hits, "sieve_calls": len(panel.hits) - hits,
            "sieve_ns": ns(fallback, panel.ticks_per_ns), "plan_ns": ns(optimum, panel.ticks_per_ns),
            "oracle_ns": ns(oracle, panel.ticks_per_ns), "common_first_floor_ns": ns(first, panel.ticks_per_ns),
            "model_speedup": ratio(fallback, optimum), "model_speedup_ceiling": ratio(fallback, first),
        })
    with diagnostics.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=records[0], delimiter="\t", lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)
    if export is not None:
        export.write_text("\n".join(plans) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("training", type=Path, help="complete input-by-stage TSV, optionally gzipped")
    parser.add_argument("diagnostics", type=Path, help="per-width modeled training results TSV")
    parser.add_argument("--export", type=Path, help="write a headerless width and stage list for the engine")
    parser.add_argument("--max-stages", type=int, default=4, help="maximum attempts before fallback (default 4)")
    args = parser.parse_args()
    try:
        execute(args.training, args.diagnostics, args.export, args.max_stages)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"{parser.prog}: {exc}\n")


if __name__ == "__main__":
    main()
