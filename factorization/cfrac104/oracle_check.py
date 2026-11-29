"""Check the square-relation oracle against explicit subsets on small synthetic products."""
from itertools import combinations
from math import gcd, isqrt, prod

from oracle import case, choose, smooth, stream


def small_stream(n, k, steps):
    """Recompute full integer convergents, both numerators and denominators."""
    d = k*n
    z = isqrt(d)
    u, v = 0, 1
    previous, current = (0,1), (1,0)
    out = []
    for _ in range(steps):
        a = (z+u)//v
        previous,current = current,tuple(a*x+y for x,y in zip(current,previous))
        x,y = current
        out.append((x%n,x*x-d*y*y))
        u = a*v-u
        v = (d-u*u)//v
    return out


def brute(n, rows, mode, steps):
    prefixes = [[] for _ in range(2 if mode==1 else 1)]
    tested = 0
    for i in range(steps):
        s = i%2 if mode else 0
        row = rows[s][i//2 if mode else i]
        if row.rest > 31**2:
            continue
        allowed = prefixes[s if mode==1 else 0]
        for count in range(len(allowed)+1):
            for selection in combinations(allowed,count):
                subset = (*selection,row)
                val = prod(r.v for r in subset)
                tested += 1
                if val < 0:
                    continue
                root = isqrt(val)
                if root*root == val:
                    x = prod(r.x for r in subset)%n
                    if 1 < gcd(x-root,n) < n or 1 < gcd(x+root,n) < n:
                        return i+1,tested
        allowed.append(row)
    return 0,tested


def main():
    good = bad = subsets = cases = 0
    for p,q in ((53,79),(61,103),(89,107),(211,373),(379,4073),(719,1327),
                (727,1427),(1367,2069),(1973,3079),(8089,9967)):
        n = p*q
        ks = choose(n)
        end = 12
        sets = [small_stream(n,k,end if not i else end//2) for i,k in enumerate(ks)]
        if any(gcd(x,n)!=1 for data in sets for x,v in data):
            continue
        for k,data in zip(ks,sets,strict=True):
            assert data==list(stream(n,k,len(data)))
        rows = [[smooth(r,i,j+1,31) for j,r in enumerate(data)] for i,data in enumerate(sets)]
        for mode in range(3):
            first,work=brute(n,rows,mode,end)
            out=case(n,rows,31,end,mode)
            assert first==out[3]
            good+=int(bool(first));bad+=int(not first);subsets+=work;cases+=1
    assert good and bad
    print(f"Verified {cases} finite matrix decisions against {subsets} explicitly tried subsets; "
          f"{good} positive and {bad} negative. Full-convergent integer identities verified.")


if __name__=="__main__":
    main()
