"""Exhaustively pack translated quadratic-image rectangles for small prime pairs."""
import itertools
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
SIGNS = tuple(itertools.product((1, -1), repeat=2))


def local(p):
    squares = {x*x % p for x in range(1,p)}
    sets = {1:squares | {0}, -1:set(range(p)) - squares}
    h=(p+1)//2
    assert all(len(v)==h and 0 in v for v in sets.values())
    u=min(len(sets[1] | {(x+i)%p for x in sets[-1]}) for i in range(p))
    eps=1 if (p-1) in squares else -1
    assert 4*(p-u)==p-eps
    return sets,h,u,eps


def all_shifts(A,B,p,q):
    return tuple(sum(1 << (((x+i)%p)*q+(y+j)%q) for x in A for y in B)
                 for i in range(p) for j in range(q))


def search(types, boxes):
    # A common translation fixes the first rectangle's shift to (0,0).
    first = boxes[types[0]][0]
    best = None
    count = 0
    for extra in itertools.product(*(boxes[t] for t in types[1:])):
        union = first
        for v in extra:
            union |= v
        size=union.bit_count()
        if best is None or size<best:
            best=size
        count+=1
    return best,count


def run(p,q):
    A,hp,up,rp=local(p)
    B,hq,uq,rq=local(q)
    boxes={s:all_shifts(A[s[0]],B[s[1]],p,q) for s in SIGNS}
    ordinary,checks=search(SIGNS,boxes)
    assert ordinary == up*uq
    orbits=[]
    for s in SIGNS:
        if not any(s in orb for orb in orbits):
            partner=s[0]*rp,s[1]*rq
            orbits.append((s,) if s==partner else (s,partner))
    choices = [search(reps,boxes) for reps in itertools.product(*orbits)]
    reflected=min(x for x,k in choices)
    if (rp,rq)==(1,1):
        expected=up*uq
    elif rp==1:
        expected=up*hq
    elif rq==1:
        expected=hp*uq
    else:
        expected=min(hp*uq,up*hq)
    assert reflected == expected and 2*reflected>=ordinary
    return dict(primes=[p,q],local_sizes=[up,uq],full_translation_minimum=ordinary,
                independent_translations_checked=checks,global_reflection_minimum=reflected,
                reflected_representatives_and_translations_checked=sum(k for x,k in choices))


if __name__=="__main__":
    rows=[run(p,q) for p,q in ((3,5),(5,7),(7,11),(5,13))]
    (HERE/"block_checks.json").write_text(json.dumps(rows,indent=2)+"\n")
    for r in rows:
        print(r)
