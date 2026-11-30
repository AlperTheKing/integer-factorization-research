"""Build the new holdout from its preregistered seeds, using only historical modulus identifiers."""
import json
import math
import random
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE.parent))
from mainline_moment.panel import Cert,PARI,draw_candidate_prime,encode,rows
from wider_sign.study import sha

SEEDS=(1687367,1687451)
WIDTHS=(198,202,206)
RULE='11c4647230e586705b23e94ec272dac1357235fb3370fc5612af9264665ee785'


def main():
    assert sha(HERE/'transfer_protocol.md')==RULE
    prior=json.loads((HERE/'root_panel-check.json').read_text())
    manifests={**prior['excluded_manifests'],'reference104/family_yield/root_panel_inputs.tsv':prior['inputs']}
    known=set()
    for name,pin in manifests.items():
        path=ROOT/name
        assert sha(path)==pin
        known.update(int(r['n_hex'],16) for r in rows(path) if int(r['n_hex'],16).bit_length() in WIDTHS)
    product=math.prod(known)
    prior_product=product
    out=[]
    cert=Cert(PARI)
    try:
        for seed in SEEDS:
            for width in WIDTHS:
                for group,count in [('balanced',2),('warm',1)]:
                    rng=random.Random(f'family-root-transfer/{seed}/{width}/{group}')
                    for i in range(count):
                        while True:
                            p,q=sorted(draw_candidate_prime(width//2,rng) for _ in range(2))
                            n=p*q
                            if p<q and n.bit_length()==width and math.gcd(product,n)==1:break
                        assert cert.prime(p) and cert.prime(q)
                        out.append(dict(seed=seed,bits=width,group=group,index=i,n_hex=f'{n:x}',p_hex=f'{p:x}',q_hex=f'{q:x}'))
                        product*=n
    finally:
        cert.close()
    assert len(out)==18 and math.gcd(prior_product,product//prior_product)==1
    path=HERE/'transfer_inputs.tsv'
    contents=encode(list(out[0]),out,False)
    if path.exists() and path.read_bytes()!=contents:raise ValueError('holdout changed')
    path.write_bytes(contents)
    receipt=dict(formal=12,warm=6,certified_factors=36,excluded_moduli=len(known),excluded_manifests=manifests,
                 pari=sha(PARI),panel=sha(path),generator=sha(Path(__file__)),rule=RULE)
    (HERE/'transfer_panel.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(f'12 formal, six warm, 36 PARI labels, coprime to {len(known)} older moduli')


if __name__=='__main__':main()
