\\ Untimed certificate for the cyclic subgroups of four small split prime forms.
\\ quadclassunit supplies a candidate multiple. Its correctness as a class
\\ number is not needed: each individual order is independently proved below.
fsdiv(n,f)={
  my(a=component(f,1),b=component(f,2),c=component(f,3),w);
  if(!(b==0 || b==a || a==c), return(0));
  my(z=if(b==0,[a,c],if(b==a,[a,4*c-a],[2*a-b,2*a+b])));
  for(i=1,#z,w=gcd(n,z[i]);if(w>1 && w<n,return(w)));
  return(0);
}

fsord(f,h,fh,id)={
  if(qfbpow(f,h)!=id,error("candidate multiple failed"));
  my(m=h);
  for(i=1,matsize(fh)[1],
    my(p=fh[i,1]);while(m%p==0 && qfbpow(f,m/p)==id,m=m/p));
  if(qfbpow(f,m)!=id,error("wrong order"));
  for(i=1,matsize(fh)[1],
    my(p=fh[i,1]);if(m%p==0 && qfbpow(f,m/p)==id,error("nonminimal order")));
  return(m);
}

\\ Reduce a generating system of a finite abelian 2-group to independent
\\ cyclic generators. In each top-bit dependency replace a smallest-order
\\ generator by a product whose order is strictly smaller.
fstwo(n,id,g,v)={
  my(r=#g,red=0);
  while(1,
    my(top=vector(r,i,if(v[i],qfbpow(g[i],2^(v[i]-1)),id)),rel=0,states=List([id]));
    for(mask=1,2^r-1,
      my(j=valuation(mask,2)+1,z=qfbcomp(top[j],states[1+bitxor(mask,1<<(j-1))]));
      listput(states,z);
      if(z==id && !rel && sum(i=1,r,if(bittest(mask,i-1) && !v[i],1,0))==0,rel=mask));
    if(rel==0,
      my(T=Set(Vec(states)),hit=0,d=0);
      for(i=1,#T,my(w=fsdiv(n,T[i]));if(w,hit++;d=w));
      if(#T != 2^sum(i=1,r,v[i]>0),error("dependent top elements"));
      return([#T,hit,d,red]));
    my(j=0);
    for(i=1,r,if(bittest(rel,i-1),if(j==0 || v[i]<v[j],j=i)));
    my(y=g[j],old=v[j]);
    for(i=1,r,if(i!=j && bittest(rel,i-1),y=qfbcomp(y,qfbpow(g[i],2^(v[i]-old)))));
    g[j]=y;v[j]=0;while(y!=id,y=qfbcomp(y,y);v[j]++;if(v[j]>=old,error("failed descent")));
    red++;
  );
}

\\ Independent exhaustive two-generator test at depth 6. This uses successive
\\ squarings of the candidate products once a final projection agrees.
fsmix(n,id,gens)={
  my(m=4512611027925, vals=concat([id],vector(16,i,
    qfbpow(gens[1+(i-1)\4],m*(1+2*((i-1)%4))))));
  my(images=vector(#vals,i,qfbpow(vals[i],64)));
  for(i=2,#vals,for(j=1,i-1,forstep(e=-1,1,2,
    if(images[i]!=qfbpow(images[j],-e),next);
    my(x=qfbcomp(vals[i],qfbpow(vals[j],e)));
    for(v=0,5,my(w=fsdiv(n,x));if(w,return(w));if(x==id,break);x=qfbcomp(x,x))
  )));
  return(0);
}

fsaudit(n,k)={
  my(d=if((k*n)%4==3,-k*n,-4*k*n),h=quadclassunit(d)[1],fh=factor(h),id=Qfb(1,d%2,(d%2-d)/4));
  if(factorback(fh)!=h,error("multiple factorization"));
  for(i=1,matsize(fh)[1],if(!isprime(fh[i,1]),error("composite order label")));
  my(el=vector(4),vv=vector(4),gens=vector(4),rec=vector(4),i=0);
  forprime(p=3,1021,if(kronecker(d,p)==1,
    i++;my(f=qfbred(qfbprimeform(d,p)),m=fsord(f,h,fh,id),v=valuation(m,2),odd=m/2^v);
    gens[i]=f;el[i]=qfbpow(f,odd);vv[i]=v;
    my(top=if(v,qfbpow(el[i],2^(v-1)),id));
    rec[i]=[p,m,fsdiv(n,top)];if(i==4,break)));
  if(i!=4,error("too few split primes"));
  my(cert=fstwo(n,id,el,vv));
  print("C ",n," ",k," ",h," ",cert[1]," ",cert[2]," ",cert[3]," ",cert[4]," ",fsmix(n,id,gens));
  for(i=1,4,print("G ",rec[i][1]," ",rec[i][2]," ",rec[i][3]));
}
