"""Compare graph-kernel completion from identical, resident, fully stripped SIQS residual tapes."""
import argparse
from array import array
from collections import Counter,defaultdict
import csv
import ctypes as ct
import gzip
import hashlib
import json
import sys
from math import gcd
from pathlib import Path
from statistics import median
from time import perf_counter_ns
from peel_compare_build import HERE,OUT,sha

TRACE=Path('/private/tmp/qs-twolp-capture/final20/capture_rows.tsv.gz')
PEEL=Path('/private/tmp/qs-two-lp-theory-peel/peel.dylib')
U=ct.c_uint64
B=ct.c_uint8
P=ct.POINTER(U)
PB=ct.POINTER(B)
P32=ct.POINTER(ct.c_uint32)
SZ=ct.c_size_t
PP32=ct.POINTER(P32)
MODES=('native','peel')


def table(path,rows):
    with path.open('w') as handle:
        writer=csv.DictWriter(handle,list(rows[0]),delimiter='\t',lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def read_table(path):
    with path.open() as f:
        return list(csv.DictReader(f,delimiter='\t'))


def prepare(trace):
    OUT.mkdir(exist_ok=True)
    stream={r['n_hex']:r for r in read_table(HERE/'capture_streams.tsv')}
    tapes={h:array('Q') for h in stream}
    scan={h:int(r['R']) for h,r in stream.items()}
    assert array('Q').itemsize==8 and sys.byteorder=='little'
    with gzip.open(trace,'rt') as f:
        names=next(f).rstrip().split('\t')
        ih,iseq,ir=[names.index(k) for k in ('n_hex','seq','rest_hex')]
        for row in f:
            s=row.split('\t',ir+1)
            h=s[ih]
            rest=int(s[ir],16)
            assert int(s[iseq])==len(tapes[h])+1
            tapes[h].append(rest if rest<=scan[h] else 0)
    details={}
    for h,data in tapes.items():
        assert len(data)==int(stream[h]['eval_rows'])
        path=OUT/(h+'.u64')
        path.write_bytes(data.tobytes())
        details[h]=dict(rows=len(data),encoded_nonzero=sum(v!=0 for v in data),sha256=sha(path))
    archive=HERE/'peel_compare-tapes.u64.gz'
    with archive.open('wb') as packed, gzip.GzipFile(fileobj=packed,mode='wb',mtime=0,compresslevel=3) as dest:
        for h in details:
            dest.write((OUT/(h+'.u64')).read_bytes())
    config=dict(raw_capture=sha(trace),streams=sha(HERE/'capture_streams.tsv'),tapes=details,
                unsigned_word_format='little-endian u64, stream order given by tapes keys',archive=sha(archive))
    (HERE/'peel_compare-tapes.json').write_text(json.dumps(config,indent=2)+'\n')


def restore():
    OUT.mkdir(exist_ok=True)
    pin=json.loads((HERE/'peel_compare-tapes.json').read_text())
    archive=HERE/'peel_compare-tapes.u64.gz'
    assert sys.byteorder=='little' and sha(archive)==pin['archive']
    with gzip.open(archive,'rb') as source:
        for h,desc in pin['tapes'].items():
            raw=source.read(8*desc['rows'])
            assert hashlib.sha256(raw).hexdigest()==desc['sha256']
            (OUT/(h+'.u64')).write_bytes(raw)
        assert not source.read(1)


def oracle_info():
    # Solver inputs and output arrays never contain the oracle's edge labels or witnesses.
    with gzip.open(HERE/'theory_certificates.tsv.gz','rt') as f:
        cert={r['n_hex']:r for r in csv.DictReader(f,delimiter='\t') if r['mode']=='all'}
    need={h:{int(i) for i in r['sequences'].split(',')} for h,r in cert.items()}
    oracle=defaultdict(dict)
    witnesses=defaultdict(dict)
    with gzip.open(HERE/'capture_graph.tsv.gz','rt') as f:
        for r in csv.DictReader(f,delimiter='\t'):
            h=r['n_hex']
            assert r['native_kept']=='1'
            i=int(r['seq'])
            oracle[h][i]=(int(r['lp1']),int(r['lp2']))
            if i in need[h]:
                fb=dict(tuple(map(int,s.split('^'))) for s in filter(None,r['factors'].split(',')))
                witnesses[h][i]=(int(r['y_hex'],16),fb)
    assert all(set(witnesses[h])==need[h] for h in need)
    return cert,oracle,witnesses


class Kernels:
    def __init__(self,peel):
        pins=json.loads((HERE/'peel_compare-build.json').read_text())
        for key in ('native','basis'):
            assert sha(OUT/(key+'.dylib'))==pins[key]
        self.native=ct.CDLL(str(OUT/'native.dylib')).peel_native
        self.native.argtypes=[P,SZ,U,U,U,U,P,P,PB,P]
        self.native.restype=ct.c_int
        self.peel=ct.CDLL(str(peel)).theory_peel
        self.peel.argtypes=[P,SZ,U,U,U,ct.c_uint,P,P,PB,P]
        self.peel.restype=ct.c_int
        lib=ct.CDLL(str(OUT/'basis.dylib'))
        self.basis=lib.peel_basis
        self.basis.argtypes=[P,P,PB,SZ,PP32,ct.POINTER(SZ),ct.POINTER(SZ),ct.POINTER(SZ)]
        self.basis.restype=ct.c_int
        self.release=lib.peel_basis_free
        self.release.argtypes=[P32,SZ]
        self.release.restype=None

    def run(self,mode,case,passes):
        bits,Pmax,L,R=case['bounds']
        data,a,b,kind=case['io']
        n=len(data)
        # Match input residency and prefault output pages for either order.
        for buf in (a,b,kind):
            ct.memset(buf,0,ct.sizeof(buf))
        stats=(U*32)()
        output=P32()
        length,dim,accepted=SZ(),SZ(),SZ()
        args=(data,n,bits,Pmax,L,R,a,b,kind,stats) if mode=='native' else (data,n,Pmax,L,R,passes,a,b,kind,stats)
        fn=self.native if mode=='native' else self.peel
        t0=perf_counter_ns()
        success=fn(*args)
        t1=perf_counter_ns()
        complete=self.basis(a,b,kind,n,ct.byref(output),ct.byref(length),ct.byref(dim),ct.byref(accepted))
        t2=perf_counter_ns()
        assert success==complete==1
        payload=ct.string_at(output,length.value*4)
        self.release(output,length)
        metrics=dict(classify_ns=t1-t0,basis_ns=t2-t1,total_ns=t2-t0,rows=accepted.value,
                     dim=dim.value,support_terms=length.value-dim.value)
        return metrics,payload,list(stats)


def validate(mode,case,support,oracle,witnesses,cert,meta):
    data,a,b,kind=case['io']
    n=int(meta['n_hex'],16)
    classified=opaque=0
    for i,k in enumerate(kind):
        truth=oracle.get(i+1)
        if not k:
            assert mode=='peel' or truth is None
            continue
        classified+=1
        assert truth is not None
        assert a[i]*b[i]==data[i]==truth[0]*truth[1]
        if k==2:
            assert mode=='peel' and a[i]==1 and b[i]==data[i] and min(truth)>1
            opaque+=1
        else:
            assert k==1 and (a[i],b[i])==truth
    # This is the original useful dependency, reconstructed from returned labels.
    exponent=Counter()
    x=1
    for seq,(y,fb) in witnesses.items():
        i=seq-1
        assert kind[i]
        x=x*y%n
        exponent.update(fb)
        for v in (a[i],b[i]):
            if v>1:
                exponent[v]+=1
    assert all(v%2==0 for v in exponent.values())
    z=1
    for p,power in exponent.items():
        z=z*pow(p,power//2,n)%n
    assert x*x%n==z*z%n
    assert x==int(cert['x_hex'],16) and z==int(cert['z_hex'],16)
    g=next(v for v in (gcd(x-z,n),gcd(x+z,n)) if 1<v<n)
    assert g==int(cert['factor_hex'],16)
    assert {g,n//g}=={int(meta['p_hex'],16),int(meta['q_hex'],16)}
    return dict(classified=classified,opaque=opaque,witness_terms=len(witnesses),factor_hex=format(g,'x'),
                basis_sha256=hashlib.sha256(support).hexdigest())


def run(peel,passes):
    pin=json.loads((HERE/'peel_compare-tapes.json').read_text())
    meta={r['n_hex']:r for r in read_table(HERE/'capture_streams.tsv')}
    assert pin['streams']==sha(HERE/'capture_streams.tsv') and len(meta)==20
    kernels=Kernels(peel)
    cert,oracle,witnesses=oracle_info()
    cases={}
    for h,r in meta.items():
        path=OUT/(h+'.u64')
        assert sha(path)==pin['tapes'][h]['sha256']
        data=path.read_bytes()
        n=len(data)//8
        assert n==int(r['eval_rows'])
        cases[h]=dict(bounds=tuple(int(r[key]) for key in ('bits','fb_max','L','R')),
                      io=((U*n).from_buffer_copy(data),(U*n)(),(U*n)(),(B*n)()))
    # Small common warm-up exercises the rough-prime, anchor, square and distinct edge paths.
    words=[1,101,103,107,101*103,101*107,101**2,10007,0,101*103]
    n=len(words)
    warm=dict(bounds=(144,97,970,97*970),io=((U*n)(*words),(U*n)(),(U*n)(),(B*n)()))
    _,w0,_=kernels.run('native',warm,passes)
    _,w1,_=kernels.run('peel',warm,passes)
    assert w0==w1
    rows=[]
    checks={}
    for rep in range(3):
        heads=list(cases)
        heads=heads[rep:]+heads[:rep]
        for h in heads:
            index=list(cases).index(h)
            ordered=MODES if (index+rep)%2==0 else MODES[::-1]
            reference=None
            for slot,name in enumerate(ordered):
                detail,output,stats=kernels.run(name,cases[h],passes)
                if reference is None:
                    reference=output
                else:
                    assert reference==output,(h,rep,'canonical supports differ')
                if rep==0:
                    check=validate(name,cases[h],output,oracle[h],witnesses[h],cert[h],meta[h])
                    assert detail['rows']==check['classified']
                    check['work_counters']=stats
                    checks.setdefault(h,{})[name]=check
                assert hashlib.sha256(output).hexdigest()==checks[h][name]['basis_sha256']
                r=meta[h]
                rows.append(dict(n_hex=h,bits=r['bits'],seed=r['seed'],index=r['index'],repeat=rep,
                                 order=slot,arm=name,tape_rows=r['eval_rows'],**detail))
            print('matched',rep+1,meta[h]['bits'],meta[h]['seed'],meta[h]['index'],flush=True)
    table(HERE/'peel_compare-times.tsv',rows)
    bycase=[]
    for h,r in meta.items():
        row=dict(n_hex=h,bits=r['bits'],seed=r['seed'],index=r['index'],input_rows=r['eval_rows'])
        for mode in MODES:
            local=[v for v in rows if v['n_hex']==h and v['arm']==mode]
            for key in ('classify_ns','basis_ns','total_ns','rows','dim','support_terms'):
                row[mode+'_'+key]=int(median(v[key] for v in local))
        row['peel_native_time_ratio']=round(row['peel_total_ns']/row['native_total_ns'],6)
        bycase.append(row)
    table(HERE/'peel_compare-summary.tsv',bycase)
    (HERE/'peel_compare-check.json').write_text(json.dumps(dict(blind=sha(peel),passes=passes,
                repetitions=3,checks=checks),indent=2)+'\n')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=('prepare','restore','time'))
    parser.add_argument('--trace',type=Path,default=TRACE)
    parser.add_argument('--peel',type=Path,default=PEEL)
    args=parser.parse_args()
    if args.command=='prepare':
        prepare(args.trace)
    elif args.command=='restore':
        restore()
    else:
        run(args.peel,2)
