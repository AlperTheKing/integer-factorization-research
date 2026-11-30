\\ Run with gp -qf -s 96M ramified.gp. Small synthetic exact checks only.
\\ PARI 2.19.1 polclass.c converts D to C long, then calls factoru(abs(D))
\\ inside quadnegclassnou. This checks the class-value criterion with a known
\\ factorization-capable oracle and supplies no end-to-end factoring benchmark.
default(nbthreads,1);

fields = [-3,-4,-7,-8,-11,-19,-43,-67,-163];
jvals = [0,1728,(-15)^3,20^3,(-32)^3,(-96)^3,(-960)^3,(-5280)^3,(-640320)^3];

modeldelta(j) = {
  my(a,b);
  if(j==0, a=0; b=1,
    if(j==1728, a=-1; b=0, a=-3*j*(j-1728); b=-2*j*(j-1728)^2));
  -16*(4*a^3+27*b^2)
};

\\ Positive index for mixed good reduction; negative for a direct gcd.
\\ No factor labels are consulted by this selector.
choosecurve(n) = {
  my(g);
  for(i=1,#fields,
    g=gcd(n,fields[i]*modeldelta(jvals[i]));
    if(g>1 && g<n, return(-g));
    if(g==1 && kronecker(fields[i],n)==-1, return(i)));
  0
};

classgcd(h,j,n) = gcd(n,lift(subst(h,'x,Mod(j,n))));

checkpanel() = {
  my(products=0, mixed=0, selected=0, early=0, none=0, maximalonly=0);
  my(n,h4,h1,index,d,j,g4,g1,expected);
  forprime(p=5,53, forprime(q=p+1,53,
    n=p*q;
    h4=polclass(-4*n,0,'x);
    h1=if(n%4==3,polclass(-n,0,'x),1);
    index=choosecurve(n);
    products++;
    if(index<0, early++; if(!(-index==p || -index==q),error("bad discriminant gcd")));
    if(index==0, none++);
    for(i=1,#fields,
      d=fields[i]; j=jvals[i];
      if(gcd(n,d*modeldelta(j))!=1 || kronecker(d,n)!=-1, next);
      g4=classgcd(h4,j,n); g1=classgcd(h1,j,n);
      expected=if(kronecker(d,p)==-1,p,q);
      if(lcm(g4,g1)!=expected,error("combined gcd disagrees at ",[n,d,g4,g1]));
      mixed++;
      if(g4!=expected,
        if(d!=-8 || n%4!=3,error("unexpected overorder at ",[n,d]));
        maximalonly++);
      if(i==index,
        if(g4!=expected,error("first chosen model missed at ",[n,d]));
        selected++))));
  if(selected+early+none!=products,error("selector audit incomplete"));
  print("pairs=",products," mixed_good_curves=",mixed," first_curve_hits=",selected,
        " model_gcds=",early," uncovered=",none," only_H_minus_N=",maximalonly);
};

checkcase(n,i,want4,want1) = {
  my(j=jvals[i],d=fields[i],g4,g1);
  if(kronecker(d,n)!=-1 || gcd(n,d*modeldelta(j))!=1,error("bad case"));
  g4=classgcd(polclass(-4*n,0,'x),j,n);
  g1=if(n%4==3,classgcd(polclass(-n,0,'x),j,n),1);
  if(g4!=want4 || g1!=want1,error("wrong case at ",[n,d,g4,g1]));
  print("N=",n," D=",d," j=",j," gcd(-4N)=",g4," gcd(-N or 1)=",g1);
};

checkcase(35,1,5,5);
checkcase(35,2,7,7);
checkcase(77,1,11,1);
checkcase(583,4,1,53);
checkpanel();
