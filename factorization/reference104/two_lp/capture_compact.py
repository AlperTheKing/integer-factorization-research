"""Publish the admitted relation graph; keep full candidate and polynomial ledgers in scratch."""
import argparse
from collections import Counter,defaultdict
import csv
import ctypes
import gzip
import json
from math import isqrt,prod
from pathlib import Path
import shutil
from capture import OUT, ROWS, HERE, open_gz, line, primes, write_table
from capture_build import sha

GRAPH='n_hex seq poly x y_hex lp1 lp2 native_kept factors'.split()


def exact_prime_tester(maximum):
    # FLINT's word primality entry is deterministic. The portable fallback
    # exhausts all possible prime divisors through the integer square root.
    path=Path('/private/tmp/asal-flint-dev/prefix/lib/libflint.dylib')
    if path.is_file() and ctypes.sizeof(ctypes.c_ulong)==8:
        native=ctypes.CDLL(str(path)).n_is_prime
        native.argtypes=[ctypes.c_ulong];native.restype=ctypes.c_int
        def tested(n):
            assert 0<n<2**64
            return bool(native(n))
        return tested
    flags=primes(isqrt(maximum));small=[i for i,v in enumerate(flags) if v]
    def trial(n):
        if n<2:return False
        for p in small:
            if p*p>n:break
            if n%p==0:return n==p
        return True
    return trial


def factor_composite(maximum):
    path=Path('/private/tmp/asal-flint-dev/prefix/lib/libflint.dylib')
    if path.is_file() and ctypes.sizeof(ctypes.c_ulong)==8:
        class Factor(ctypes.Structure):
            _fields_=[('num',ctypes.c_int),('exp',ctypes.c_int*15),('p',ctypes.c_ulong*15)]
        lib=ctypes.CDLL(str(path));fn=lib.n_factor;fn.restype=None
        fn.argtypes=[ctypes.POINTER(Factor),ctypes.c_ulong,ctypes.c_int];f=Factor()
        def run(n):
            f.num=0;fn(ctypes.byref(f),n,1)
            listed=sorted(f.p[i] for i in range(f.num) for _ in range(f.exp[i]));assert prod(listed)==n
            return listed
        return run
    flags=primes(isqrt(maximum));small=[i for i,v in enumerate(flags) if v]
    def trial(n):
        result=[]
        for p in small:
            if p*p>n:break
            while not n%p:result.append(p);n//=p
        if n>1:result.append(n)
        return result
    return trial


