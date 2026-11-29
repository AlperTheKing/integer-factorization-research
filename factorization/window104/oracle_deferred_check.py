"""Check every deferred stop by CRT-character elimination with independent ordering."""
import argparse
import csv
from pathlib import Path
from oracle_check import CharacterRank,character_mask,geometric_sets,signature
from oracle_report import rows


def run(trace,manifest,ledger,out):
    labels={r["n_hex"]:(int(r["p_hex"],16),int(r["q_hex"],16)) for r in manifest}
    lookup={(r["n_hex"],r["shape"],int(r["batch"])):r for r in ledger}
    modes={(shape,batch) for _,shape,batch in lookup}
    w=csv.writer(out,delimiter="\t",lineterminator="\n")
    w.writerow("seed id n_hex polynomials eligible verified_factor_stops".split())
    done=set()
    for line in trace:
        tag,*v=line.split()
        if tag=="I":
            seed,ident,bits=map(int,v[:3])
            hx=v[3]
            p,q=labels[hx]
            n=p*q
            if n!=int(hx,16): raise ValueError("bad manifest")
            cp,cq=signature(p),signature(q)
            atoms={}
            shapes=[]
            length_by_poly=[]
        elif tag=="P":
            length,disp,a,b,k,ev,pmax,*fb=map(int,v)
            idxpoly=len(length_by_poly)
            length_by_poly.append(length)
            twins=geometric_sets(length,disp,a,b,k*n,1+idxpoly)["twins",2]
        elif tag=="R":
            i,rem,_=map(int,v)
            y=abs(a*(i-disp)+b)
            rhs=y*y-k*n
            mask=character_mask(y,rhs,rem,fb,atoms,cp,cq)
            shapes.append((idxpoly,i,i>=length//2,not any(l<=i<h for l,h in twins),mask))
        elif tag=="Z":
            count=len(length_by_poly)
            for mode,g in modes:
                r=lookup[hx,mode,g]
                phases=1 if mode=="full" else 2
                events=[]
                for j in range(count):
                    for phase in range(phases):
                        events.append((j//g,phase,j))
                events.sort()
                positions=0
                visits=0
                highest=0
                # Independent event key orders whole primary sets, then complements.
                sorted_rows=sorted(((j//g,0 if mode=="full" else int(left if mode=="left" else twin),j),i,mask)
                                   for j,i,left,twin,mask in shapes)
                idx=0
                reducer=CharacterRank()
                for stop in events:
                    _,phase,j=stop
                    highest=max(highest,j+1)
                    visits+=1
                    positions+=length_by_poly[j]//phases
                    while idx<len(sorted_rows) and sorted_rows[idx][0]==stop:
                        reducer.offer(sorted_rows[idx][2],visits,1)
                        idx+=1
                    if reducer.first: break
                if not reducer.first or (visits,positions,highest,j+1,int(phase==0 and mode!="full"))!=tuple(
                        int(r[k]) for k in ("checked_segments","checked_positions","distinct_polys","finish_poly","primary")):
                    raise ValueError((hx,mode,g,"stopping rank mismatch"))
                if {int(r[k],16) for k in ("factor_hex","cofactor_hex")}!={p,q}:
                    raise ValueError("invalid extracted factor")
                done.add((hx,mode,g))
            w.writerow((seed,ident,hx,count,len(shapes),len(modes)))
    if len(modes)!=9 or done!=set(lookup) or len(done)!=132*9:
        raise ValueError("missing cells")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ("trace","manifest","ledger","out"): parser.add_argument(key,type=Path)
    a=parser.parse_args()
    with a.trace.open() as src,a.out.open("w") as out:
        run(src,rows(a.manifest),rows(a.ledger),out)
