/* Local fourth moments for the residue distribution of the normalized SIQS Q. */
static double native_base(unsigned long nmod8, int32_t k) {
  const unsigned residue = (unsigned)(nmod8 * (unsigned long)k) & 7U;
  double base = -0.5 * log((double)abs(k));
#if NATIVE_MODEL == 2
  base += residue == 1 ? 3.0 * M_LN2 : (residue == 5 ? M_LN2 : 0.5 * M_LN2);
  return k < 0 ? base - 1.12565524633589 : base;
#else
  const double z = 1.1892071150027210667; /* 2^(1/4) */
  /* d=2 forces odd U. v2((U²-D)/(2A))=2+j, P(j=t)=2^(-1-t).
   * d=1 has a half-sized parity class of valuation 2 (D=5 mod 8)
   * or 1 (D=3,7, or a signed squarefree even multiplier). */
  double credit = residue == 1 ? z*z/(2.0-z) :
                  residue == 5 ? 0.5*(1.0+z*z) : 0.5*(1.0+z);
  base += 4.0 * log(credit);
  return k < 0 ? base - 1.2080321333 : base;
#endif
}
