"""Verify the published Yamaquasi reference on PARI-labelled unused fixtures and audit worker counts."""
import csv
import json
import os
import subprocess
from pathlib import Path

from yama_build import HERE, OUT, digest

RUNNER = Path('/private/tmp/qs-early-square-runner/runner')
A4 = Path('/private/tmp/pairproof-a4-01/liba4pair.dylib')


def main():
    with (HERE/'native-fixtures.tsv').open() as f:
        fixtures = [r for r in csv.DictReader(f,delimiter='\t') if r['bits'] in ('198','206')]
    assert len(fixtures) == 2
    ledger = []
    for variant in ('release','qa'):
        mount = OUT/('' if variant == 'release' else 'qa')
        for cap in (1,2):
            env = dict(os.environ,PAIRPROOF_REFERENCES=str(mount),A4PAIR_LIB=str(A4),RAYON_NUM_THREADS='16')
            proc = subprocess.run([RUNNER,'retained'+str(cap)],input=''.join(r['n_hex']+'\n' for r in fixtures),
                                  env=env,text=True,capture_output=True,check=True,timeout=120)
            lines = proc.stdout.strip().splitlines()
            evidence = [line.split()[1:] for line in proc.stderr.splitlines() if line.startswith('YAMA_THREADS ')]
            assert len(lines)==2 and len(evidence)==(2 if variant=='qa' else 0),proc.stderr
            for i,(r,line) in enumerate(zip(fixtures,lines)):
                mode,n,p,q,_,_,ps,qs,_,_=line.split()
                assert mode=='retained'+str(cap)
                assert (n,p,q,ps,qs) == (r['n_hex'],r['p_hex'],r['q_hex'],'2','2')
                assert int(p,16)*int(q,16)==int(n,16)
                row = dict(variant=variant,cap=cap,bits=r['bits'],n_hex=n,p_hex=p,q_hex=q,p_a4=ps,q_a4=qs)
                if variant=='qa':
                    observed,caller,child,peak,created,base,os_peak=map(int,evidence[i])
                    assert observed==cap and caller>0 and peak==cap and created==cap-1
                    assert (child==0) if cap==1 else (child>0)
                    assert base==(1 if i==0 else cap) and os_peak==cap,(base,os_peak)
                    row.update(caller_families=caller,child_families=child,peak_sieving=peak,
                               spawned_workers_since_process_start=created,threads_entering=base,
                               sampled_peak_os_threads=os_peak)
                ledger.append(row)
    manifest=json.loads((OUT/'build.json').read_text())
    for v,d in manifest['outputs'].items():
        assert d['sha256']==digest(OUT/('' if v=='release' else 'qa')/'retained.dylib')
    data=dict(upstream=manifest['revision'],neon_guards=manifest['neon_guards'],
              rustflags=manifest['rustflags'],sha256={v:d['sha256'] for v,d in manifest['outputs'].items()},
              runner=digest(RUNNER),a4=digest(A4),fixtures=digest(HERE/'native-fixtures.tsv'),checks=ledger)
    (HERE/'yama_check.json').write_text(json.dumps(data,indent=2)+'\n')
    for r in ledger:
        print(r['variant'],r['cap'],r['bits'],r.get('sampled_peak_os_threads','-'),r.get('child_families','-'))


if __name__=='__main__':
    main()
