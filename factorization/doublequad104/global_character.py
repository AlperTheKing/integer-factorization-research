"""Verify cubic and quartic Artin obstructions for the published projective targets."""
import argparse
import csv
from itertools import product
import json
from math import gcd
from pathlib import Path
import sys

from global_oracle import HERE, odd_coefficients, run_gp

# The cubic coefficients define x^3+b*x+c.
CUBICS = {
    (106003, 1): (-318285616410, -36802784507120694),
    (106003, 2): (-303500483823, -52046467866173828),
    (106003, 11): (-9558466748175, -6414193141102551224),
    (106019, 0): (-149835734400, -22313769693265946),
    (106019, 3): (-45773109219, 217873648201966),
    (106019, 6): (-6937046217, 84353103274428),
}

# Each row is (d, u, v, w, t) with u^2-d*v^2=(N/d)*w^2 and twist t.
QUARTICS = {
    (106003, 8): (1069427135137, 350117339431, 277335, 210232, 2),
    (106003, 10): (1371405547913, 1232877576969, 439261, 757448, 2),
    (106019, 15): (10916974393553, 2280591996623, 664759, 211048, 2),
    (106019, 30): (2210451255865921, 1637816370546971, 28286757, 20567672, 2),
}


def check_field(gp, n, f, degree, coeffs, d, primes, timeout):
    b, c = coeffs
    # Relative discriminants are compared as exact ideals in O_K. The quadratic
    # intermediate field in the quartic construction must be unramified.
    script = f"""
default(factor_proven,1);
check() = {{
  my(n={n}, f={f}, z={degree}, v={primes}, k=nfinit(y^2-n));
  my(poly=x^z+({b})*x^(z-2)+({c}), h, rd, cond);
  if(!polisirreducible(poly) || #nffactor(k,poly)[,1]!=1,error("incorrect relative degree"));
  h=nfinit(poly);
  if(h.sign != [z,0],error("nonreal embedding"));
  if(z==3 && !issquare(h.disc/k.disc),error("wrong quadratic resolvent"));
  if(z==4 && idealhnf(k,rnfdisc(k,x^2-({d}))[1])!=idealhnf(k,1),error("ramified quadratic subfield"));
  rd=idealhnf(k,rnfdisc(k,poly)[1]);
  cond=select(t -> rd==idealhnf(k,t^2) && f%t==0, [1,2,4]);
  if(#cond!=1,error("conductor is outside the finite ray modulus"));
  my(degrees=vector(#v));
  for(i=1,#v,
    my(dec=idealprimedec(h,v[i]));
    if(v[i]==2 || n%v[i]==0 || kronecker(n,v[i])!=1,error("base prime unsplit"));
    if(!vecprod(apply(t -> t.e==1,dec)),error("ramified support prime"));
    degrees[i]=dec[1].f;
    if(#dec*degrees[i]!=z || !vecprod(apply(t -> t.f==degrees[i],dec)),error("nonuniform Frobenius"))
  );
  print("DONE\\t",cond[1],"\\t",concat(vector(#v,i,Str(if(i>1,"\\t",""),degrees[i]))))
}};
check();
"""
    values = run_gp(gp, script, timeout)
    if max(values[1:]) == 1:
        raise ValueError("the extension has trivial Artin image on the support")
    return values[0], values[1:]


def character(primes, lattice, degrees):
    # Frobenius orders give the order m of the cyclic image. Verify there is
    # exactly one surjective character modulo m up to a change of generator.
    m = max(degrees)
    units = [u for u in range(1,m) if gcd(u,m)==1]
    directions = set()
    for v in product(range(m), repeat=len(primes)):
        if gcd(m,*v) != 1 or any(sum(x*y for x,y in zip(v,col)) % m for col in zip(*lattice)):
            continue
        directions.add(min(tuple(u*x % m for x in v) for u in units))
    if len(directions) != 1:
        raise ValueError("the proven relations do not determine a unique character kernel")
    direction, = directions
    if [m//gcd(x,m) for x in direction] != degrees:
        raise ValueError("character orders disagree with prime decomposition")
    return m, direction


def obstructed(a, primes, m, direction):
    exponent = 0
    a = abs(a)
    for r, weight in zip(primes, direction):
        while a % r == 0:
            a //= r
            exponent += weight
    if a != 1:
        raise ValueError("unsupported coefficient")
    return exponent % m != 0


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("manifest", type=Path)
    ap.add_argument("--kind", choices=("cubic","quartic"), required=True)
    ap.add_argument("--gp", default="gp")
    ap.add_argument("--timeout", type=int, default=20)
    args = ap.parse_args()
    with args.manifest.open() as f:
        labels = {(int(r["seed"]),int(r["id"])):r for r in csv.DictReader(f, delimiter="\t")}
    with (HERE / "global_oracle_counts.tsv").open() as f:
        oracle = {(int(r["seed"]),int(r["id"])):r for r in csv.DictReader(f, delimiter="\t")}
    writer = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
    header = ["seed","id","n","middle_coeff","constant_coeff"]
    if args.kind == "quartic":
        header += ["conic_prime","conic_u","conic_v","conic_w","twist"]
    writer.writerow(header + "relative_conductor prime_order residue_degrees character_modulus "
                    "character previous_unresolved proven_no still_open".split())
    fields = CUBICS if args.kind == "cubic" else QUARTICS
    for key, data in fields.items():
        row, label = oracle[key], labels[key]
        n = int(row["n"])
        p, q = (int(label[col],16) for col in ("p_hex","q_hex"))
        if n != p*q:
            raise ValueError("label mismatch")
        if args.kind == "cubic":
            degree, coeffs, d, extra = 3, data, 0, []
        else:
            d, u, v, w, t = data
            if d not in (p,q) or min(u,v,w,t)<=0 or u*u-d*v*v!=(n//d)*w*w:
                raise ValueError("invalid quadratic norm relation")
            degree, coeffs, extra = 4, (-2*t*u,t*t*(n//d)*w*w), data
        primes, lattice = (json.loads(row[col]) for col in ("prime_order","witness_lattice_rows"))
        conductor, degrees = check_field(args.gp, n, int(row["conductor"]), degree, coeffs, d, primes, args.timeout)
        m, direction = character(primes, lattice, degrees)
        count = 2*sum(obstructed(a,primes,m,direction) for a in odd_coefficients(p,q))
        pending = int(row["nonzero_ray_unverified"])
        if count > pending:
            raise ValueError("obstruction conflicts with verified positive count")
        packed = [json.dumps(v,separators=(",",":")) for v in (primes,degrees,direction)]
        writer.writerow((*key,n,*coeffs,*extra,conductor,*packed[:2],m,packed[2],pending,count,pending-count))


if __name__ == "__main__":
    main()
