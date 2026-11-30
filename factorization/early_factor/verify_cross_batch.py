"""Confirm both the direct binary hashes and the batch schedule at the timing boundaries."""
import json
import sys
from datetime import datetime, timezone

from cross_batch import MANIFEST, prepare
from cross_study import HERE, PIN, design, digest

phase = sys.argv[1]
if phase not in ("before", "after"):
    raise ValueError("choose before or after")
assert json.loads(PIN.read_text()) == design()
assert json.loads(MANIFEST.read_text()) == prepare()[1]
record = {"phase":phase, "utc":datetime.now(timezone.utc).isoformat(),
          "service_manifest_sha256":digest(PIN), "batch_manifest_sha256":digest(MANIFEST)}
with (HERE / f"cross_batch_{phase}.json").open("x") as file:
    json.dump(record, file, indent=2)
    file.write("\n")
