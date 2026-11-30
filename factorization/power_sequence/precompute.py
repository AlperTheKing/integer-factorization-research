"""Regenerate both static CRT table stages in isolation, without touching pinned files."""
import json
from pathlib import Path
import resource
import tempfile
import time

from valuation_build import generate
from broad_image_build import build
from panels import HERE
from study import sha


def main():
    with tempfile.TemporaryDirectory(prefix="power-tables-offline-") as tmp:
        root=Path(tmp)
        base=root/"valuation_tables.rs"
        t=time.perf_counter(); cpu=time.process_time()
        generate(base)
        mid=time.perf_counter(); mid_cpu=time.process_time()
        meta=build(root,base)
        stop=time.perf_counter(); stop_cpu=time.process_time()
        frozen=json.loads((HERE/"broad_image_build.json").read_text())
        assert meta["source_table"]==frozen["source_table"] and meta["algebra_sha"]==frozen["algebra_sha"]
        assert sha(base.read_bytes())==frozen["base_table"]
        receipt=dict(known_degree_wall_s=mid-t,known_degree_cpu_s=mid_cpu-cpu,
            extension_wall_s=stop-mid,extension_cpu_s=stop_cpu-mid_cpu,
            total_wall_s=stop-t,total_cpu_s=stop_cpu-cpu,peak_RSS_native_units=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            host_RSS_unit="bytes on macOS",payload_bytes=meta["array_bytes"],table_sha256=meta["source_table"],
            algebra_sha256=meta["algebra_sha"])
        (HERE/"precompute.json").write_text(json.dumps(receipt,indent=2)+"\n")
        print(receipt)


if __name__=="__main__":
    main()
