\\ Check a compact generator without expanding real-quadratic units.
\\ The ideal factorizations and residue arithmetic here require only the
\\ maximal order, not a class group or assumptions about its computation.
verifygenerator(nf, bid, id, fam) = {
  my(entries = Map(), fact, key, value, prior, weight);
  for (j = 0, matsize(fam)[1],
    if (j == 0,
      fact = idealfactor(nf, id); weight = -1,
      fact = idealfactor(nf, fam[j,1]); weight = fam[j,2]);
    for (i = 1, matsize(fact)[1],
      key = fact[i,1];
      prior = 0; mapisdefined(entries, key, &prior);
      value = prior + weight * fact[i,2];
      if (value, mapput(entries, key, value), mapdelete(entries, key))
    )
  );
  if (#entries || norml2(ideallog(nf, fam, bid)), error("invalid compact generator"));
}

globaloracle(p, q, coeffs, {certify=0}) = {
  my(n = p*q, f = if(n%4 == 1, 4, 2), beta = p+q+2*x);
  my(k = bnfinit(x^2-n, 1), nf = k.nf);
  if(nf.disc != if(f==4,n,4*n), error("unexpected field discriminant"));
  if(certify && bnfcertify(k) != 1, error("incomplete class group certification"));
  my(ray = bnrinit(k, f), bid = idealstar(nf, f, 2), cyc = ray.cyc);
  my(units=bnfunits(k)[1], logs=apply(t -> ideallog(nf,t,bid),units));
  my(um=matrix(#bid.cyc,#units,i,j,logs[j][i]), residue, adjust, parts, tmp);
  my(pr = select(t -> t%2, Vec(factor(q-p)[,1])));
  my(ids = apply(t -> idealadd(nf, t, beta), pr));
  my(im = apply(t -> bnrisprincipal(ray,t,0), ids));
  my(m = matrix(#cyc,#pr,i,j,im[j][i]));
  my(l = if(#cyc, matsolvemod(m, cyc~, 0, 1)[2], matid(#pr)));
  my(target, u, exponent, confirmed = 0, unknown = 0, compactrows = 0);
  for(j=1,#pr, if(idealnorm(nf,ids[j]) != pr[j], error("wrong prime ideal norm")));
  for(j=1,#pr,
    target = idealfactorback(nf, ids, l[,j]);
    u = bnfisprincipal(k,target,4);
    if(norml2(u[1]), error("kernel vector has nonzero ordinary class"));
    residue = ideallog(nf,u[2],bid);
    adjust = if(#bid.cyc, matsolvemod(um,bid.cyc~,-residue), vector(#units,i,0)~);
    if(type(adjust) != "t_COL", error("unit adjustment failed"));
    parts = List([u[2]]);
    for(i=1,#units, if(adjust[i], tmp=units[i]; tmp[,2]*=adjust[i]; listput(parts,tmp)));
    tmp=matconcat(Vec(parts)~);
    verifygenerator(nf,bid,target,tmp);
    compactrows += matsize(tmp)[1]
  );
  for(j=1,#coeffs,
    exponent = vector(#pr,i,valuation(coeffs[j],pr[i]))~;
    if(prod(i=1,#pr,pr[i]^exponent[i]) != abs(coeffs[j]),error("coefficient support mismatch"));
    if(idealfactorback(nf,ids,exponent) != idealadd(nf,abs(coeffs[j]),beta),
       error("coefficient ideal does not match its prime ideal product"));
    if(denominator(matsolve(l,exponent)) == 1, confirmed++, unknown++)
  );
  print("BASIS\t",pr,"\t",vector(#pr,i,Vec(l[i,])));
  print("DONE\t", f, "\t", k.no, "\t", ray.no, "\t", #pr, "\t", abs(matdet(l)),
        "\t", compactrows, "\t", confirmed, "\t", unknown);
}
