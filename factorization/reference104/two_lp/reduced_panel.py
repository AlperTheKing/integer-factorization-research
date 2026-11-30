"""Generate the fresh matched factor-base contraction panel and prove its factor labels."""
import json
from pathlib import Path
import random
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from mainline_moment.panel import Cert, PARI, draw_candidate_prime, encode, rows
from wider_sign.study import sha

WIDTHS=(144,168,192)
SEEDS=(1425907,1425979)
PER_STRATUM=6


def main():
    target=HERE/'reduced_inputs.tsv';previous=set();seen_files=[]
    for file in sorted(HERE.parents[1].rglob('*.tsv*')):
        if file==target or not any(s in file.name for s in ('inputs','screened','corpus')):continue
        seen_files.append(file)
        for item in rows(file):
            n=item.get('n_hex')
            if n and len(n)*4 in WIDTHS:previous.add(int(n,16))
    initial=len(previous);primes=set();cases=[];cert=Cert(PARI)
    try:
        for seed in SEEDS:
            for width in WIDTHS:
                for group,count in (('balanced',PER_STRATUM),('warm',1)):
                    rng=random.Random(f'reduced-base/{seed}/{width}/{group}')
                    for idx in range(count):
                        while True:
                            p,q=sorted(draw_candidate_prime(width//2,rng) for _ in range(2));n=p*q
                            if p<q and n.bit_length()==width and n not in previous and p not in primes and q not in primes:break
                        assert cert.prime(p) and cert.prime(q)
                        previous.add(n);primes.update((p,q))
                        cases.append(dict(seed=seed,bits=width,group=group,index=idx,n_hex=f'{n:x}',p_hex=f'{p:x}',q_hex=f'{q:x}'))
    finally:cert.close()
    assert len(previous)-initial==42 and len(primes)==84
    data=encode(list(cases[0]),cases,False)
    if target.exists() and target.read_bytes()!=data:raise ValueError('existing reduced panel differs')
    target.write_bytes(data)
    result={'inputs':sha(target),'generator':sha(Path(__file__)),'protocol':sha(HERE/'reduced_protocol.md'),
            'pari':sha(PARI),'distinct_certified_factors':len(primes),'distinct_inputs':42,'measured_inputs':36,
            'historical_manifest_count':len(seen_files),'distinct_historical_moduli_at_these_widths':initial}
    (HERE/'reduced_panel-check.json').write_text(json.dumps(result,indent=2)+'\n')
    print('Proved both factors of',len(cases),'products; no overlap with',initial,'prior moduli of matching widths.')

if __name__=='__main__':main()