def check_graph(dest,stats):
    streams={r['n_hex']:r for r in stats};limit=max(int(r['L']) for r in stats)
    prime=primes(limit);count=Counter();last={}
    with gzip.open(dest/'capture_graph.tsv.gz','rt') as f:
        for r in csv.DictReader(f,delimiter='\t'):
            n=r['n_hex'];s=streams[n];pn,pb=int(r['lp1']),int(r['lp2']);seq=int(r['seq']);poly=int(r['poly'])
            assert 1<=pn<=pb<=int(s['L']) and all(t==1 or int(s['fb_max'])<t and prime[t] for t in (pn,pb))
            assert seq>last.get(n,(0,0))[0] and poly>=last.get(n,(0,0))[1];last[n]=seq,poly
            norm=pn*pb;old=-2
            for part in r['factors'].split(','):
                p,e=map(int,part.split('^'));assert p>old and e>0 and (p==-1 or 2<=p<=int(s['fb_max']) and prime[p]);old=p;norm*=p**e
            assert int(r['y_hex'],16)**2-int(s['signed_k'])*int(n,16)==norm
            kind='duplicate' if r['native_kept']=='0' else ('smooth' if pb==1 else 'single' if pn==1 else 'double')
            count[n,kind]+=1
    for n,s in streams.items():
        assert all(count[n,kind]==int(s[kind]) for kind in ('smooth','single','double','duplicate'))
        assert {s['p_status'],s['q_status']}<={'1','2'} and int(s['p_hex'],16)*int(s['q_hex'],16)==int(n,16)


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--src',type=Path,default=OUT/'final20')
    ap.add_argument('--dest',type=Path,default=HERE);ap.add_argument('--verify-only',action='store_true');a=ap.parse_args()
    if a.verify_only:
        with (a.dest/'capture_streams.tsv').open() as f:stats=list(csv.DictReader(f,delimiter='\t'))
        check_graph(a.dest,stats);print('Verified compact signed graph');return
    pin=json.loads((a.src/'capture-check.json').read_text());assert all(sha(a.src/k)==h for k,h in pin['archives'].items())
    raw=a.src/'capture_rows.tsv.gz';out=a.dest/'capture_graph.tsv.gz';shutil.copyfile(a.src/'capture_streams.tsv',a.dest/'capture_streams.tsv')
    with (a.dest/'capture_streams.tsv').open() as f:stats=list(csv.DictReader(f,delimiter='\t'))
    witnesses={};counter=Counter();accepted=0
    maximum=max(int(r['L'])**2 for r in stats)
    is_prime=exact_prime_tester(maximum);split=factor_composite(maximum)
    ext_out=a.src/'capture_extension.tsv.gz'
    with gzip.open(raw,'rt') as src,open_gz(out) as graph,open_gz(ext_out) as extra:
        line(extra,['n_hex','seq','poly','x','rest_hex','lp1','lp2','y_hex','factors'])
        line(graph,GRAPH);reader=csv.DictReader(src,delimiter='\t')
        for r in reader:
            if r['accepted']=='1':
                accepted+=1;line(graph,(r[k] for k in GRAPH));p,q=int(r['lp1']),int(r['lp2'])
                kind='smooth' if q==1 else 'single' if p==1 else 'square' if p==q else 'double'
            else:
                v=int(r['rest_hex'],16);R,L=int(r['R']),int(r['L'])
                if v<=R:
                    assert v>L and is_prime(v),('unexpected native in-bound rejection',r)
                kind='rejected_in_R' if v<=R else 'above_L_squared'
                if R<v<=L*L:
                    if is_prime(v):kind='complement_prime'
                    else:
                        factors=split(v)
                        assert all(t>int(r['fb_max']) and is_prime(t) for t in factors)
                        if len(factors)==2 and factors[-1]<=L:
                            kind='complement_double';a1,b1=factors
                            line(extra,[r[k] for k in ('n_hex','seq','poly','x','rest_hex')]+[a1,b1,r['y_hex'],r['factors']])
                        else:kind='complement_disallowed_composite'
            key=(r['n_hex'],kind);counter[key]+=1
            if key not in witnesses:witnesses[key]=dict(r)
    write_table(a.dest/'capture_witnesses.tsv',['kind',*ROWS],[[kind,*(r[k] for k in ROWS)] for (_,kind),r in witnesses.items()])
    write_table(a.dest/'capture_ranges.tsv',['n_hex','class','count'],[[*k,n] for k,n in sorted(counter.items())])
    check_graph(a.dest,stats)
    name='capture_graph.tsv.gz';info={'full_scratch':str(a.src),'raw_archives':pin['archives'],'scratch_extension_sha256':sha(ext_out),'traced_build':pin['build'],
        'raw_generation_source':pin['capture'],'compact_builder':sha(Path(__file__)),'runner':pin['runner'],'panel':pin['source_panel'],
        'rejected_inside_R_verified_as_primes_above_L':sum(v for (_,k),v in counter.items() if k=='rejected_in_R'),
        'full_evaluations':pin['evaluations'],'public_graph_rows':accepted,'streams':len(stats),
        'public_files':{k:sha(a.dest/k) for k in [name,'capture_ranges.tsv','capture_witnesses.tsv','capture_streams.tsv']}}
    (a.dest/'capture-check.json').write_text(json.dumps(info,indent=2)+'\n');print(accepted,'independently reconstructed public relations;',out.stat().st_size,'compressed bytes')

if __name__=='__main__':main()
