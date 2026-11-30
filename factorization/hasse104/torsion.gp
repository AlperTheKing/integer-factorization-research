\\ From the repository root: gp -fq factorization/hasse104/torsion.gp
\\ Offline geometric exclusion. The certified factors are inputs to this audit.
\\ If an abscissa is in F_(r^h), a point above it lies on the curve or
\\ its quadratic twist over that field. Their orders are r^h+1 +/- t_h.
\\ If both orders are coprime to N, the N-division polynomial has no root
\\ of that abscissa degree. This applies to zeros of psi_N.

hexinteger(s) = {
  my(chars=Vecsmall(s));
  fromdigits(vector(#chars, i, my(c=chars[i]); if(c>=48 && c<=57, c-48,
    if(c>=97 && c<=102, c-87, error("invalid hexadecimal digit")))),16);
};

audit() = {
  my(lines=readstr("factorization/reference104/replication-inputs.tsv"));
  my(curves=[[-1,0,-4],[0,1,-3]], orderchecks=0, traces=0, pointcounts=0);
  if(#lines!=133 || lines[1]!="seed\tid\tbits\tn_hex\tp_hex\tq_hex", error("bad panel"));
  for(c=1,#curves,
    my(a=curves[c][1],b=curves[c][2],disc=curves[c][3],e=ellinit([a,b]));
    forprime(r=5,13,
      my(t=-sum(x=0,r-1,kronecker(x^3+a*x+b,r)));
      if(t!=ellap(e,r) || (t==0)!=(kronecker(disc,r)==-1), error("small point count"));
      pointcounts++;
    );
    for(i=2,#lines,
      my(f=strsplit(lines[i],"\t"),n=hexinteger(f[4]),p=hexinteger(f[5]),q=hexinteger(f[6]));
      if(!isprime(p) || !isprime(q) || p==q || p*q!=n, error("bad labels"));
      if(max(p,q)+1+sqrtint(4*max(p,q))>=4*min(p,q), error("base-field bound"));
      for(j=1,2,
        my(r=if(j==1,p,q),t=ellap(e,r),previous=2,current=t,rpower=1);
        if(t^2>4*r || (t==0)!=(kronecker(disc,r)==-1), error("CM trace test"));
        traces++;
        for(h=1,16,
          rpower=(r*rpower)%n;
          forstep(sign=-1,1,2,
            if(gcd(n,rpower+1+sign*current)!=1,
              error(Str("possible torsion at seed/id ",f[1],"/",f[2],", r=",r,", h=",h)));
            orderchecks++;
          );
          my(next=(t*current-r*previous)%n);
          previous=current; current=next;
        );
      );
    );
  );
  if([pointcounts,traces,orderchecks]!=[8,528,16896], error("wrong coverage"));
  print("direct small point counts=",pointcounts,"; panel traces=",traces,
    "; coprime curve/twist orders=",orderchecks,"; degrees=1..16; inputs=132");
};

iferr(audit(),E,print(E);quit(1));
