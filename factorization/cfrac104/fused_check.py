"""Independently verify the native half-integral CFRAC prefix and online MPQS stopping point."""
import argparse
import csv
from collections import defaultdict
from hashlib import sha256
from math import gcd, isqrt, prod
from pathlib import Path
import subprocess


CAPS = (0,256,1024,4096,16384)


def read(path):
    with path.open() as f:
        yield from csv.DictReader((s for s in f if not s.startswith("#")),delimiter="\t")


def bases(path):
    seen={}
    with path.open() as f:
        n=None
        for line in f:
            if line.startswith("I\t"):
                n=int(line.split()[1],16)
            elif line.startswith("F\t"):
                primes=tuple(map(int,line.split()[1].split(",")))
                if n in seen or len(set(primes))!=len(primes) or 2 not in primes:
                    raise ValueError("unexpected native factor-base trace")
                seen[n]=primes
    return seen


def references(path):
    return {(int(r["n_hex"],16),int(r["cf_steps"])):r for r in read(path)
            if r["family"]=="half" and int(r["cf_steps"]) in CAPS}


def prefix(n,k,base,last):
    """Evaluate the signed norm on consecutive vectors (A,B), using its polar bilinear form."""
    d=n*k
    if d%8!=1:
        raise ValueError("outside the half-integer corpus")
    r=isqrt(d)
    # In the integral basis, norm(A,B)=A²−AB+(1−D)B²/4.
    # Previous convergent vectors are (0,1) and (1,0).
    nx,nz,cross=(1-d)//4,1,-1
    root_x,root_z=(-(n+1)//2)%n,1
    m,den=1,2
    support=prod(base)**4
    for step in range(1,last+1):
        a=(r+m)//den
        nx,nz,cross=nz,nx+a*cross+a*a*nz,2*a*nz+cross
        root_x,root_z=root_z,(root_x+a*root_z)%n
        m=a*den-m
        den,rem=divmod(d-m*m,den)
        if rem or den!=2*abs(nz) or ((nz<0)!=(step%2==1)):
            raise ArithmeticError("complete denominator and exact norm differ")
        if (root_z*root_z-nz)%n or gcd(root_z,n)!=1:
            raise ArithmeticError("invalid or nonunit congruence")
        rest=abs(nz)
        g=gcd(rest,support)
        while g>1:
            rest//=g
            g=gcd(rest,support)
        yield step,root_z,nz,rest


def encode(step,x,v,rest):
    return f"{step} {x:x} {v} {rest}\n".encode("ascii")


def check_prefix(args):
    by_n=bases(args.trace)
    ref=references(args.reference)
    print("n_hex\tbits\tk\tcap\tused_steps\trows_at_cap\trows_at_used\tsha256_at_used")
    for n,base in by_n.items():
        steps={int(ref[n,c]["cf_steps_used"]) for c in CAPS} | set(CAPS)
        values={0:(0,sha256().hexdigest())}
        accepted=0
        digest=sha256()
        k=int(ref[n,0]["k"])
        for t,x,v,h in prefix(n,k,base,max(CAPS)):
            if h<1<<20:
                digest.update(encode(t,x,v,h))
                accepted+=1
            if t in steps:
                values[t]=(accepted,digest.hexdigest())
        for c in CAPS:
            r=ref[n,c]
            used=int(r["cf_steps_used"])
            if values[c][0]!=int(r["eligible_cf_rows"]):
                raise ArithmeticError(f"eligible count differs for {n:x}, cap {c}")
            print(f"{n:x}",n.bit_length(),k,c,used,values[c][0],*values[used],sep="\t")
    if len(by_n)!=198 or len(ref)!=len(by_n)*len(CAPS):
        raise ValueError("incomplete benchmark corpus")


def check_live(args):
    ref=references(args.reference)
    counts={(int(r["n_hex"],16),int(r["cap"])):r for r in read(args.prefix)}
    if len(ref)!=990 or set(counts)!=set(ref):
        raise ValueError("incomplete evidence")
    got=set()
    stock=set()
    heldout=set()
    tally=defaultdict(lambda:[0,0,0,0])
    for r in read(args.native):
        m=int(r["method"])
        n=int(r["n_hex"],16)
        c=int(r["cap"])
        d=int(r["divisor_hex"],16)
        if (n,0) not in ref:
            if m>=3:
                if (n,m) in heldout or not 1<d<n or n%d:
                    raise ArithmeticError("invalid held-out fused answer")
                heldout.add((n,m))
            continue
        if m<3:
            if m==2:
                native=ref[n,0]
                if int(r["stop_poly"])!=int(native["native_polynomials"]) or n in stock:
                    raise ValueError("disabled build did not retain stock stopping polynomial")
                stock.add(n)
            continue
        if not 1<d<n or n%d:
            raise ArithmeticError("incorrect returned factor")
        if (n,c) in got or c!=CAPS[m-3]:
            raise ValueError("invalid live observation")
        got.add((n,c))
        rr,pp=ref[n,c],counts[n,c]
        # Each accepted row is processed immediately in the fused collector.
        f=int(rr["factor_hex"],16)
        checks={"multiplier":(r["k"],rr["k"]),"first_poly":(r["stop_poly"],rr["first_polynomial"]),
                "origin":(r["source"],rr["source"]),"steps":(r["cf_steps"],pp["used_steps"]),
                "eligible_rows":(r["cf_rows"],pp["rows_at_used"]),"factor":(min(d,n//d),min(f,n//f))}
        if int(r["attempts"])!=1:
            raise ArithmeticError("unexpected restart")
        for label,(a,b) in checks.items():
            if a!=b:
                raise ArithmeticError(f"{n:x} cap={c} {label}: native={a}, reference={b}")
        t=tally[c];t[0]+=1;t[1]+=int(r["source"]=="cf");t[2]+=int(r["stop_poly"]);t[3]+=int(r["cf_rows"])
    if got!=set(ref) or len(stock)!=198:
        raise ValueError("missing native case")
    print("# Disabled collector matched the stock stopping polynomial on all 198 inputs.")
    print(f"# {len(heldout)} additional method/input cells outside the archived trace have a checked proper divisor.")
    print("cap\tverified_cases\tprefix_only_splits\tfirst_polynomials_sum\teligible_prefix_rows_consumed")
    for c,t in sorted(tally.items()):
        print(c,*t,sep="\t")


def check_trace(args):
    factors=bases(args.trace)
    refs=references(args.reference)
    counts=list(read(args.prefix))
    ln=["{} {} {} {} {} {}\n".format(format(n>>64,"x"),format(n%2**64,"x"),row["k"],row["cap"],
                                     len(factors[n])," ".join(map(str,factors[n])))
        for row in counts for n in (int(row["n_hex"],16),)]
    result=subprocess.run([str(args.driver.resolve())],input="".join(ln).encode(),capture_output=True,check=True)
    lines=iter(result.stdout.splitlines(keepends=True))
    sieve=bytearray(b"\x01")*(1<<20)
    sieve[:2]=b"\0\0"
    for i in range(2,isqrt(len(sieve)-1)+1):
        if sieve[i]:
            sieve[i*i::i]=bytes(len(range(i*i,len(sieve),i)))
    totals=defaultdict(lambda:[0,0,0,0,0,0])
    for row in counts:
        n,c=int(row["n_hex"],16),int(row["cap"])
        if next(lines)!=f"I {n:x} {c}\n".encode():
            raise ValueError("observer setup mismatch")
        digest=sha256()
        seen=0
        max_residual=negative=composite=0
        while True:
            line=next(lines)
            if line.startswith(b"E "):
                _,used,num,d=line.split()
                break
            digest.update(line)
            seen+=1
            _,_,norm,cof=line.split()
            h=int(cof)
            negative+=int(int(norm)<0)
            composite+=int(h>1 and not sieve[h])
            max_residual=max(max_residual,h)
        d=int(d,16)
        rd=refs[n,c]
        if (int(used)!=int(row["used_steps"]) or int(num)!=seen or seen!=int(row["rows_at_used"])
            or digest.hexdigest()!=row["sha256_at_used"] or bool(d)!=(rd["source"]=="cf")
            or d and (not 1<d<n or n%d)):
            raise ArithmeticError(f"native prefix event mismatch at {n:x} cap={c}")
        cell=totals[c]
        cell[0]+=1;cell[1]+=int(used);cell[2]+=seen;cell[3]+=negative;cell[4]+=composite
        cell[5]=max(cell[5],max_residual)
    if next(lines,None) is not None or len(counts)!=990:
        raise ValueError("incomplete or extra output")
    print("cap\tinputs\tsteps_consumed\taccepted_rows\tnegative_norms\tcomposite_residual_keys\tlargest_residual_key")
    for c,cell in sorted(totals.items()):
        print(c,*cell,sep="\t")


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    sub=ap.add_subparsers(dest="command",required=True)
    pp=sub.add_parser("prefix")
    for arg in ("trace","reference"):
        pp.add_argument(arg,type=Path)
    lv=sub.add_parser("live")
    for arg in ("native","reference","prefix"):
        lv.add_argument(arg,type=Path)
    obs=sub.add_parser("trace")
    for arg in ("driver","trace","reference","prefix"):
        obs.add_argument(arg,type=Path)
    args=ap.parse_args()
    if args.command=="prefix":
        check_prefix(args)
    elif args.command=="live":
        check_live(args)
    else:
        check_trace(args)


if __name__=="__main__":
    main()
