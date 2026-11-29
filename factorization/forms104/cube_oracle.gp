\\ Separate projected/2-primary coordinates using proven generator orders.
\\ Count every solution, including all equal-key left pairs.
fsgridpowers(g,id,w)={
  my(v=vector(2*w+1,i,id),z=id);
  for(i=1,w,z=qfbcomp(z,g);v[w+1+i]=z;v[w+1-i]=qfbpow(z,-1));
  return(v);
}

fscountcube(n,k,orders,b,w)={
  my(d=if(k*n%4==3,-k*n,-4*k*n),id=Qfb(1,d%2,(d%2-d)/4));
  my(size=2*w+1,o=lcm(orders),v=valuation(o,2),odd=o/2^v,m=lcm(vector(b,i,i)));
  m=m/2^valuation(m,2);
  my(i=0,P=vector(4),T=vector(4));
  forprime(p=3,1021,if(kronecker(d,p)==1,
    i++;my(f=qfbred(qfbprimeform(d,p)));
    P[i]=fsgridpowers(qfbpow(f,(m*2^v)%orders[i]),id,w);
    T[i]=fsgridpowers(qfbpow(f,odd%orders[i]),id,w);
    if(i==4,break)));
  my(table=Map(),nextrow=vector(size^2),left=vector(size^2),cache=Map(),cnt=0,good=0,wit=0);
  for(x=1,size,for(y=1,size,
    my(j=(x-1)*size+y,z=qfbcomp(P[1][x],P[2][y]),prev=0);
    mapisdefined(table,z,&prev);mapput(table,z,j);nextrow[j]=prev;
    left[j]=qfbcomp(T[1][x],T[2][y])));
  for(x=1,size,for(y=1,size,
    my(z=qfbcomp(P[3][x],P[4][y]),j=0,t=qfbpow(qfbcomp(T[3][x],T[4][y]),-1));
    mapisdefined(table,z,&j);
    while(j,
      cnt++;my(g=qfbcomp(left[j],t),hit=0);
      if(!mapisdefined(cache,g,&hit),
        my(a=g);while(a!=id,
          my(s=qfbcomp(a,a));if(s==id,hit=fsdiv(n,a);break);a=s);
        mapput(cache,g,hit));
      if(hit,good++;wit=hit);
      j=nextrow[j])));
  if(cnt%2!=1 || good%2,error("sign symmetry failed"));
  return([(cnt-1)/2,good/2,wit]);
}
