"""Independent bitset elimination of every smaller candidate promotion for a fixed table."""
from functools import cache
import json
from math import gcd,isqrt,prod
from primitive_math import HERE,U,packed

def check(rows,E,F):
    degrees=tuple({a for i,j in rows for a in (abs(i*65-j),i*65+j)})
    independent=1
    for p in range(2,U+1):
        if any(p%d==0 for d in range(2,isqrt(p)+1)):continue
        power=p
        while power*p<=U:power*=p
        v=next(d for d in (p**i for i in range(20)) if any((d*a)%power==0 for a in degrees))
        independent*=v
    assert independent==F and E%F==0
    high=E//F-1
    remaining=(1<<(high+1))-2  # bit i means that i is a still-possible multiplier
    @cache
    def multiples(r):
        count=high//r+1
        return ((1<<(r*count))-1)//((1<<r)-1)
    decisive=[]
    for t in range(U,0,-1):
        choices={t//gcd(t,F*a) for a in degrees}
        assert any(E*a%t==0 for a in degrees)
        if 1 in choices or remaining==0:continue
        good=0
        for r in choices:good|=multiples(r)
        earlier=remaining.bit_count()
        remaining&=good
        if remaining.bit_count()<earlier:
            decisive.append([t,remaining.bit_count()])
    assert remaining==0
    return dict(mandatory_factor=independent,smaller_multipliers_excluded=high,
                last_survivor_counts=decisive,minimum=E)

def main():
    possible=json.loads((HERE/"primitive_math_degree.json").read_text())
    _,_,simple,opt,*_=packed()
    rows={"paired201":sorted(opt+[(0,1)]),"direct255":simple}
    out={key:check(grid,possible[key]["minimum"],possible[key]["base"]) for key,grid in rows.items()}
    (HERE/"primitive_math_mincheck.json").write_text(json.dumps(out,indent=2)+"\n")
    print({key:row["smaller_multipliers_excluded"] for key,row in out.items()})

if __name__=="__main__":main()
