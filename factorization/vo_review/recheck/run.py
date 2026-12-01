import argparse
import csv
import ctypes as c
import gzip
import hashlib
import json
import random
from pathlib import Path

HERE=Path(__file__).resolve().parent
U=c.c_uint64;P=c.c_void_p;MASK=(1<<64)-1
STATS="families polys cands full_rels lp1_rels lp2_rels lp2_splits lp_cycles deps_tested".split()
COUNTS=['attempts','all_families','all_polys']+[f'{p}_{x}' for p in ['narrow','wide'] for x in ['flagged','stored_full','stored_1lp','stored_2lp','saved_full','saved_1lp','saved_2lp']]
WITNESS='branch q_after_small log15 sieve_score gate_limit lp1 lp2 signed_x polynomial_index pos'.split()
class Stats(c.Structure):
    _fields_=[(k,U) for k in STATS]+[(k,c.c_uint32)for k in ['fb','M','n_tiles']]+[('mult_k',c.c_int32)]

def bind(lib,name,args,result):
    f=getattr(lib,name);f.argtypes,f.restype=args,result;return f

class Arm:
    def __init__(self,path,traced):
        self.lib=l=c.CDLL(str(path.resolve()))
        bind(l,'vo_siqs128_global_init',[],None)()
        self.ctx=bind(l,'vo_ctx128_create',[],P)()
        if not self.ctx: raise MemoryError(path)
        self.free=bind(l,'vo_ctx128_destroy',[P],None)
        self.probe=bind(l,'probe',[P,U,U,c.c_int,c.POINTER(Stats),c.POINTER(U)],None)
        self.traced=traced
        if traced:
            self.reset=bind(l,'trace_reset',[],None)
            self.get=bind(l,'trace_get',[c.POINTER(U),c.POINTER(U)],None)
    def run(self,row):
        n=int(row['n']);out=(U*8)()
        stats=Stats() if self.traced else None
        if self.traced:self.reset()
        self.probe(self.ctx,n>>64,n&MASK,not self.traced,c.byref(stats) if stats is not None else None,out)
        p,q=out[0]+(out[1]<<64),out[2]+(out[3]<<64)
        assert p*q==n and (p,q)==(int(row['p']),int(row['q'])) and out[4] in (1,2) and out[5] in (1,2)
        result=dict(p=p,q=q,a4p=out[4],a4q=out[5],extract_ns=out[6],complete_ns=out[7])
        if self.traced:
            counts=(U*len(COUNTS))();wit=(U*len(WITNESS))();self.get(counts,wit)
            result.update(zip(COUNTS,counts));result.update(zip(WITNESS,wit))
            result.update({k:getattr(stats,k)for k in STATS})
            result['signed_x']=c.c_int64(result['signed_x']).value
            if result['branch']:
                assert result['log15']-result['sieve_score']>result['gate_limit']
                cofactor=result['lp1']*result['lp2']
                assert result['q_after_small']%cofactor==0
        return result

def main():
    ap=argparse.ArgumentParser()
    for v in ('build','inputs','out'):ap.add_argument('--'+v,type=Path,required=True)
    args=ap.parse_args()
    with args.inputs.open() as f:rows=list(csv.DictReader(f,delimiter='\t'))
    args.out.mkdir(exist_ok=True,parents=True)
    arms={};meta={}
    for name in ['base','open','trace_base','trace_open']:
        path=args.build/('lib'+name+'.dylib')
        arms[name]=Arm(path,'trace' in name);meta[name]=hashlib.sha256(path.read_bytes()).hexdigest()
    try:
        fields=['panel','idx','bits','n','arm','p','q','a4p','a4q']
        with (args.out/'trace.tsv').open('w')as f:
            w=csv.DictWriter(f,fieldnames=fields+STATS+COUNTS+WITNESS,delimiter='\t',lineterminator='\n',extrasaction='ignore')
            w.writeheader()
            for row in rows:
                for name in ('base','open'):
                    result=arms['trace_'+name].run(row)
                    assert result['attempts']>=1 and (name=='open' or not result['branch'])
                    w.writerow({**row,**result,'arm':name})
        for name in ['base','open']:
            arms[name].run(rows[0])
        with gzip.open(args.out/'calls.tsv.gz','wt')as f:
            w=csv.DictWriter(f,fieldnames=fields+['rep','slot','extract_ns','complete_ns'],delimiter='\t',lineterminator='\n')
            w.writeheader()
            for rep in range(8):
                indices=list(range(len(rows)));random.Random(0x436e1290+rep).shuffle(indices)
                for ix in indices:
                    row=rows[ix]
                    for slot in range(2):
                        name=['base','open'][(ix+slot+rep)%2]
                        result=arms[name].run(row)
                        w.writerow({**row,**result,'arm':name,'rep':rep,'slot':slot})
        (args.out/'libraries.json').write_text(json.dumps(meta,indent=2)+'\n')
    finally:
        for a in arms.values():a.free(a.ctx)
if __name__=='__main__':main()
