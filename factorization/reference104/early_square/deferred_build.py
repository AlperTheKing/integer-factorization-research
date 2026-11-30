"""Build a scalar deferred-provenance solver or its untimed support-trace control."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

HERE = Path(__file__).resolve().parent
BASE = Path("/private/tmp/qs-mainline-rust")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f"Expected exactly one occurrence of {old!r}")
    return text.replace(old, new)


def defer(source):
    start = source.index("static void siqs_bids_add_packed(")
    end = source.index("static void siqs_bids_add(siqs_ctx_t *ctx) {", start)
    part = source[start:end]
    part = once(part, "      combination[s->rank / 64U] |= UINT64_C(1) << (s->rank % 64U);\n", "")
    part = once(part, "    c = s->combination + siqs_bids_prefix_offset(slot - 1U);\n"
                "    cw = (slot + 63U) / 64U;\n", "")
    part = once(part, "    for (w = 0; w < cw; w++) combination[w] ^= c[w];",
                "    combination[(slot - 1U) / 64U] |= UINT64_C(1) << ((slot - 1U) % 64U);")
    part = once(part, "  siqs_bids_dependency(ctx, id, combination,",
                "  deferred_relations(combination, s->combination, s->rank);\n"
                "  siqs_bids_dependency(ctx, id, combination,")
    return (source[:start] + "extern void deferred_relations(uint64_t *, const uint64_t *, uint32_t);\n"
            + part + source[end:])


def trace(source):
    anchor = "  columns[count].orig = id;\n  nullrows[count++] = 1;"
    return once(source, anchor, anchor + '''
  fprintf(stderr, "SUPPORT %u", count);
  for (uint32_t t = 0; t < count; t++) fprintf(stderr, " %u", columns[t].orig);
  fputc('\\n', stderr);
''')


def build(parent_source, dest, is_deferred, emit_trace):
    dest.mkdir(parents=True, exist_ok=True)
    pin = json.loads((BASE / "rust-build.json").read_text())
    command = pin["commands"][1].copy()
    original_source = BASE / "rust_quarter_sieve.c"
    selector = BASE / "quarter/librust_quarter.dylib"
    for p in (selector, original_source):
        assert sha(p) == pin["hashes"][str(p)]
    text = parent_source.read_text()
    if is_deferred:
        text = defer(text)
    if emit_trace:
        text = trace(text)
    src = dest / "deferred_main.c"
    src.write_text(text)
    copied_selector = dest / selector.name
    shutil.copyfile(selector, copied_selector)
    command[command.index(str(original_source))] = str(src)
    command[command.index(str(selector))] = str(copied_selector)
    command.insert(1, "-I" + str(parent_source.parent))
    library = dest / "retained.dylib"
    command[-1] = str(library)
    commands = []
    files = [parent_source, src, Path(__file__), HERE / "deferred.rs", library, copied_selector]
    if is_deferred:
        rust = dest / "libdeferred.dylib"
        rustcmd = ["rustc", "--edition=2021", "--crate-type=cdylib", "-C", "opt-level=3", "-C",
                   "panic=abort", "-C", "target-cpu=generic", "-C", "no-vectorize-loops", "-C",
                   "no-vectorize-slp", "-C", "link-arg=-Wl,-install_name,@loader_path/libdeferred.dylib",
                   str(HERE / "deferred.rs"), "-o", str(rust)]
        subprocess.run(rustcmd, check=True)
        commands.append(rustcmd)
        command.insert(command.index(str(copied_selector)), str(rust))
        files.append(rust)
    subprocess.run(command, check=True)
    (dest / "release.json").write_text(json.dumps({
        "deferred": is_deferred, "traces": emit_trace, "parent_source": str(parent_source),
        "commands": [*commands, command], "sha256": {str(p): sha(p) for p in files}
    }, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("parent_source", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--trace", action="store_true")
    parser.add_argument("--eager", action="store_true")
    args = parser.parse_args()
    build(args.parent_source.resolve(), args.destination.resolve(), not args.eager, args.trace)
