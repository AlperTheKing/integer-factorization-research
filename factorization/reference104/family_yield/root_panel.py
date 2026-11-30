"""Generate the independent SIQS root-setup comparison inputs."""
import json
from pathlib import Path
import random
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent))
from mainline_moment.panel import Cert, PARI, draw_candidate_prime, encode, rows
from wider_sign.study import sha

WIDTHS = (198, 202, 206)
SEEDS = (1524001, 1524077)


def historical(receipt):
    frozen = json.loads(receipt.read_text())['excluded_manifests'] if receipt.exists() else None
    files = (sorted(ROOT/name for name in frozen) if frozen is not None else sorted(ROOT.rglob('*.tsv*')))
    known, primes, manifests = set(), set(), {}
    for path in files:
        if path == HERE/'root_panel_inputs.tsv' or not any(k in path.name for k in ('inputs','screened','corpus','fixture')):
            continue
        used = False
        for row in rows(path):
            h = row.get('n_hex')
            if h and int(h,16).bit_length() in WIDTHS:
                used = True
                known.add(int(h,16))
                primes.update(int(row[k],16) for k in ('p_hex','q_hex') if row.get(k))
        if used:
            manifests[str(path.relative_to(ROOT))] = sha(path)
    if frozen is not None and manifests != frozen:
        raise ValueError('historical exclusion manifest changed')
    return known, primes, manifests


def main():
    receipt = HERE/'root_panel-check.json'
    known, used_primes, manifests = historical(receipt)
    prior_n, prior_p = len(known), len(used_primes)
    panel = []
    cert = Cert(PARI)
    try:
        for seed in SEEDS:
            for bits in WIDTHS:
                for group,count in (('balanced',3),('warm',1)):
                    rng = random.Random(f'root-kernel/{seed}/{bits}/{group}')
                    for index in range(count):
                        while True:
                            p,q = sorted(draw_candidate_prime(bits//2,rng) for _ in range(2))
                            n = p*q
                            if p<q and n.bit_length()==bits and n not in known and not {p,q} & used_primes:
                                break
                        assert cert.prime(p) and cert.prime(q)
                        known.add(n); used_primes.update((p,q))
                        panel.append(dict(seed=seed,bits=bits,group=group,index=index,
                                          n_hex=f'{n:x}',p_hex=f'{p:x}',q_hex=f'{q:x}'))
    finally:
        cert.close()
    assert len(known)-prior_n == 24 and len(used_primes)-prior_p == 48
    data = encode(list(panel[0]),panel,False)
    path = HERE/'root_panel_inputs.tsv'
    if path.exists() and path.read_bytes()!=data:
        raise ValueError('different existing panel')
    path.write_bytes(data)
    info = dict(formal=18,warm=6,new_certified_prime_factors=48,excluded_inputs=prior_n,
                excluded_prime_factors=prior_p,excluded_manifests=manifests,inputs=sha(path),
                generator=sha(Path(__file__)),design=sha(HERE/'root_panel_protocol.md'),pari=sha(PARI))
    receipt.write_text(json.dumps(info,indent=2)+'\n')
    print(f'18 formal products, six warm-ups, 48 new PARI-proved labels; {prior_n} earlier products excluded.')

if __name__=='__main__':
    main()
