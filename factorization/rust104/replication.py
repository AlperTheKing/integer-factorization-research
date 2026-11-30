"""Run the two frozen Rust methods and the established external reference on a public replication."""
import argparse
import csv
import hashlib
import random
import subprocess
from pathlib import Path
from bench import CASE_FIELDS, RUN_FIELDS, SHIFTS, WIDTHS, configs, labeled, run, verify

PANEL_HASH='935eb2db111783c6f9e845e17fb7cf39b05f6df3009991a278c70a5f3d1a7cda'
METHODS={'direct','residue-128',*(f'{s}-p{w}' for s in ('direct','residue128') for w in WIDTHS[1:])}


def launch(binary,manifest,out,wrapper,native):
    if hashlib.sha256(manifest.read_bytes()).hexdigest()!=PANEL_HASH:
        raise ValueError('unexpected replication panel')
    labels=labeled(manifest)
    if {(int(r['seed']),int(r['id']),int(r['bits'])) for r in labels.values()}!={(s,i,72+i%33) for s in (106003,106019) for i in range(66)}:
        raise ValueError('invalid seed or width coverage')
    hashes={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in (binary,wrapper,native)}
    with (out/'replication_runs.tsv').open('x') as summary,(out/'replication_cases.tsv').open('x') as details:
        w=csv.writer(summary,delimiter='\t',lineterminator='\n');w.writerow(RUN_FIELDS)
        items=csv.DictWriter(details,fieldnames=CASE_FIELDS,delimiter='\t',lineterminator='\n');items.writeheader()
        for phase in ('scalar','batch','one-n'):
            total=0
            for rep,rotation in enumerate(SHIFTS):
                # Preserve relative method order from the fixed primary protocol.
                order=configs(phase)
                random.Random(f'factor104-rust:{phase}:{rep}').shuffle(order)
                for mode,method,outer in order:
                    if method not in METHODS:continue
                    workers=int(method.rsplit('-p',1)[1]) if '-p' in method else outer
                    meta,rows=run(binary,manifest,mode,method,outer,rotation)
                    hits,brent,trial,digest=verify(labels,rows)
                    w.writerow([phase,rep,method,workers,rotation,len(rows),*meta,hits,len(rows)-hits,brent,trial,digest])
                    if phase!='batch':
                        for row in rows:items.writerow(dict(phase=phase,rep=rep,method=method,workers=workers,**row))
                    total+=len(rows)
                    summary.flush();details.flush()
            print(phase,total,'verified complete answers',flush=True)
    path=out/'replication_external.tsv'
    with path.open('x') as f:
        subprocess.run([str(wrapper),str(native),str(manifest)],stdout=f,check=True)
    with path.open() as f:
        observations=list(csv.DictReader(f,delimiter='\t'))
    keys={(int(r['rep']),r['n_hex']) for r in observations}
    if len(observations)!=9*len(labels) or keys!={(rep,h) for rep in range(9) for h in labels}:
        raise ValueError('incomplete external control')
    for r in observations:
        label=labels[r['n_hex']]
        if any(r[k]!=label[k] for k in ('id','seed','bits')) or min(int(r[k]) for k in ('cpu_ns','wall_ns'))<=0:
            raise ValueError('invalid external control record')
    if any(hashlib.sha256(p.read_bytes()).hexdigest()!=h for p,h in hashes.items()):
        raise ValueError('a benchmark executable changed during replication')
    print('external',len(observations),'verified complete answers',flush=True)
    for p,h in hashes.items():print(p.name,h,flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('binary','manifest','output','external_wrapper','native_control'):parser.add_argument(name,type=Path)
    a=parser.parse_args()
    launch(a.binary.resolve(),a.manifest,a.output,a.external_wrapper.resolve(),a.native_control.resolve())
