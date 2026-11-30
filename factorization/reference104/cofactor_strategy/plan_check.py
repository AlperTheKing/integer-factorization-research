"""Compare optimized plans with every ordered prefix on synthetic scheduling data."""

import csv
import itertools
import random
import tempfile
import unittest
from pathlib import Path

from plan import Panel, execute, lower_bounds, optimal_prefix, read_panels


def all_prefixes_reference(panel, horizon):
    def total(order):
        elapsed = 0
        for i, finish in enumerate(panel.fallback):
            for action in order:
                elapsed += panel.costs[action][i]
                if panel.hits[i] >> action & 1:
                    break
            else:
                elapsed += finish
        return elapsed

    return min((total(order), length, order)
               for length in range(min(horizon, len(panel.names)) + 1)
               for order in itertools.permutations(range(len(panel.names)), length))


class PlannerChecks(unittest.TestCase):
    def assert_exact(self, panel, horizon):
        ref_cost, _, ref_order = all_prefixes_reference(panel, horizon)
        cost, order, _ = optimal_prefix(panel, horizon)
        self.assertEqual((cost, order), (ref_cost, ref_order))
        oracle, first = lower_bounds(panel, horizon)
        self.assertLessEqual(oracle, first)
        self.assertLessEqual(first, cost)
        self.assertLessEqual(cost, sum(panel.fallback))

    def test_joint_hits_and_variable_costs(self):
        # a and b hit exactly the same inputs. c costs little precisely on their misses.
        panel = Panel(("a", "b", "c"), (3, 3, 4, 4),
                      ((1, 1, 1, 1), (1, 1, 1, 1), (90, 90, 2, 2)), (30, 30, 30, 30))
        self.assertEqual(optimal_prefix(panel, 3)[:2], (8, (0, 2)))
        self.assertEqual(lower_bounds(panel, 3), (6, 8))
        self.assert_exact(panel, 3)

    def test_costly_hits_and_ties(self):
        panel = Panel(("a", "b"), (1, 2), ((9, 0), (0, 9)), (9, 9))
        self.assertEqual(optimal_prefix(panel, 2)[:2], (18, ()))
        self.assert_exact(panel, 2)

    def test_random_small_tables(self):
        rng = random.Random(821145)
        for count in range(6):
            for sample in range(30):
                inputs = rng.randint(1, 12)
                panel = Panel(tuple(str(i) for i in range(count)),
                              tuple(rng.randrange(1 << count) for _ in range(inputs)),
                              tuple(tuple(rng.randrange(12) for _ in range(inputs)) for _ in range(count)),
                              tuple(rng.randrange(35) for _ in range(inputs)))
                for horizon in range(count + 2):
                    with self.subTest(stages=count, sample=sample, horizon=horizon):
                        self.assert_exact(panel, horizon)

    def test_engine_export_fractional_medians_and_fail_closed_inputs(self):
        with tempfile.TemporaryDirectory() as directory:
            source, diagnostics, export = [Path(directory) / name for name in ("train", "fit", "rule")]
            header = "bits\tn_hex\tstage\thit\twall_ns\n"
            body = ("5\t15\tq\t1\t3.5\n5\t15\tsieve\t1\t7\n"
                    "4\tf\tsieve\t1\t9\n4\tf\tq\t0\t0.25\n")
            source.write_text(header + body)
            execute(source, diagnostics, export, 4)
            self.assertEqual(export.read_text(), "4\n5 q\n")
            with diagnostics.open() as stream:
                rows = list(csv.DictReader(stream, delimiter="\t"))
            self.assertEqual([row["plan_ns"] for row in rows], ["9", "3.5"])
            for erroneous in (
                "", body + "4\tf\tq\t1\t2\n", body + "4\td\tsieve\t1\t9\n",
                body.replace("5\t15\tq", "4\t15\tq"), body.replace("sieve\t1", "sieve\t0"),
                body.replace("3.5", "-1"), body.replace("3.5", "NaN"),
            ):
                source.write_text(header + erroneous)
                with self.subTest(erroneous=erroneous), self.assertRaises(ValueError):
                    read_panels(source)


if __name__ == "__main__":
    unittest.main()
