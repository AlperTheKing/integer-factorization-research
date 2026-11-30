"""Check the local laws exactly at finite prime powers and measure process peak RSS."""
import argparse
from fractions import Fraction
import os
import statistics
from pathlib import Path

import bench
from ext_study import payload
from memory import run

def local_laws():
    # Count the tails P(p^j divides x^2-K) over a complete residue interval.
    for p in (3,5,7,11,13,17,19):
        for k in range(1,2*p):
            for exponent in range(1,4):
                modulus = p**exponent
                count = sum((x*x-k)%modulus == 0 for x in range(modulus))
                if k%p == 0:
                    expected = int(exponent==1)
                else:
                    expected = 2 if pow(k,(p-1)//2,p)==1 else 0
                assert count==expected
    for k in (1,3,5,7):
        for j in range(1,11):
            modulus=1 << j
            observed=Fraction(sum((x*x-k)%modulus==0 for x in range(modulus)),modulus)
            if k==1:
                expected=Fraction(1,2) if j<3 else Fraction(4,modulus)
            elif k==5:
                expected=Fraction(1,2) if j<=2 else 0
            else:
                expected=Fraction(1,2) if j==1 else 0
            assert observed==expected

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ('build','grid','results'):
        ap.add_argument(name,type=lambda s:Path(s).resolve())
    a=ap.parse_args()
    local_laws()
    os.environ['TIFA_TUNING_DIR']=str(a.grid.parent)
    panel=bench.read_panel(a.results/'base_moment-a-inputs.tsv')
    data=payload(panel).encode()
    records=[]
    for arm in ('stock','combined','candidate'):
        for hint in ('default','balanced'):
            exe=a.build/f'{arm}-{hint}'
            samples=[run(exe,data,panel) for _ in range(4)]
            records.extend((arm,hint,i,n) for i,n in enumerate(samples))
            print(arm,hint,round(statistics.median(samples)/(1<<20),3))
    bench.write_table(a.results/'base_moment-rss.tsv','arm hint run peak_process_bytes',records)

if __name__=='__main__':
    main()
