"""Generate a fresh panel with the established algorithm and disjoint tail primes."""
from unittest.mock import patch
import panel
from study import HERE,read_rows,freeze,sha

SEEDS=(1996901,1996957)

def main():
    historical=[]; hash_map={}
    for phase in ("discovery","confirmation"):
        path=HERE/f"{phase}_inputs.tsv.gz"
        historical.extend(read_rows(path));hash_map[path.name]=sha(path.read_bytes())
    seen={r["n_hex"] for r in historical}
    tails={int(pe.split("^")[0],16) for r in historical for pe in r["factors"].split(",") if int(pe.split("^")[0],16)>997}
    original=panel.proven_prime
    def fresh(bits,rng,cert,used):
        if not used:used.update(tails)
        return original(bits,rng,cert,used)
    with patch.object(panel,"SEEDS",{"merge":SEEDS}),patch.object(panel,"proven_prime",fresh):
        panel.generate()
    path=HERE/"merge_inputs.tsv.gz";cases=read_rows(path)
    assert len(cases)==len({r["n_hex"] for r in cases})==200
    assert all(r["n_hex"] not in seen for r in cases)
    new_tails=[int(pe.split("^")[0],16) for r in cases for pe in r["factors"].split(",") if int(pe.split("^")[0],16)>997]
    assert len(set(new_tails))==len(new_tails)==150 and not set(new_tails)&tails
    freeze(HERE/"merge_panel.json",dict(seeds=SEEDS,historical_moduli=len(seen),excluded_large_primes=len(tails),
        fresh_large_primes=len(new_tails),formal=160,warm=40,source_hashes=hash_map,inputs=sha(path.read_bytes()),
        generator=sha((HERE/"panel.py").read_bytes()),wrapper=sha((HERE/"merge_panel.py").read_bytes()),
        protocol=sha((HERE/"merge_protocol.md").read_bytes())))

if __name__=="__main__":main()
