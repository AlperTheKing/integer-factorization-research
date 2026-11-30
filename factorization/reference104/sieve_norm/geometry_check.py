"""Short GMP case, factor, bit-gate and same-plane equality checks with separate QA images."""
import argparse
import csv
import ctypes as c
import json
import os
from pathlib import Path
import random
import subprocess
import sys
from geometry_build import HERE, sha
sys.path.insert(0,str(HERE.parent/'wide_prefix'))
from prelude_check import P, Z

NAMES='attempts polys cells native selected added lost raw biased flat'.split()

def child(a):
    r=json.loads(a.row)
    lib=c.CDLL(str(a.lib));fn=lib.parallel_factor
    fn.argtypes=[P,P,P,c.c_uint]
    g=c.CDLL('/opt/homebrew/opt/gmp/lib/libgmp.dylib')
    init,clear,parse,text=[getattr(g,'__gmpz_'+k) for k in ('init','clear','set_str','get_str')]
    text.argtypes=[c.c_void_p,c.c_int,P];text.restype=c.c_void_p
    a4=c.CDLL('/private/tmp/pairproof-a4-01/liba4pair.dylib').a4pair_mpz;a4.argtypes=[P]
    n,p,q=Z(),Z(),Z()
    for z in (n,p,q): init(c.byref(z))
    try:
        assert parse(c.byref(n),r['n'].encode(),16)==0
        assert fn(c.byref(n),c.byref(p),c.byref(q),r['cap'])==1
        pair=[];status=[]
        for z in (p,q):
            b=c.create_string_buffer(128);text(b,16,c.byref(z))
            pair.append(int(b.value,16));status.append(a4(c.byref(z)))
        assert sorted(pair)==[int(r['p_hex'],16),int(r['q_hex'],16)] and all(v in (1,2) for v in status)
        r.update(a4=status)
        if a.qa:
            counters=(c.c_uint64*len(NAMES))();lib.geometry_audit(counters)
            r.update(zip(NAMES,counters))
            assert r['polys']==32 and r['cells']>0 and r['selected']==r['native']+r['added']-r['lost']
            if 'flat' in str(a.lib):
                assert r['flat']==32 and r['added']==r['lost']==0
    finally:
        for z in (n,p,q): clear(c.byref(z))
    print(json.dumps(r))

def main(a):
    data=list(csv.DictReader((HERE.parent/'wide_prefix/level_confirmation_inputs.tsv').open(),delimiter='\t'))
    look={r['n_hex']:r for r in data}
    corpus=[]
    for bits in ('144','168','192'):
        rows=[r for r in data if r['group']=='balanced' and r['bits']==bits]
        corpus.append(rows[0])
    extra=next(r for r in data if r['n_hex']=='8e4b50dd54f74e3c0b64fcc741263cc52253')
    corpus.append(extra)
    info=json.loads((a.base/'geometry-build.json').read_text())
    for name,build in info['builds'].items(): assert sha(a.base/name/'retained.dylib')==build['sha256']
    src=c.CDLL(str(a.base/'qa_shape/retained.dylib')).geometry_test_word
    src.argtypes=[c.c_uint64,c.c_uint];src.restype=c.c_uint64
    rng=random.Random(849025)
    words=[0,2**64-1,0x7f807e8101ff0005,0x78797a7b7c7d7e7f]
    words.extend(int.from_bytes(bytes(range(b,b+8)),'little') for b in range(0,256,8))
    words.extend(rng.getrandbits(64) for _ in range(16))
    for w in words:
        for t in range(256):
            expected=sum(0x80<<(8*i) for i in range(8) if (w>>(8*i))&255>=t)
            assert src(w,t)==expected,(w,t)
    out=[]
    for row in corpus:
        for cap in (1,2):
            for mode in ('shape','flat','qa_shape','qa_flat'):
                payload=dict(bits=row['bits'],n=row['n_hex'],p_hex=row['p_hex'],q_hex=row['q_hex'],cap=cap,mode=mode)
                cmd=[sys.executable,'-B',__file__,'--lib',str(a.base/mode/'retained.dylib'),'--row',json.dumps(payload)]
                if mode.startswith('qa_'):cmd.append('--qa')
                run=subprocess.run(cmd,check=True,capture_output=True,text=True,timeout=30)
                out.append(json.loads(run.stdout))
    assert sum(int(r.get('added',0)) for r in out)>0 and sum(int(r.get('lost',0)) for r in out)>0
    (HERE/'geometry-check.json').write_text(json.dumps(dict(word_masks_checked=len(words)*256,records=out),indent=2)+'\n')
    print({tag:sum(int(r.get(tag,0)) for r in out) for tag in ('polys','cells','added','lost','raw','biased','flat')})
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--base',type=Path,default=Path('/private/tmp/qs-norm-geometry'))
    ap.add_argument('--lib',type=Path);ap.add_argument('--row');ap.add_argument('--qa',action='store_true')
    a=ap.parse_args()
    if a.lib:child(a)
    else:main(a)
