"""Render the supplementary driver from the unchanged timed Rust kernel."""
import hashlib
import json
import re
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
parent = here.parent
source = (parent/"bench.rs").read_bytes()
assert hashlib.sha256(source).hexdigest() == "e8eba9546ff39fd55430bc213c2f581c467fe26c2585b5437c1b259874933c89"
code = source.decode()

def include(path):
    return 'include!(' + json.dumps(str(path.resolve())) + ');'

code = re.sub(r'include!\("([^"]+)"\);', lambda m: include(parent/m[1]), code)

def replace(old,new):
    global code
    assert code.count(old)==1,old
    code = code.replace(old,new)

replace("const SPARSE24: [u64; 24] = masks(true);",
        include(here/"../../lossless_masks.rs") + "\nconst SPARSE24: [u64;24]=MASK24;")
replace("const SPARSE48: [u64; 48] = masks(true);","const SPARSE48:[u64;48]=MASK48;")
replace('"sparse24"','"safe24"')
replace('"sparse48"','"safe48"')
replace(r"full24\tsparse24\tfull48\tsparse48",r"full24\tsafe24\tfull48\tsafe48")
replace("check_masks(true, &SPARSE24);","validate_shape(&SPARSE24);")
replace("check_masks(true, &SPARSE48);","validate_shape(&SPARSE48);")
replace("pub(super) fn run(args: &[String]) {",
        include(here/"../../../../cm_stage2/pilot/check.rs") + "\n" + include(here/"local.rs") +
        '\npub(super) fn run(args: &[String]) {\nif args[1]=="local" { local_report(&args[2]); return; }')
Path(sys.argv[1]).write_text(code)
