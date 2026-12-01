"""Audit all supplementary returns and produce per-input paired timing statistics."""
import csv
import gzip
import math
import random
from collections import defaultdict
from pathlib import Path
from statistics import mean, median

HERE = Path(__file__).resolve().parent
CASES = {
    'supplement_primary': 'primary', 'supplement_confirmation': 'confirmation',
    'supplement_fresh': 'fresh', 'specialist_fresh': 'fresh',
    'specialist_confirmation': 'specialist', 'location_confirmation':'location',
    'location_stress':'fresh', 'matched_law':'law', 'dense_location':'location',
}
ARMS = {
    'supplement_primary':6, 'supplement_confirmation':6, 'supplement_fresh':11,
    'specialist_fresh':7, 'specialist_confirmation':7,
    'location_confirmation':9, 'location_stress':9, 'matched_law':5, 'dense_location':9,
}

def read(path):
    opener = gzip.open if path.suffix == '.gz' else open
    with opener(path, 'rt') as src:
        return list(csv.DictReader(src, delimiter='\t'))

def interval(a,b,seed):
    rng=random.Random(seed)
    ratios=[]
    for _ in range(4000):
        numer=denom=0
        for _ in a:
            k=rng.randrange(len(a))
            numer+=a[k]
            denom+=b[k]
        ratios.append(numer/denom)
    ratios.sort()
    return sum(a)/sum(b), ratios[99], ratios[3899]

def audit(name, labels):
    rows=read(HERE/f'{name}.tsv.gz')
    data=defaultdict(list)
    for r in rows:
        n=int(r['n'])
        p,q=labels[n]
        assert (int(r['p']),int(r['q'])) == (p,q)
        assert int(r['bits']) == n.bit_length()
        assert int(r['inclusive_ns']) >= int(r['extract_ns'])
        data[n,r['arm']].append(r)
    arms=sorted({a for n,a in data})
    assert len(arms)==ARMS[name] and len(rows)==len(arms)*len(labels)*3
    compact={}
    for n in labels:
        for a in arms:
            r=sorted(data[n,a], key=lambda x:int(x['pass']))
            assert list(map(lambda x:int(x['pass']),r))==[0,1,2]
            assert len({x['source'] for x in r})==1
            compact[n,a]=[median(int(x[k]) for x in r) for k in ('extract_ns','inclusive_ns')]
            compact[n,a].append(int(r[0]['source']=='probe'))
        for i in range(3):
            assert sorted(int(data[n,a][i]['slot']) for a in arms)==list(range(len(arms)))
    return compact,arms

def write(file,header,rows):
    with (HERE/file).open('w') as out:
        csv.writer(out, delimiter='\t',lineterminator='\n').writerows([header,*rows])

def main():
    labs={}
    for name in set(CASES.values()):
        labels={int(r['n']):(int(r['p']),int(r['q'])) for r in read(HERE/f'{name}_labels.tsv')}
        assert set(labels)=={int(r['n']) for r in read(HERE/f'{name}_inputs.tsv')}
        for n,(p,q) in labels.items():
            assert p<q and p*q==n
            assert all(all(v%d for d in range(2,1+math.isqrt(v))) for v in (p,q))
        labs[name]=labels
    # Width-32 sample space is small enough for independent random panels to
    # overlap by chance. Report overlaps; within each panel all inputs are distinct.
    reports=[]; intervals=[]; quartiles=[]; overlap=[]
    for pos,(tag,labname) in enumerate(CASES.items()):
        labels=labs[labname]
        comp,arms=audit(tag,labels)
        groups=defaultdict(list)
        for n,(p,q) in labels.items():groups[n.bit_length(),p.bit_length()].append(n)
        for (bits,pbits),ns in sorted(groups.items()):
            for a in arms:
                ext,full,hits=zip(*(comp[n,a] for n in ns))
                reports.append([tag,bits,pbits,a,len(ns),sum(hits),f'{mean(ext)/1000:.3f}',f'{mean(full)/1000:.3f}'])
            if tag=='matched_law':
                for a, ref in [('oddShape','primePool'),('oddShape','primeShape'),('oddShape','oddPool'),('primeShape','primePool'),('oddShape','Hart2full')]:
                    for j,kind in enumerate(('extract','inclusive')):
                        v,lo,hi=interval([comp[n,ref][j] for n in ns],[comp[n,a][j] for n in ns],0xdd25+j)
                        intervals.append([tag,bits,a,ref,kind,len(ns),f'{v:.4f}',f'{lo:.4f}',f'{hi:.4f}'])
            if tag in ('specialist_confirmation','location_confirmation','dense_location') and bits in (32,40):
                best=min(['Hart2full','Hart2_512','Fermat256','Edwards','Hart2trial'],key=lambda a:sum(comp[n,a][1] for n in ns))
                for a in (['model512','cover512'] if tag=='specialist_confirmation' else ['shape512','shapeFiltered']):
                    for j,kind in enumerate(('extract','inclusive')):
                        v,lo,hi=interval([comp[n,best][j] for n in ns],[comp[n,a][j] for n in ns],0x466d+pos*7+bits)
                        intervals.append([tag,bits,a,best,kind,len(ns),f'{v:.4f}',f'{lo:.4f}',f'{hi:.4f}'])
                if bits==40:
                    for cell in range(4):
                        part=[n for n in ns if ((n>>(bits-3))&3)==cell]
                        for a in (['model512','cover512',best] if tag=='specialist_confirmation' else ['model512','shape512','shapeFiltered',best]):
                            quartiles.append([tag,cell,len(part),a,*[f'{mean(comp[n,a][j] for n in part)/1000:.3f}' for j in (0,1)]])
    for i,name in enumerate(sorted(labs)):
        for other in sorted(labs)[:i]:
            common=set(labs[name])&set(labs[other])
            for w in (32,40):overlap.append([name,other,w,sum(n.bit_length()==w for n in common)])
    write('supplement_summary.tsv',['panel','bits','p_bits','arm','inputs','probe_hits','extract_us','inclusive_us'],reports)
    write('paired.tsv',['panel','bits','arm','reference','metric','inputs','speedup','lower95','upper95'],intervals)
    write('location_bins.tsv',['panel','N_location','inputs','arm','extract_us','inclusive_us'],quartiles)
    write('overlap.tsv',['panel','other','bits','shared_inputs'],overlap)

if __name__=='__main__': main()
