"""Fifth exact-width panel, excluding all prior large prime labels and moduli."""
from unittest.mock import patch
import panel
from study import HERE,read_rows,freeze,sha

def main():
    phases=("discovery","confirmation","merge","end");seeds=(2019641,2019683)
    rec=[r for name in phases for r in read_rows(HERE/f"{name}_inputs.tsv.gz")]
    seen={r["n_hex"] for r in rec}
    tails={int(s.split("^")[0],16) for r in rec for s in r["factors"].split(",") if int(s.split("^")[0],16)>997}
    original=panel.proven_prime
    def fresh(bits,rng,proof,used):
        if not used:used.update(tails)
        return original(bits,rng,proof,used)
    with patch.object(panel,"SEEDS",{"overlap":seeds}),patch.object(panel,"proven_prime",fresh):
        panel.generate()
    source=HERE/"overlap_inputs.tsv.gz";rows=read_rows(source)
    fresh_tails=[int(s.split("^")[0],16) for r in rows for s in r["factors"].split(",") if int(s.split("^")[0],16)>997]
    assert len(seen)==800 and len(tails)==600 and len(rows)==len({r["n_hex"] for r in rows})==200
    assert not seen&{r["n_hex"] for r in rows} and len(fresh_tails)==len(set(fresh_tails))==150 and not set(fresh_tails)&tails
    freeze(HERE/"overlap_panel.json",dict(seeds=seeds,cases=200,formal=160,warm=40,large_primes=len(fresh_tails),
       excluded_moduli=len(seen),excluded_tail_primes=len(tails),source=sha(source.read_bytes()),
       generator=sha((HERE/"panel.py").read_bytes()),wrapper=sha((HERE/"overlap_panel.py").read_bytes()),
       protocol=sha((HERE/"overlap_protocol.md").read_bytes()),
       excluded_manifests={f"{name}_inputs.tsv.gz":sha((HERE/f"{name}_inputs.tsv.gz").read_bytes()) for name in phases}))

if __name__=="__main__":main()
