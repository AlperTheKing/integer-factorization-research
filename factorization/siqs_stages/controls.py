"""Relink the retained scalar TIFA package with precisely the same complete service."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "power_dispatch"
STOCK = Path("/tmp").resolve() / "factor-power-dispatch/stock_tifa/driver"
RETAINED = STOCK.parent / "retained/driver"
LIB = Path("/tmp").resolve() / "tifa104-release052-expanded/libtifa-fast.a"
PACKAGE = "8900f3574ee1562e41cd787dafeb6c9f96b850187f9f9ac370226ea7537b92ed"


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def build():
    original = json.loads((PREVIOUS/"tifa_build.json").read_text())
    command = original["command"][:]
    assert sha(LIB) == PACKAGE and sha(STOCK) == original["driver_hash"]
    assert command[-1] == str(STOCK) and command.count(original["archive"]) == 1
    command[command.index(original["archive"])] = str(LIB)
    command[-1] = str(RETAINED)
    RETAINED.parent.mkdir(exist_ok=True)
    subprocess.run(command, check=True)
    receipt = dict(command=command, archive=PACKAGE, driver=sha(RETAINED), stock=sha(STOCK))
    (HERE/"controls.json").write_text(json.dumps(receipt, indent=2)+"\n")


if __name__ == "__main__":
    build()
