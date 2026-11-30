"""Run the QA scanner on biased and deliberately saturated raw byte storage."""
import csv
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from geometry_build import HERE, once

def main():
    a=Path('/private/tmp/qs-norm-geometry')
    build=json.loads((a/'geometry-build.json').read_text())
    rows=list(csv.DictReader((HERE.parent/'wide_prefix/level_confirmation_inputs.tsv').open(),delimiter='\t'))
    label=next(r for r in rows if r['bits']=='144' and r['group']=='balanced')
    evidence=[]
    with tempfile.TemporaryDirectory() as tmp:
        for name in ('qa_flat','qa_shape'):
            dest=Path(tmp)/name;dest.mkdir()
            original=a/name/'geometry_main.c';local=dest/'forced_raw.c'
            marker='static void siqs_sieve_polynomial(siqs_ctx_t *ctx, siqs_poly_t *poly) {'
            local.write_text(once(original.read_text(),marker,marker+'''
  /* QA: the conservative raw/saturating storage is mathematically valid for every family. */
  ctx->params.sieve_raw_scores=1;
  ctx->params.sieve_saturating=1;
'''))
            selector=a/name/'librust_quarter.dylib'
            shutil.copyfile(selector,dest/selector.name)
            cmd=build['builds'][name]['command'].copy()
            cmd[cmd.index(str(original))]=str(local);cmd[-1]=str(dest/'retained.dylib')
            subprocess.run(cmd,check=True)
            payload=dict(bits=label['bits'],n=label['n_hex'],p_hex=label['p_hex'],q_hex=label['q_hex'],cap=1,mode=name)
            run=subprocess.run([sys.executable,'-B',HERE/'geometry_check.py','--lib',cmd[-1],
                                '--qa','--row',json.dumps(payload)],check=True,capture_output=True,text=True)
            r=json.loads(run.stdout)
            assert r['raw']==r['polys']==32 and r['biased']==0
            evidence.append(r)
    (HERE/'geometry-raw-check.json').write_text(json.dumps(evidence,indent=2)+'\n')
    print([(r['mode'],r['cells'],r['added'],r['lost'],r['flat']) for r in evidence])
if __name__=='__main__': main()
