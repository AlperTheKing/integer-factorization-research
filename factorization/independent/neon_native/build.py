"""Build an isolated extension and generate a thin hybrid from the pinned source."""

import argparse
import hashlib
import pathlib
import subprocess
import sys
import sysconfig

HERE = pathlib.Path(__file__).resolve().parent
FROZEN = HERE.parent / "neon" / "candidate.py"
SHA256 = "39b02834eef0e2ecaac618134fe440f5d7b2436381224d298cc7bacbf7d36cc9"
PUBLIC = HERE.parents[1] / "results" / "window104-bench-inputs.tsv"


def replace_one(src, anchor, repl):
    if src.count(anchor) != 1:
        raise ValueError(f"ambiguous or missing source anchor {anchor!r}")
    return src.replace(anchor, repl, 1)


def instrument(src, native):
    setup = "    # 6. Relation storage"
    src = replace_one(src, setup, """    _probe("setup", k, N, M, L, fb_p, fb_log, fb_root, s, max_polys)
""" + setup)
    elim = "        nonlocal elim_pos\n"
    src = replace_one(src, elim, elim + """        _probe("eliminate", elim_pos, target_rels, rel_x, rel_mult, rel_facs, rel_masks, partials)
""")
    chunk = "            # 32-chunk scan"
    scores = "_inner.scores(native_family)" if native else "bytes(sieve)"
    src = replace_one(src, chunk, f"""            _probe("polynomial", polys_done, a, b, c_prime, a_indices, roots1, roots2)
            _probe("sieve", {scores})
""" + chunk)
    row_loop = "                for y, mask, val, factors in _inner.rows(" if native else "                for j in range(lo, hi):"
    src = replace_one(src, row_loop, """                _probe("chunk", polys_done, c_idx, thresh)
""" + row_loop)
    start = "                    if val == 1:\n                        x_mod ="
    return replace_one(src, start, """                    if val <= L:
                        _probe("row", polys_done, y, mask, val, factors)
""" + start)


def source_forms(src, suffix):
    src = src.split('\n\nif __name__ == "__main__":')[0] + "\n"
    native = replace_one(src, "def split(n:", "def _native_split(n:")
    active = "        active_indices = tile_indices + sieve_indices\n"
    native = replace_one(native, active, active + """        if num_fb > 800 or fb_max >= 16384:
            return _frozen_plain(n)
        native_family = _inner.family(fb_p, fb_log, a_indices, tile_indices, sieve_indices,
                                      M, P_tile, L, L_hbits)
""")
    begin = native.index("            # Build exact periodic presieve")
    end = native.index("            # 32-chunk scan", begin)
    native = native[:begin] + """            if a.bit_length() > 62 or abs(b).bit_length() > 62 or abs(c_prime).bit_length() > 119:
                return _frozen_plain(n)
            _inner.paint(native_family, roots1, roots2, a, b,
                         c_prime & ((1 << 64) - 1), c_prime >> 64)

""" + native[end:]
    begin = native.index("                for j in range(lo, hi):")
    end = native.index("                    if val == 1:\n                        x_mod =", begin)
    native = native[:begin] + """                for y, mask, val, factors in _inner.rows(native_family, lo, hi, thresh):
                    for idx, e in factors:
                        if e & 1:
                            mask ^= 1 << (idx + 1)

""" + native[end:]
    prelude = f'''import importlib.util
from pathlib import Path

def _load_copy(name, fname):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(fname))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

_inner = _load_copy("_neon_inner", "_neon_inner{suffix}")
_frozen_plain = _load_copy("_pinned_neon", "upstream.py").split

'''
    entry = """

def split(n):
    if 72 <= n.bit_length() <= 104:
        return _native_split(n)
    return _frozen_plain(n)
"""
    return {
        "candidate.py": prelude + native + entry,
        "audit_native.py": prelude + instrument(native, True) + entry,
        "audit_plain.py": instrument(src, False),
    }


def build(out):
    out = out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    raw = FROZEN.read_bytes()
    if hashlib.sha256(raw).hexdigest() != SHA256:
        raise ValueError("frozen upstream digest mismatch")
    suffix = sysconfig.get_config_var("EXT_SUFFIX")
    cmd = ["cc", "-std=gnu11", "-O3", "-fPIC", "-Wall", "-Wextra", "-Werror"]
    if sys.platform == "darwin":
        cmd.extend(["-bundle", "-undefined", "dynamic_lookup"])
    else:
        cmd.append("-shared")
    cmd.extend(["-I" + sysconfig.get_path("include"), str(HERE / "inner.c"),
                "-o", str(out / ("_neon_inner" + suffix))])
    subprocess.run(cmd, check=True)
    (out / "upstream.py").write_bytes(raw)
    for name, content in source_forms(raw.decode(), suffix).items():
        (out / name).write_text(content)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=pathlib.Path)
    build(parser.parse_args().out)
