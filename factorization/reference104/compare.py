"""Alternate fresh processes and verify every factor against the certified panel."""
import argparse
import csv
import io
import os
import subprocess
import sys
import time
from pathlib import Path


def memory_pass(manifest, commands, destination):
    """Read each service's peak resident set from its fresh child process."""
    with manifest.open("rb") as input_file, open(os.devnull, "wb") as sink, destination.open("w") as out:
        writer = csv.writer(out, delimiter="\t", lineterminator="\n")
        writer.writerow(["round", "engine", "peak_rss_bytes"])
        actions = [(os.POSIX_SPAWN_DUP2, input_file.fileno(), 0), (os.POSIX_SPAWN_DUP2, sink.fileno(), 1)]
        for rep in range(4):
            for method in (("tiny", "classic") if rep % 2 else ("classic", "tiny")):
                input_file.seek(0)
                command = list(map(str, commands[method]))
                pid = os.posix_spawn(command[0], command, os.environ, file_actions=actions)
                _, status, usage = os.wait4(pid, 0)
                if os.waitstatus_to_exitcode(status) != 0:
                    raise RuntimeError(f"memory measurement failed for {method}")
                scale = 1 if sys.platform == "darwin" else 1024
                writer.writerow([rep, method, usage.ru_maxrss * scale])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("tiny", type=Path)
    parser.add_argument("classical", type=Path)
    parser.add_argument("out_prefix", type=Path)
    parser.add_argument("--memory", action="store_true", help="collect separate process RSS on Darwin or Linux")
    args = parser.parse_args()
    with args.manifest.open() as src:
        panel = list(csv.DictReader(src, delimiter="\t"))
    labels = {r["n_hex"] for r in panel}
    if len(labels) != 132 or len(panel) != len(labels):
        raise ValueError("expected 132 distinct semiprimes")
    for row in panel:
        n, p, q = (int(row[k], 16) for k in ("n_hex", "p_hex", "q_hex"))
        if n != p*q or not 1 < p < q or n.bit_length() != int(row["bits"]):
            raise ValueError("bad manifest")
    commands = {"tiny": [args.tiny], "classic": [args.classical, "--once", "1"]}
    runs_path = args.out_prefix.with_name(args.out_prefix.name + "-runs.tsv")
    cases_path = args.out_prefix.with_name(args.out_prefix.name + "-cases.tsv")
    with runs_path.open("w") as runs, cases_path.open("w") as cases:
        run = csv.writer(runs, delimiter="\t", lineterminator="\n")
        case = csv.writer(cases, delimiter="\t", lineterminator="\n")
        run.writerow("round order engine verified fallbacks process_wall_ns".split())
        case.writerow("round order engine seq seed id bits n_hex p_hex q_hex fallback wall_ns cpu_ns".split())
        for rep in range(6):
            order = list(reversed(panel)) if rep % 2 else panel[:]
            shift = (rep * 47) % len(order)
            order = order[shift:] + order[:shift]
            input_data = io.StringIO()
            writer = csv.DictWriter(input_data, fieldnames=list(panel[0]), delimiter="\t", lineterminator="\n")
            writer.writeheader()
            writer.writerows(order)
            for slot, engine in enumerate(("classic", "tiny") if rep % 2 == 0 else ("tiny", "classic")):
                payload = input_data.getvalue().encode("ascii")
                start = time.perf_counter_ns()
                result = subprocess.run(commands[engine], input=payload, stdout=subprocess.PIPE, check=True, timeout=180)
                process_wall = time.perf_counter_ns() - start
                records = list(csv.DictReader(io.StringIO(result.stdout.decode("ascii")), delimiter="\t"))
                fallbacks = 0
                for seq, (output, expected) in enumerate(zip(records, order, strict=True)):
                    if output["method"] != engine or any(output[k] != v for k, v in expected.items()):
                        raise ValueError((engine, seq, expected, output))
                    fallbacks += int(output["fallback"])
                    case.writerow([rep, slot, engine, seq, *(output[k] for k in (
                        "seed", "id", "bits", "n_hex", "p_hex", "q_hex", "fallback", "wall_ns", "cpu_ns"))])
                run.writerow([rep, slot, engine, len(records), fallbacks, process_wall])
                runs.flush()
                cases.flush()
    if args.memory:
        if sys.platform != "darwin" and not sys.platform.startswith("linux"):
            parser.error("the RSS units are implemented for Darwin and Linux")
        memory_pass(args.manifest, commands, args.out_prefix.with_name(args.out_prefix.name + "-memory.tsv"))


if __name__ == "__main__":
    main()
