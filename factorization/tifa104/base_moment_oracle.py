"""Replay all native admissible multipliers, verifying selections independently by Euler's criterion."""
import argparse
import csv
import io
import math
import os
from pathlib import Path
import subprocess

import bench
from base_moment_study import PANELS
from ext_study import payload

def primes_to(limit):
    flags = bytearray([1]) * (limit+1)
    for p in range(2, math.isqrt(limit)+1):
        if flags[p]:
            flags[p*p::p] = bytes((limit-p*p)//p+1)
    return [p for p in range(2,limit+1) if flags[p]]

PRIMES = primes_to(10000)[:1024]
KS = [k for k in range(1,98,2) if all(k%(p*p) for p in (3,5,7))]

def independent(n, size, admissible):
    def scores(k):
        two = (k*n) % 8
        classic = -math.log(k)/2 + (2 if two == 1 else 1 if two == 5 else 0.5)*math.log(2)
        fourth_root_two = 2**0.25
        two_moment = {1: (1 + fourth_root_two**3/(2-fourth_root_two))/2,
                      5: (1 + fourth_root_two**2)/2,
                      3: (1 + fourth_root_two)/2, 7: (1 + fourth_root_two)/2}
        moment = -math.log(k)/8 + math.log(two_moment[two])
        slots = size-1
        for index,p in enumerate(PRIMES[1:],1):
            if index >= min(2*size+1,300) and not slots:
                break
            qr = pow((k*n)%p, (p-1)//2, p)
            if qr not in (0,1):
                continue
            if index < min(2*size+1,300):
                classic += (1 if qr==0 else 2)*math.log(p)/(p-1)
            if slots:
                a = p**0.25
                term = (a-1)/p if qr==0 else 2*(a-1)/(p-a)
                moment += math.log1p(term)
                slots -= 1
        assert slots==0
        return classic,moment
    values = {k:scores(k) for k in admissible}
    return tuple(max(admissible,key=lambda k:values[k][column]) for column in (0,1))

def replay(executable, grid, panel, slot):
    env = dict(os.environ,TIFA_TUNING_DIR=str(grid.resolve().parent),OMP_NUM_THREADS='1',TIFA_MOMENT_SLOT=str(slot))
    p = subprocess.run([executable],input=payload(panel),text=True,capture_output=True,check=True,env=env,timeout=120)
    returned = csv.DictReader(io.StringIO(p.stdout),delimiter='\t')
    for answer,expected in zip(returned,panel,strict=True):
        assert all(answer[k]==expected[k] for k in bench.FIELDS) and answer['fallback']=='0'
    records = {}
    n = None
    for line in p.stderr.splitlines():
        fields = line.split()
        if fields[0]=='K':
            _,hex_n,size,allowed,normal,moment,used = fields
            n = int(hex_n,16)
            assert n not in records
            records[n] = [int(size),int(allowed),int(normal),int(moment),int(used),0,0]
        elif fields[0]=='P':
            records[n][-2] += 1
            records[n][-1] += int(fields[1])
        else:
            raise ValueError(line)
    assert len(records)==len(panel)
    return records

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    for name in ('build','grid','results'):
        ap.add_argument(name,type=lambda s:Path(s).resolve())
    a=ap.parse_args()
    raw,summary=[],[]
    for panel in PANELS:
        cases=bench.read_panel(a.results/f'base_moment-{panel}-inputs.tsv')
        portfolio={}
        for row in cases:
            n=int(row['n_hex'],16)
            portfolio[n]=[k for k in KS if n.bit_length() >= 100 or n*k%8==1]
        first={}
        for idx in range(max(map(len,portfolio.values()))):
            selected=[r for r in cases if len(portfolio[int(r['n_hex'],16)])>idx]
            seen=replay(a.build/'observer-balanced',a.grid,selected,idx)
            for n,rec in seen.items():
                size,count,regular,moment,k,halves,positions=rec
                assert portfolio[n][idx]==k and count==len(portfolio[n]) and positions>0
                if idx==0:
                    checked, unrestricted = independent(n,size,portfolio[n])
                    assert checked == regular and moment == (0 if n.bit_length() >= 100 else unrestricted)
                    first[n]=(size,regular,moment,{},unrestricted)
                assert first[n][:3]==(size,regular,moment)
                first[n][3][k]=positions
                raw.append((panel,f'{n:x}',n.bit_length(),size,idx,k,regular,moment,halves,positions))
        for n,(_,regular,moment,work,unrestricted) in first.items():
            assert len(work)==len(portfolio[n])
            key=min(work,key=work.get)
            actual = moment or regular
            summary.append((panel,f'{n:x}',n.bit_length(),regular,actual,key,work[regular],work[actual],work[key],unrestricted,work[unrestricted]))
    bench.write_table(a.results/'base_moment-work.tsv','panel n_hex bits base slot k native_k moment_k fills positions',raw)
    bench.write_table(a.results/'base_moment-choice.tsv','panel n_hex bits native_k moment_k oracle_k native_positions moment_positions min_positions all_residue_moment_k all_residue_moment_positions',summary)
    for name in PANELS:
        rows=[r for r in summary if r[0]==name]
        print(name,'changed',sum(r[3]!=r[4] for r in rows),'positions',*[sum(r[i] for r in rows) for i in (6,7,8)])

if __name__=='__main__':
    main()
